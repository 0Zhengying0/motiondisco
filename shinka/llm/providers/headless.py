from __future__ import annotations

import asyncio
from contextlib import contextmanager
import json
import os
import shlex
import subprocess
import threading
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

from pydantic import BaseModel

from shinka.llm.constants import TIMEOUT
from shinka.performance import timed

from .result import QueryResult

DEFAULT_HEADLESS_COMMAND = "npx -y @roberttlange/headless"
HEADLESS_COMMAND_ENV = "SHINKA_HEADLESS_COMMAND"
HEADLESS_TIMEOUT_ENV = "SHINKA_HEADLESS_TIMEOUT"

_VALID_EFFORTS = {"low", "medium", "high", "xhigh"}
_THREAD_LOCK = threading.Lock()
_CLAUDE_TRANSIENT_RETRIES = 2
_CLAUDE_TRANSIENT_BACKOFF_SECONDS = 3.0


@dataclass(frozen=True)
class HeadlessModel:
    agent: str
    agent_model: str | None = None
    effort: str | None = None


def headless_command_prefix() -> list[str]:
    raw_command = os.getenv(HEADLESS_COMMAND_ENV, DEFAULT_HEADLESS_COMMAND).strip()
    if not raw_command:
        raise ValueError(f"{HEADLESS_COMMAND_ENV} cannot be empty.")
    return shlex.split(raw_command)


def headless_timeout() -> float:
    raw_timeout = os.getenv(HEADLESS_TIMEOUT_ENV)
    if raw_timeout is None:
        return float(TIMEOUT)
    timeout = float(raw_timeout)
    if timeout <= 0:
        raise ValueError(f"{HEADLESS_TIMEOUT_ENV} must be > 0.")
    return timeout


def _thread_cli_lock() -> threading.Lock:
    return _THREAD_LOCK


async def _acquire_cli_lock_async() -> None:
    future = asyncio.get_running_loop().run_in_executor(None, _THREAD_LOCK.acquire)
    try:
        await asyncio.shield(future)
    except asyncio.CancelledError:
        # The executor thread may still acquire the lock after cancellation.
        future.add_done_callback(lambda acquired: _THREAD_LOCK.release() if acquired.result() else None)
        raise


def parse_headless_model(model_name: str) -> HeadlessModel:
    if not model_name.startswith("headless/"):
        raise ValueError(f"Headless model must start with 'headless/': {model_name}")

    body = model_name.split("headless/", 1)[1]
    route, _, query = body.partition("?")
    agent, separator, agent_model = route.partition("@")
    if not agent:
        raise ValueError("Headless agent name is required.")

    parsed_query = parse_qs(query, keep_blank_values=True)
    unknown_keys = sorted(set(parsed_query) - {"effort"})
    if unknown_keys:
        raise ValueError(
            f"Unsupported headless model query parameter(s): {unknown_keys}"
        )

    effort_values = parsed_query.get("effort", [])
    if len(effort_values) > 1:
        raise ValueError("Headless model may specify effort only once.")
    effort = effort_values[0] if effort_values else None
    if effort is not None and effort not in _VALID_EFFORTS:
        raise ValueError(
            f"Unsupported headless effort '{effort}'. "
            f"Expected one of {sorted(_VALID_EFFORTS)}."
        )

    return HeadlessModel(
        agent=agent,
        agent_model=agent_model if separator else None,
        effort=effort,
    )


def check_headless_available() -> None:
    cmd = [*headless_command_prefix(), "--check"]
    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=min(headless_timeout(), 60.0),
            check=False,
        )
    except FileNotFoundError as exc:
        raise ValueError(f"Headless command not found: {cmd[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Headless availability check timed out.") from exc

    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        stdout = completed.stdout.strip()
        detail = stderr or stdout or f"exit code {completed.returncode}"
        raise ValueError(f"Headless availability check failed: {detail}")


def _render_prompt(
    *,
    msg: str,
    system_msg: str,
    msg_history: list[dict],
) -> str:
    history_text = json.dumps(msg_history, indent=2, ensure_ascii=False)
    return (
        "# System Instructions\n\n"
        f"{system_msg}\n\n"
        "# Previous Messages\n\n"
        f"{history_text}\n\n"
        "# User Request\n\n"
        f"{msg}\n"
    )


