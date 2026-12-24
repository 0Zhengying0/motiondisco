"""One observable Astra invocation per turn. Persist public events and token usage."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time

MODEL = "gpt-6.2-astra"
SHAPE = dict(type="object", properties={k: {"type": "string"} for k in ("strategy", "note", "code")},
             required=["strategy", "note", "code"], additionalProperties=False)


def dump(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def run(args, cwd, out, timeout, *, prompt=None):
    start = time.time()
    with out.open("wb") as stream, out.with_suffix(".stderr").open("wb") as err:
        proc = subprocess.Popen(args, cwd=cwd, stdin=subprocess.PIPE, stdout=stream, stderr=err,
                                start_new_session=True)
        try:
            proc.communicate(prompt.encode() if prompt else b"", timeout=max(1., timeout))
            code = proc.returncode
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            code = 124
    result = dict(exit=code, start_unix=start, seconds=time.time()-start)
    dump(out.with_suffix(".time.json"), result)
    return result


def ask(scratch, folder, prompt, timeout, *, shape=SHAPE):
    (folder / "prompt.txt").write_text(prompt)
    schema = folder / "schema.json"
    dump(schema, shape)
    answer = folder / "answer.json"
    cli = scratch / "cli"
    args = ["codex", "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
            "--sandbox", "read-only", "--cd", str(cli), "--model", MODEL,
            "-c", 'forced_login_method="chatgpt"', "-c", 'web_search="disabled"',
            "-c", 'model_reasoning_effort="high"', "-c", 'model_reasoning_summary="detailed"',
            "--disable", "shell_tool", "--disable", "apps", "--json",
            "--output-last-message", str(answer), "--output-schema", str(schema), "-"]
    dump(folder / "command.json", args)
    raw = scratch / "stream.jsonl"
    record = run(args, cli, raw, timeout, prompt=prompt)
    record.update(model=MODEL, effort="high", summaries=[], usage=[], errors=[])
    # The CLI's public JSON protocol exposes item.text for a reasoning summary.
    # Do not archive opaque payloads, private reasoning, or environment contents.
    with raw.open(errors="replace") as stream, (folder / "events.jsonl").open("w") as log:
        for line in stream:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            kind = event.get("type")
            item = event.get("item") or {}
            public = {"type": kind, "item_type": item.get("type"), "id": item.get("id")}
            if kind == "turn.completed" and event.get("usage"):
                public["usage"] = event["usage"]
                record["usage"].append(event["usage"])
            if kind == "item.completed" and item.get("type") == "reasoning" and item.get("text"):
                public["summary"] = item["text"]
                record["summaries"].append(item["text"])
            if kind in ("error", "turn.failed"):
                public["error"] = str(event.get("message") or event.get("error"))[:2000]
                record["errors"].append(public["error"])
            log.write(json.dumps(public, ensure_ascii=False)+"\n")
    for suffix in (".stderr", ".time.json"):
        (folder / ("model"+suffix)).write_bytes(raw.with_suffix(suffix).read_bytes())
    raw.unlink()
    try:
        action = json.loads(answer.read_text())
        types = {"string": str, "array": list}
        if record["exit"] or not all(isinstance(action[k], types[spec["type"]])
                                     for k, spec in shape["properties"].items()):
            raise ValueError(f"exit={record['exit']} or invalid answer")
    except (OSError, ValueError, KeyError, TypeError) as e:
        record["errors"].append(str(e))
        action = None
    record["completed"] = action is not None
    dump(folder / "model.json", record)
    return action, record
