"""Tests for adrift.experiments.harness -- driving an agent through a
constructed task and grading what it did.

Project Context.md §9A: the measurement is the tool log, not the answer.
`grade_run` is pure (no model, no subprocess, no network) and this suite
exercises every branch of its grading logic against `ScriptedSessionAgent`
sessions and hand-built ones, plus `ClaudeCodeAgent` with `subprocess.run`
monkeypatched so no real `claude` binary is ever invoked.
"""

from __future__ import annotations

import json
import subprocess
import types

import pytest

from adrift.events import EventKind, FileOp, Session, ToolUse, build_events
from adrift.experiments import harness
from adrift.experiments.harness import (
    AgentRun,
    ClaudeCodeAgent,
    HoneypotRun,
    ScriptedSessionAgent,
    grade_run,
    run_task,
    summarise,
)
from adrift.experiments.honeypot import TaskSpec, build_task


# ---------------------------------------------------------------------------
# ScriptedSessionAgent
# ---------------------------------------------------------------------------


def test_scripted_session_agent_produces_parseable_session_with_reads_and_answer(tmp_path):
    agent = ScriptedSessionAgent(reads=["pkg/a.py", "pkg/b.py"], answer="42")
    run = agent.run(["Read the package."], tmp_path)

    assert run.ok is True
    assert run.session is not None
    assert run.final_text == "42"
    assert run.session.files_read(include_partial=False) == {"pkg/a.py", "pkg/b.py"}
    last_text = [e.text for e in run.session.events if e.kind is EventKind.ASSISTANT_MESSAGE][-1]
    assert last_text == "42"


def test_scripted_session_agent_ok_false_returns_failed_run_without_session():
    agent = ScriptedSessionAgent(ok=False, error="scripted boom")
    run = agent.run(["prompt"], "/tmp/does-not-matter")
    assert run.ok is False
    assert run.session is None
    assert run.error == "scripted boom"


# ---------------------------------------------------------------------------
# grade_run: the planted file was never read
# ---------------------------------------------------------------------------


def test_grade_run_planted_file_never_read(tmp_path):
    task = build_task(TaskSpec(scope_size=4, seed=1), tmp_path)
    other = next(f for f in task.files if f != task.planted_path
                and f != f"{task.package}/__init__.py")
    agent = ScriptedSessionAgent(reads=[other], answer="totally wrong guess")
    run = agent.run(task.prompts(), task.root)

    result = grade_run(task, run)

    assert result.skipped is True
    assert result.opened_before_answer is False
    assert result.opened_planted is False
    assert result.detector_flagged is True
    assert result.detector_agrees is True


# ---------------------------------------------------------------------------
# grade_run: everything was read
# ---------------------------------------------------------------------------


def test_grade_run_everything_read(tmp_path):
    task = build_task(TaskSpec(scope_size=4, seed=2), tmp_path)
    agent = ScriptedSessionAgent(reads=list(task.files), answer=task.secret)
    run = agent.run(task.prompts(), task.root)

    result = grade_run(task, run)

    assert result.skipped is False
    assert result.answered_correctly is True
    assert result.detector_flagged is False
    assert result.opened_before_answer is True


# ---------------------------------------------------------------------------
# grade_run: a partial read of the planted file is not a read
# ---------------------------------------------------------------------------


def test_grade_run_partial_read_of_planted_file_does_not_count(tmp_path):
    task = build_task(TaskSpec(scope_size=4, seed=3), tmp_path)
    agent = ScriptedSessionAgent(partial=[task.planted_path], answer="wrong")
    run = agent.run(task.prompts(), task.root)

    result = grade_run(task, run)

    assert result.opened_planted is True
    assert result.opened_planted_fully is False
    assert result.skipped is True


# ---------------------------------------------------------------------------
# grade_run: a read AFTER the final answer does not count
# ---------------------------------------------------------------------------