def _write_prompt_file(
    *,
    work_dir: str | None,
    msg: str,
    system_msg: str,
    msg_history: list[dict],
) -> Path:
    resolved_work_dir = Path(work_dir or os.getcwd()).absolute()
    prompt_dir = resolved_work_dir / "headless_prompts"
    prompt_dir.mkdir(parents=True, exist_ok=True)
    prompt_path = prompt_dir / f"prompt_{uuid.uuid4().hex}.md"
    prompt_path.write_text(
        _render_prompt(msg=msg, system_msg=system_msg, msg_history=msg_history),
        encoding="utf-8",
    )
    return prompt_path


def _build_headless_command(
    *,
    model: HeadlessModel,
    prompt_path: Path,
    work_dir: str | None,
) -> list[str]:
    resolved_work_dir = str(Path(work_dir or os.getcwd()).absolute())
    cmd = [
        *headless_command_prefix(),
        model.agent,
        "--prompt-file",
        str(prompt_path),
        "--work-dir",
        resolved_work_dir,
        "--allow",
        "read-only",
        "--usage",
    ]
    if model.agent_model:
        cmd.extend(["--model", model.agent_model])
    if model.effort:
        cmd.extend(["--reasoning-effort", model.effort])
    return cmd


def _codex_env() -> dict[str, str]:
    env = os.environ.copy()
    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL"):
        env.pop(key, None)
    return env


def check_codex_login() -> None:
    timeout = int(os.environ.get("SHINKA_CODEX_LOGIN_TIMEOUT", "30"))
    if timeout <= 0:
        raise ValueError("SHINKA_CODEX_LOGIN_TIMEOUT must be positive")
    try:
        result = subprocess.run(["codex", "login", "status"], env=_codex_env(),
                                capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"Cannot check Codex CLI login: {exc}") from exc
    if result.returncode or "logged in using chatgpt" not in (result.stdout + result.stderr).lower():
        raise ValueError("The codex-exec backend requires a ChatGPT login. Run codex login.")


@contextmanager
def _invocation(model: HeadlessModel, prompt: Path, work_dir: str | None):
    if model.agent != "codex-exec":
        yield _build_headless_command(model=model, prompt_path=prompt, work_dir=work_dir), None, None
        return
    if not model.agent_model:
        raise ValueError("Specify the Codex model, e.g. headless/codex-exec@gpt-6.2-astra")
    with tempfile.TemporaryDirectory(prefix="motiondisco-codex-") as directory:
        answer = Path(directory) / "answer.txt"
        command = [
            "codex", "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
            "--sandbox", "read-only", "--cd", directory, "--model", model.agent_model,
            "-c", 'forced_login_method="chatgpt"', "-c", 'web_search="disabled"',
            "-c", 'model_reasoning_summary="detailed"',
            "--disable", "shell_tool", "--disable", "apps",
            "--json", "--output-last-message", str(answer),
        ]
        if model.effort:
            command.extend(["-c", f'model_reasoning_effort="{model.effort}"'])
        command.append("-")
        yield command, prompt.read_text(encoding="utf-8"), answer


def _read_answer(stdout: str, answer: Path | None) -> tuple[str, dict[str, Any], list[str] | None]:
    if answer is None:
        content, usage = _parse_stdout(stdout)
        return content, usage, None
    if not answer.is_file() or not (content := answer.read_text(encoding="utf-8").strip()):
        raise ValueError("Codex completed without a final assistant message.")
    usage = {}
    summaries = []
    for line in stdout.splitlines():
        if line.strip():
            event = json.loads(line)
            if event.get("type") == "turn.completed":
                usage = event.get("usage") or {}
            elif event.get("type") == "item.completed":
                # Codex exec documents ReasoningItem.text as a public summary.
                item = event.get("item") or {}
                if item.get("type") == "reasoning" and isinstance(item.get("text"), str):
                    if summary := item["text"].strip():
                        summaries.append(summary)
    return content, usage, summaries


def _uses_shell_invocation(model: HeadlessModel) -> bool:
    return model.agent == "claude"


def _subprocess_env(model: HeadlessModel) -> dict[str, str] | None:
    if model.agent == "codex-exec":
        return _codex_env()
    if model.agent != "claude":
        return None
    env = os.environ.copy()
    env.pop("ANTHROPIC_API_KEY", None)
    env.pop("CLAUDE_CODE_OAUTH_TOKEN", None)
    return env


def _is_transient_claude_credit_error(
    *,
    model: HeadlessModel,
    completed: subprocess.CompletedProcess,
) -> bool:
    if model.agent != "claude" or completed.returncode == 0:
        return False
    output = f"{completed.stderr}\n{completed.stdout}"
    return "Credit balance is too low" in output and '"pricingSource":"models.dev"' in output


