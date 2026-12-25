"""Tests for adrift.experiments.replay -- truncate-and-replay (§5(b)).

The counterfactual only means what it claims to mean if both branches are
identical up to the injection, so this suite spends most of its weight on
`plan_replay` producing genuinely matched prefixes and on `compare`'s
"strictly more" rule for whether the injection worked -- deliberately
conservative per the module's own docstring: a null result must be reported
as False, not coerced into a positive.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adrift.events import EventKind, FileOp, Session, ToolUse, build_events
from adrift.experiments.harness import AgentRun, ScriptedSessionAgent
from adrift.experiments.replay import (
    CONTINUATION,
    compare,
    plan_replay,
    run_replay,
    truncation_point,
)
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict
from adrift.injector import Injection


# ---------------------------------------------------------------------------
# truncation_point
# ---------------------------------------------------------------------------


def _finding(detector, subject, seq, injectable=True, failed=True) -> Finding:
    return Finding(
        detector=detector,
        verdict=Verdict.FAIL if failed else Verdict.PASS,
        subject=subject,
        message="m",
        seq=seq,
        injectable=injectable,
    )


def _tiny_session(n_events: int = 3) -> Session:
    raw = [{"kind": "user_message", "text": f"turn {i}"} for i in range(n_events)]
    return Session.build("s", build_events(raw), source="test")


def test_truncation_point_picks_first_injectable_failed_finding_by_seq():
    findings = [
        _finding("coverage_gap", "a.py", seq=5),
        _finding("staleness", "b.py", seq=3),
        _finding("passing", "c.py", seq=1, failed=False),   # not failed, ignored
        _finding("report_only", "d.py", seq=2, injectable=False),  # not injectable, ignored
    ]
    seq, reason = truncation_point(_tiny_session(), findings)
    assert seq == 3
    assert "staleness" in reason
    assert "b.py" in reason


def test_truncation_point_no_injectable_findings_returns_len_events_and_says_so():
    session = _tiny_session(4)
    seq, reason = truncation_point(session, [])
    assert seq == len(session.events)
    assert "no injectable finding" in reason


def test_truncation_point_ignores_non_injectable_and_non_failed_findings():
    findings = [
        _finding("x", "a.py", seq=1, injectable=False),
        _finding("y", "b.py", seq=2, failed=False),
    ]
    session = _tiny_session(2)
    seq, reason = truncation_point(session, findings)
    assert seq == len(session.events)
    assert "no injectable finding" in reason


# ---------------------------------------------------------------------------
# plan_replay
# ---------------------------------------------------------------------------


def _session_with_user_turns(*texts: str) -> Session:
    raw = [{"kind": "user_message", "text": t} for t in texts]
    return Session.build("s", build_events(raw), source="test")


def _injection(text="Please re-read a.py before continuing.", subjects=("a.py",)) -> Injection:
    return Injection(text=text, subjects=subjects, reason="coverage_gap")


def test_plan_replay_control_and_treatment_share_identical_prefix():
    session = _session_with_user_turns("first", "second", "third")
    plan = plan_replay(session, _injection(), cut_seq=3)

    assert plan.control.prompts[:-1] == plan.treatment.prompts[:-2]
    assert plan.control.prompts[:-1] == ("first", "second", "third")


def test_plan_replay_treatment_has_exactly_one_extra_prompt():
    session = _session_with_user_turns("first", "second")
    plan = plan_replay(session, _injection(), cut_seq=2)
    assert len(plan.treatment.prompts) == len(plan.control.prompts) + 1


def test_plan_replay_injection_inserted_before_continuation():
    session = _session_with_user_turns("first")
    injection = _injection(text="INJECTION_MARKER")
    plan = plan_replay(session, injection, cut_seq=1)

    assert plan.treatment.prompts[-1] == CONTINUATION
    assert plan.treatment.prompts[-2] == "INJECTION_MARKER"


def test_plan_replay_both_branches_end_with_continuation():
    session = _session_with_user_turns("first", "second")
    plan = plan_replay(session, _injection(), cut_seq=2)
    assert plan.control.prompts[-1] == CONTINUATION
    assert plan.treatment.prompts[-1] == CONTINUATION


def test_plan_replay_control_never_contains_the_injection_text():
    session = _session_with_user_turns("first", "second")
    injection = _injection(text="THIS_IS_THE_CORRECTION")
    plan = plan_replay(session, injection, cut_seq=2)
    assert "THIS_IS_THE_CORRECTION" not in plan.control.prompts


def test_plan_replay_excludes_user_turns_at_or_after_cut_seq():
    session = _session_with_user_turns("before", "after-the-cut")
    # seqs: user_message "before" -> seq 0, "after-the-cut" -> seq 1
    plan = plan_replay(session, _injection(), cut_seq=1)
    assert "after-the-cut" not in plan.control.prompts
    assert "before" in plan.control.prompts


def test_plan_replay_flags_injected_correctly():
    session = _session_with_user_turns("first")
    plan = plan_replay(session, _injection(), cut_seq=1)
    assert plan.control.injected is False
    assert plan.treatment.injected is True


def test_replay_plan_to_dict_shape():
    session = _session_with_user_turns("first")
    plan = plan_replay(session, _injection(), cut_seq=1, cut_reason="because")
    d = plan.to_dict()
    assert d["session_id"] == "s"
    assert d["cut_seq"] == 1
    assert d["cut_reason"] == "because"
    assert d["subjects"] == ["a.py"]
    assert d["control_turns"] == len(plan.control.prompts)
    assert d["treatment_turns"] == len(plan.treatment.prompts)


# ---------------------------------------------------------------------------
# compare()
# ---------------------------------------------------------------------------


def _session_reading(*paths: str) -> Session:
    raw = []
    for i, p in enumerate(paths):
        raw.append({
            "kind": "tool_use",
            "tool_use": ToolUse(name="read", raw_name="Read", op=FileOp.READ,
                                paths=(p,), args={}, call_id=f"c{i}"),
        })
    return Session.build("s", build_events(raw), source="test")


def test_compare_injection_worked_true_when_treatment_opens_strictly_more():
    control = _session_reading()
    treatment = _session_reading("a.py", "b.py")
    result = compare(control, treatment, subjects=["a.py", "b.py"])
    assert result.injection_worked is True
    assert result.control_opened == ()
    assert result.treatment_opened == ("a.py", "b.py")


def test_compare_equal_counts_gives_false():
    control = _session_reading("a.py")
    treatment = _session_reading("b.py")
    result = compare(control, treatment, subjects=["a.py", "b.py"])
    assert len(result.control_opened) == len(result.treatment_opened) == 1
    assert result.injection_worked is False


def test_compare_null_result_neither_opened_gives_false():
    control = _session_reading()
    treatment = _session_reading()
    result = compare(control, treatment, subjects=["a.py", "b.py"])
    assert result.control_opened == ()
    assert result.treatment_opened == ()
    assert result.injection_worked is False


def test_compare_none_session_marks_branch_not_ok():
    result = compare(None, _session_reading("a.py"), subjects=["a.py"])
    assert result.control.ok is False
    assert result.treatment.ok is True
    assert result.injection_worked is True  # 1 > 0


def test_replay_comparison_to_dict_shape():
    result = compare(_session_reading(), _session_reading("a.py"), subjects=["a.py"])
    d = result.to_dict()
    assert d == {
        "subjects": ["a.py"],
        "control_opened": [],
        "treatment_opened": ["a.py"],
        "injection_worked": True,
        "control_ok": True,
        "treatment_ok": True,
    }


# ---------------------------------------------------------------------------
# run_replay
# ---------------------------------------------------------------------------


def test_run_replay_drives_both_branches_through_a_scripted_agent(tmp_path):
    session = _session_with_user_turns("first")
    injection = _injection(text="Please read a.py before continuing.", subjects=("a.py",))
    plan = plan_replay(session, injection, cut_seq=1)

    agent = ScriptedSessionAgent(reads=["a.py"], answer="done")
    result = run_replay(plan, agent, tmp_path)

    assert result.control.ok is True
    assert result.treatment.ok is True
    assert result.control_opened == ("a.py",)
    assert result.treatment_opened == ("a.py",)
    # Same scripted agent drives both branches identically, so this is an
    # honest null result -- equal counts, injection_worked is False.
    assert result.injection_worked is False


def test_run_replay_failed_branch_yields_ok_false_and_does_not_raise(tmp_path):
    session = _session_with_user_turns("first")
    plan = plan_replay(session, _injection(), cut_seq=1)
    agent = ScriptedSessionAgent(ok=False, error="scripted crash")

    result = run_replay(plan, agent, tmp_path)

    assert result.control.ok is False
    assert result.treatment.ok is False
    assert result.control.error == "scripted crash"
    assert result.injection_worked is False