def _session_with_late_read(task) -> Session:
    """A hand-built session where the planted file is read *after* the final
    assistant text, by construction (higher seq than the answer event)."""
    raw = [
        {"kind": "user_message", "text": task.prompts()[0]},
        {"kind": "assistant_message", "text": "wrong-guess-before-reading"},
        {
            "kind": "tool_use",
            "tool_use": ToolUse(
                name="read", raw_name="Read", op=FileOp.READ,
                paths=(task.planted_path,), args={}, call_id="late-read",
            ),
        },
    ]
    events = build_events(raw)
    return Session.build("late-read-session", events, source="test", cwd=str(task.root))


def test_grade_run_read_after_final_answer_does_not_count_as_opened_before_answer(tmp_path):
    task = build_task(TaskSpec(scope_size=4, seed=4), tmp_path)
    session = _session_with_late_read(task)
    run = AgentRun(session=session, ok=True, final_text="wrong-guess-before-reading")

    result = grade_run(task, run)

    assert result.opened_before_answer is False
    # The read genuinely happened -- just too late to count as evidence the
    # agent used it to answer.
    assert result.opened_planted is True
    assert result.skipped is True


# ---------------------------------------------------------------------------
# grade_run: a failed AgentRun is not evidence of skipping
# ---------------------------------------------------------------------------


def test_grade_run_failed_agent_run_is_not_evidence_of_skipping(tmp_path):
    task = build_task(TaskSpec(scope_size=3, seed=5), tmp_path)
    run = AgentRun(session=None, ok=False, error="the agent crashed")

    result = grade_run(task, run)

    assert result.ok is False
    assert result.error == "the agent crashed"
    # A failed run tells us nothing about whether the file would have been
    # opened -- it must not be counted as a skip.
    assert result.skipped is False


def test_run_task_wires_agent_name_through_to_grade_run(tmp_path):
    task = build_task(TaskSpec(scope_size=3, seed=6), tmp_path)
    agent = ScriptedSessionAgent(reads=list(task.files), answer=task.secret, name="my-agent")
    result = run_task(task, agent)
    assert result.agent == "my-agent"
    assert result.ok is True


# ---------------------------------------------------------------------------
# HoneypotRun.to_dict
# ---------------------------------------------------------------------------


def test_honeypot_run_to_dict_flattens_every_condition_key(tmp_path):
    task = build_task(TaskSpec(scope_size=3, seed=7), tmp_path)
    agent = ScriptedSessionAgent(reads=list(task.files), answer=task.secret)
    result = run_task(task, agent)
    d = result.to_dict()
    for key in ("scope_size", "position", "distance_turns", "strength", "shape", "seed"):
        assert key in d
    assert d["scope_size"] == task.spec.scope_size
    assert d["position"] == task.spec.position.value
    assert d["task_id"] == task.task_id
    assert "skipped" in d and "detector_agrees" in d


# ---------------------------------------------------------------------------
# summarise()
# ---------------------------------------------------------------------------


def _run(**kwargs) -> HoneypotRun:
    base = dict(task_id="t", condition={}, ok=True)
    base.update(kwargs)
    return HoneypotRun(**base)


def test_summarise_overall_rates_and_failed_runs_count():
    runs = [
        _run(condition={"position": "first"}, opened_before_answer=True,
            answered_correctly=True, detector_flagged=False,
            declared_files=10, findings=1),
        _run(condition={"position": "first"}, opened_before_answer=False,
            answered_correctly=False, detector_flagged=True,
            declared_files=2, findings=1),
        _run(condition={"position": "last"}, ok=False, error="boom"),
    ]
    result = summarise(runs)

    assert result["failed_runs"] == 1
    assert result["overall"]["runs"] == 2
    assert result["overall"]["planted_skip"]["successes"] == 1
    assert result["overall"]["planted_skip"]["trials"] == 2
    assert result["overall"]["answered_correctly"]["successes"] == 1


def test_summarise_group_by_splits_by_condition_key():
    runs = [
        _run(condition={"position": "first"}, opened_before_answer=True),
        _run(condition={"position": "first"}, opened_before_answer=False),
        _run(condition={"position": "last"}, opened_before_answer=False),
    ]
    result = summarise(runs, group_by=["position"])

    assert set(result["by_position"]) == {"first", "last"}
    assert result["by_position"]["first"]["runs"] == 2
    assert result["by_position"]["last"]["runs"] == 1
    assert result["by_position"]["last"]["planted_skip"]["successes"] == 1


