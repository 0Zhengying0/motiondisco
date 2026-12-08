"""Check the native CLI contract without needing a network or a Codex account."""
import asyncio
import os

import pytest

from shinka.llm.query import query, query_async
from shinka.model_availability import validate_model_env_access


@pytest.mark.parametrize("asynchronous", [False, True])
def test_codex_exec_roundtrip(tmp_path, monkeypatch, asynchronous):
    binary = tmp_path / "codex"
    binary.write_text("""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
assert not any(k in os.environ for k in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL"))
args = sys.argv[1:]
if args == ["login", "status"]:
    print("Logged in using ChatGPT", file=sys.stderr)
    sys.exit(0)
assert args[0] == "exec" and args[-1] == "-"
assert args[args.index("--model") + 1] == "gpt-6.2-astra"
assert 'model_reasoning_effort="high"' in args
prompt = sys.stdin.read()
assert "test-system" in prompt and "test-message" in prompt and "test-history" in prompt
Path(args[args.index("--output-last-message") + 1]).write_text("candidate")
print(json.dumps({"type": "item.completed", "item": {"type": "reasoning", "text": "Public test summary"}}))
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 13, "output_tokens": 7}}))
""")
    binary.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "OPENAI_BASE_URL"):
        monkeypatch.setenv(key, "unused")
    model = "headless/codex-exec@gpt-6.2-astra?effort=high"
    validate_model_env_access(llm_models=[model])
    kwargs = dict(model_name=model, msg="test-message", system_msg="test-system",
                  msg_history=[{"role": "assistant", "content": "test-history"}],
                  headless_work_dir=str(tmp_path))
    result = asyncio.run(query_async(**kwargs)) if asynchronous else query(**kwargs)
    assert (result.content, result.input_tokens, result.output_tokens) == ("candidate", 13, 7)
    assert result.model_name == model
    assert result.kwargs["codex_reasoning_summary"] == ["Public test summary"]