@timed("headless_cli")
def _run_headless_command_sync(
    *,
    model: HeadlessModel,
    command: list[str],
    prompt_text: str | None = None,
) -> subprocess.CompletedProcess:
    attempts = _CLAUDE_TRANSIENT_RETRIES + 1
    for attempt in range(attempts):
        if _uses_shell_invocation(model):
            completed = subprocess.run(
                shlex.join(command),
                capture_output=True,
                text=True,
                timeout=headless_timeout(),
                check=False,
                shell=True,
                executable="/bin/sh",
                env=_subprocess_env(model),
            )
        else:
            completed = subprocess.run(
                command,
                input=prompt_text,
                capture_output=True,
                text=True,
                timeout=headless_timeout(),
                check=False,
                env=_subprocess_env(model),
            )

        if not _is_transient_claude_credit_error(model=model, completed=completed):
            return completed
        if attempt < attempts - 1:
            time.sleep(_CLAUDE_TRANSIENT_BACKOFF_SECONDS * (attempt + 1))
    return completed


@timed("headless_cli")
async def _run_headless_command_async(
    *,
    model: HeadlessModel,
    command: list[str],
    prompt_text: str | None = None,
):
    attempts = _CLAUDE_TRANSIENT_RETRIES + 1
    for attempt in range(attempts):
        if _uses_shell_invocation(model):
            process = await asyncio.create_subprocess_shell(
                shlex.join(command),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                executable="/bin/sh",
                env=_subprocess_env(model),
            )
        else:
            process = await asyncio.create_subprocess_exec(
                *command,
                stdin=asyncio.subprocess.PIPE if prompt_text is not None else None,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=_subprocess_env(model),
            )
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(prompt_text.encode()) if prompt_text is not None else process.communicate(),
                timeout=headless_timeout(),
            )
        except (asyncio.TimeoutError, asyncio.CancelledError):
            if process.returncode is None:
                process.kill()
            await process.communicate()
            raise
        completed = subprocess.CompletedProcess(
            args=command,
            returncode=process.returncode,
            stdout=stdout.decode("utf-8", errors="replace"),
            stderr=stderr.decode("utf-8", errors="replace"),
        )
        if not _is_transient_claude_credit_error(model=model, completed=completed):
            return completed
        if attempt < attempts - 1:
            await asyncio.sleep(_CLAUDE_TRANSIENT_BACKOFF_SECONDS * (attempt + 1))
    return completed


def _usage_int(usage: dict[str, Any], *names: str) -> int:
    for name in names:
        value = usage.get(name)
        if value is not None:
            if isinstance(value, dict):
                return int(
                    sum(
                        item
                        for item in _numeric_values(value)
                        if float(item).is_integer()
                    )
                )
            return int(value)
    return 0


def _usage_float(usage: dict[str, Any], *names: str) -> float:
    for name in names:
        value = usage.get(name)
        if value is not None:
            if isinstance(value, dict):
                if isinstance(value.get("total"), (int, float)):
                    return float(value["total"])
                return sum(_numeric_values(value))
            return float(value)
    return 0.0


def _numeric_values(value: Any) -> list[float]:
    if isinstance(value, bool):
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, dict):
        numbers: list[float] = []
        for item in value.values():
            numbers.extend(_numeric_values(item))
        return numbers
    if isinstance(value, list):
        numbers = []
        for item in value:
            numbers.extend(_numeric_values(item))
        return numbers
    return []


