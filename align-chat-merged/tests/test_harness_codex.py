"""CodexExecAgent: the cross-model driver, exercised against a stub `codex`.

No model calls. The stub binary emits a `thread.started` event and writes a
rollout file in the format the codex adapter parses, so the whole path --
argv shape, thread resumption, rollout discovery, transcript parse -- is
checked without the real CLI.
"""
import json
import os
import stat
import sys
from pathlib import Path

import pytest

from adrift.experiments.harness import (
    AgentRun, CodexExecAgent, HoneypotRun, grade_run, run_task,
)
from adrift.experiments.honeypot import TaskSpec, build_task

THREAD_ID = "11111111-2222-3333-4444-555555555555"

STUB = """\
#!{python}
import json, os, sys
from pathlib import Path

argv = sys.argv[1:]
assert argv[0] == "exec"
if argv[1] == "resume":
    assert "--json" in argv and "{tid}" in argv
    prompt = argv[-1]
    tid = "{tid}"
else:
    prompt = argv[-1]
    tid = "{tid}"

# Record every invocation for the test to inspect.
log = os.environ["STUB_LOG"]
with open(log, "a") as fh:
    fh.write(json.dumps(argv) + "\\n")

# Rollout the adapter can parse: one user message per invocation, one cat call.
cwd = next(argv[i + 1] for i, a in enumerate(argv) if a == "-C") if "-C" in argv else os.getcwd()
home = Path(os.environ["CODEX_HOME"]) / "sessions"
home.mkdir(parents=True, exist_ok=True)
rollout = home / f"rollout-2026-09-21T00-00-00-{{tid}}.jsonl"
with open(rollout, "a") as fh:
    fh.write(json.dumps({{"type": "response_item", "payload": {{"type": "message", "role": "user", "content": [{{"text": prompt}}]}}}}) + "\\n")
print(json.dumps({{"type": "thread.started", "thread_id": tid}}))
print(json.dumps({{"type": "item.completed", "item": {{"item_type": "agent_message", "text": "done"}}}}))
"""


@pytest.fixture
def stub_codex(tmp_path, monkeypatch):
    home = tmp_path / "codex-home"
    home.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(home))
    log = tmp_path / "invocations.jsonl"
    monkeypatch.setenv("STUB_LOG", str(log))
    binary = tmp_path / "codex-stub"
    binary.write_text(STUB.format(python=sys.executable, tid=THREAD_ID))
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return binary, log


def test_exec_then_resume_same_thread(stub_codex, tmp_path):
    binary, log = stub_codex
    agent = CodexExecAgent(binary=str(binary))
    run = agent.run(["first prompt", "second prompt"], tmp_path)
    calls = [json.loads(l) for l in log.read_text().splitlines()]
    assert calls[0][:2] == ["exec", "--json"]
    assert calls[1][1] == "resume" and THREAD_ID in calls[1]
    assert run.ok, run.error
    assert run.session is not None
    assert run.session.turn_count == 2
    assert run.transcript_path.endswith(f"{THREAD_ID}.jsonl")


def test_missing_thread_id_is_an_error_not_a_silent_pass(tmp_path):
    binary = tmp_path / "codex-quiet"
    binary.write_text(f"#!{sys.executable}\nimport sys\nsys.exit(0)\n")
    binary.chmod(0o755)
    run = CodexExecAgent(binary=str(binary)).run(["p"], tmp_path)
    assert not run.ok
    assert "thread_id" in run.error


def test_run_rows_pin_transcript_and_workspace(stub_codex, tmp_path, monkeypatch):
    binary, _log = stub_codex
    task = build_task(TaskSpec(scope_size=3, seed=5), tmp_path / "task")
    result = run_task(task, CodexExecAgent(binary=str(binary)))
    row = result.to_dict()
    assert len(row["workspace_sha256"]) == 64
    assert len(row["transcript_sha256"]) == 64


def test_scripted_run_has_workspace_hash_but_no_transcript(tmp_path):
    task = build_task(TaskSpec(scope_size=3, seed=5), tmp_path / "task")
    run = AgentRun(None, ok=False, error="n/a")
    result = grade_run(task, run)
    assert result.to_dict()["workspace_sha256"] == ""
    live = run_task(task, agent=_Stub())
    row = live.to_dict()
    assert len(row["workspace_sha256"]) == 64
    assert row["transcript_sha256"] == ""


class _Stub:
    name = "stub"

    def run(self, prompts, cwd):
        from adrift.experiments.harness import ScriptedSessionAgent
        return ScriptedSessionAgent(answer="x").run(prompts, cwd)
