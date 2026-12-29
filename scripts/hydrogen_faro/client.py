"""One observable Gemini Hydrogen High (agy) invocation per turn. Persist public events and token usage."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

MODEL = "gemini-4-hydrogen-high"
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
    agy_bin = shutil.which("agy") or str(Path.home() / ".local/bin/agy")
    args = [agy_bin, "--model", MODEL, "--effort", "high",
            "--output-format", "json", "--json-schema", str(schema),
            "--disable-slash-commands", "-p", prompt]
    dump(folder / "command.json", args[:-1] + ["<prompt>"])
    raw = scratch / "stream.json"
    record = run(args, cli, raw, timeout, prompt=None)
    record.update(model=MODEL, effort="high", summaries=[], usage=[], errors=[])
    action = None
    try:
        payload = json.loads(raw.read_text(errors="replace"))
        if payload.get("usage"):
            record["usage"].append(payload["usage"])
        if payload.get("status") != "SUCCESS":
            record["errors"].append(f"agy status={payload.get('status')}")
        candidate = payload.get("structured_output")
        if candidate is None and payload.get("response"):
            candidate = json.loads(payload["response"])
        if candidate is not None:
            dump(answer, candidate)
            action = candidate
        (folder / "events.jsonl").write_text(json.dumps({
            "conversation_id": payload.get("conversation_id"),
            "status": payload.get("status"),
            "duration_seconds": payload.get("duration_seconds"),
            "num_turns": payload.get("num_turns"),
            "usage": payload.get("usage"),
        }, ensure_ascii=False) + "\n")
    except (OSError, ValueError, KeyError, TypeError) as e:
        record["errors"].append(str(e))
    for suffix in (".stderr", ".time.json"):
        src = raw.with_suffix(suffix)
        if src.exists():
            (folder / ("model"+suffix)).write_bytes(src.read_bytes())
    if raw.exists():
        raw.unlink()
    try:
        types = {"string": str, "array": list}
        if record["exit"] or action is None or not all(isinstance(action[k], types[spec["type"]])
                                                        for k, spec in shape["properties"].items()):
            raise ValueError(f"exit={record['exit']} or invalid answer")
    except (OSError, ValueError, KeyError, TypeError) as e:
        record["errors"].append(str(e))
        action = None
    record["completed"] = action is not None
    dump(folder / "model.json", record)
    return action, record