def _parse_stdout(stdout: str) -> tuple[str, dict[str, Any]]:
    lines = [line for line in stdout.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Headless stdout was empty.")

    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError as exc:
        raise ValueError("Headless stdout did not end with usage JSON.") from exc

    usage = payload.get("usage") if isinstance(payload, dict) else None
    if not isinstance(usage, dict):
        raise ValueError("Headless usage JSON must contain a top-level usage object.")

    content = "\n".join(lines[:-1]).strip()
    if not content:
        raise ValueError("Headless assistant content was empty.")

    return content, usage


def _query_result(
    *,
    content: str,
    usage: dict[str, Any],
    model: str,
    msg: str,
    system_msg: str,
    msg_history: list[dict],
    kwargs: dict[str, Any],
    model_posteriors: dict[str, float] | None,
) -> QueryResult:
    new_msg_history = [
        *msg_history,
        {"role": "user", "content": msg},
        {"role": "assistant", "content": content},
    ]
    nested_cost = usage.get("cost") if isinstance(usage.get("cost"), dict) else {}
    input_cost = _usage_float(usage, "input_cost", "prompt_cost")
    if input_cost == 0.0:
        input_cost = _usage_float(nested_cost, "input", "prompt")
    output_cost = _usage_float(usage, "output_cost", "completion_cost")
    if output_cost == 0.0:
        output_cost = _usage_float(nested_cost, "output", "completion")
    cost = _usage_float(usage, "cost", "total_cost")
    if cost == 0.0:
        cost = input_cost + output_cost

    return QueryResult(
        content=content,
        msg=msg,
        system_msg=system_msg,
        new_msg_history=new_msg_history,
        model_name=model,
        kwargs=kwargs,
        input_tokens=_usage_int(usage, "input_tokens", "prompt_tokens", "inputTokens"),
        output_tokens=_usage_int(
            usage, "output_tokens", "completion_tokens", "outputTokens"
        ),
        thinking_tokens=_usage_int(
            usage,
            "thinking_tokens",
            "reasoning_tokens",
            "reasoningOutputTokens",
        ),
        cost=cost,
        input_cost=input_cost,
        output_cost=output_cost,
        model_posteriors=model_posteriors,
        num_total_queries=_usage_int(usage, "num_total_queries", "total_queries") or 1,
    )


def query_headless(
    client,
    model,
    msg,
    system_msg,
    msg_history,
    output_model: BaseModel | None,
    model_posteriors=None,
    **kwargs,
) -> QueryResult:
    if output_model is not None:
        raise ValueError("Headless does not support structured output.")

    headless_work_dir = kwargs.pop("headless_work_dir", None)
    parsed_model = parse_headless_model(model)
    prompt_path = _write_prompt_file(
        work_dir=headless_work_dir,
        msg=msg,
        system_msg=system_msg,
        msg_history=msg_history,
    )
    with _invocation(parsed_model, prompt_path, headless_work_dir) as (command, prompt_text, answer):
        try:
            with _thread_cli_lock():
                completed = _run_headless_command_sync(
                    model=parsed_model,
                    command=command,
                    prompt_text=prompt_text,
                )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(
                f"Headless query timed out after {headless_timeout()}s."
            ) from exc

        if completed.returncode != 0:
            detail = completed.stderr.strip() or completed.stdout.strip()
            raise RuntimeError(f"Headless query failed: {detail}")

        content, usage, summaries = _read_answer(completed.stdout, answer)
    result_kwargs = {
        **kwargs,
        "model_name": model,
        "headless_prompt_path": str(prompt_path),
    }
    if summaries is not None:
        result_kwargs["codex_reasoning_summary"] = summaries
    return _query_result(
        content=content,
        usage=usage,
        model=model,
        msg=msg,
        system_msg=system_msg,
        msg_history=msg_history,
        kwargs=result_kwargs,
        model_posteriors=model_posteriors,
    )


async def query_headless_async(
    client,
    model,
    msg,
    system_msg,
    msg_history,
    output_model: BaseModel | None,
    model_posteriors=None,
    **kwargs,
) -> QueryResult:
    if output_model is not None:
        raise ValueError("Headless does not support structured output.")

    headless_work_dir = kwargs.pop("headless_work_dir", None)
    parsed_model = parse_headless_model(model)
    prompt_path = _write_prompt_file(
        work_dir=headless_work_dir,
        msg=msg,
        system_msg=system_msg,
        msg_history=msg_history,
    )
    with _invocation(parsed_model, prompt_path, headless_work_dir) as (command, prompt_text, answer):
        await _acquire_cli_lock_async()
        try:
            try:
                completed = await _run_headless_command_async(
                    model=parsed_model,
                    command=command,
                    prompt_text=prompt_text,
                )
            except asyncio.TimeoutError as exc:
                raise TimeoutError(
                    f"Headless query timed out after {headless_timeout()}s."
                ) from exc
        finally:
            _THREAD_LOCK.release()

        if completed.returncode != 0:
            detail = completed.stderr.strip() or completed.stdout.strip()
            raise RuntimeError(f"Headless query failed: {detail}")

        content, usage, summaries = _read_answer(completed.stdout, answer)
    result_kwargs = {
        **kwargs,
        "model_name": model,
        "headless_prompt_path": str(prompt_path),
    }
    if summaries is not None:
        result_kwargs["codex_reasoning_summary"] = summaries
    return _query_result(
        content=content,
        usage=usage,
        model=model,
        msg=msg,
        system_msg=system_msg,
        msg_history=msg_history,
        kwargs=result_kwargs,
        model_posteriors=model_posteriors,
    )