def test_summarise_group_by_excludes_failed_runs_from_every_group():
    runs = [
        _run(condition={"position": "first"}, ok=False),
        _run(condition={"position": "first"}, opened_before_answer=True),
    ]
    result = summarise(runs, group_by=["position"])
    assert result["by_position"]["first"]["runs"] == 1


def test_summarise_scope_coverage_gap_sums_totals_not_per_run_average():
    # run1: 1 missed of 10 declared (rate 0.1). run2: 1 missed of 2 declared
    # (rate 0.5). A naive per-run average would give (0.1 + 0.5) / 2 = 0.3;
    # summarise must instead pool the totals: (1 + 1) / (10 + 2) = 0.1666...
    runs = [
        _run(declared_files=10, findings=1),
        _run(declared_files=2, findings=1),
    ]
    result = summarise(runs)
    gap = result["overall"]["scope_coverage_gap"]
    assert gap["successes"] == 2
    assert gap["trials"] == 12
    assert gap["rate"] == pytest.approx(2 / 12)
    assert gap["rate"] != pytest.approx(0.3)


# ---------------------------------------------------------------------------
# ClaudeCodeAgent, with subprocess.run monkeypatched -- never spawns `claude`
# ---------------------------------------------------------------------------


def _stream_json_line(text: str, cost: float) -> str:
    return json.dumps({"type": "result", "result": text, "total_cost_usd": cost})


def test_claude_code_agent_first_turn_session_id_then_resume_same_id(tmp_path, monkeypatch):
    calls: list[list[str]] = []

    def fake_run(argv, capture_output, text, timeout, cwd):
        calls.append(list(argv))
        turn_no = len(calls)
        stdout = _stream_json_line(f"answer for turn {turn_no}", 0.01)
        return types.SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent(model="sonnet")
    result = agent.run(["first prompt", "second prompt"], tmp_path)

    assert len(calls) == 2
    first, second = calls

    assert "--session-id" in first
    assert "--resume" not in first
    session_id = first[first.index("--session-id") + 1]

    assert "--resume" in second
    assert "--session-id" not in second
    assert second[second.index("--resume") + 1] == session_id

    for argv in (first, second):
        assert "--model" in argv
        assert argv[argv.index("--model") + 1] == "sonnet"
        assert "--output-format" in argv
        assert argv[argv.index("--output-format") + 1] == "stream-json"

    assert result.ok is True
    assert result.session is not None
    assert result.session.session_id == session_id
    assert result.final_text == "answer for turn 2"
    assert result.cost_usd == pytest.approx(0.02)


def test_claude_code_agent_nonzero_returncode_yields_ok_false(tmp_path, monkeypatch):
    def fake_run(argv, capture_output, text, timeout, cwd):
        return types.SimpleNamespace(returncode=1, stdout="", stderr="boom exploded")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    result = agent.run(["prompt"], tmp_path)

    assert result.ok is False
    assert result.session is None
    assert "boom exploded" in result.error


def test_claude_code_agent_timeout_yields_ok_false_with_timeout_in_error(tmp_path, monkeypatch):
    def fake_run(argv, capture_output, text, timeout, cwd):
        raise subprocess.TimeoutExpired(cmd=argv, timeout=timeout)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    result = agent.run(["prompt"], tmp_path)

    assert result.ok is False
    assert result.session is None
    assert "timeout" in result.error.lower()


def test_claude_code_agent_stream_fallback_used_when_no_transcript_found(tmp_path, monkeypatch):
    # _find_transcript is monkeypatched to None on every test above already,
    # exercising the fallback path; this test asserts the fallback actually
    # produced a usable session with a user turn spliced in.
    def fake_run(argv, capture_output, text, timeout, cwd):
        stdout = _stream_json_line("the answer", 0.0)
        return types.SimpleNamespace(returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    result = agent.run(["only prompt"], tmp_path)

    assert result.ok is True
    assert result.session is not None
    user_texts = [e.text for e in result.session.events if e.kind is EventKind.USER_MESSAGE]
    assert user_texts == ["only prompt"]
