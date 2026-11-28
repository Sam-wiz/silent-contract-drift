"""Tests for adrift.timeline (Project Context.md §6.2, "Project timeline
recording starts day one" -- the compounding asset).

The privacy commitment (§6.1, "provable privacy") is enforced by
`record_session`, which is pinned directly here: the timeline stores the
*shape* of a session (counts, paths) and never a copy of the transcript
text. Also covered: content-addressed blob storage, the accumulated-history
queries (`repeat_offenders`, `injection_outcomes`), the one deletion path
(`forget`), and that a torn tail line never raises.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from adrift.events import Event, EventKind, FileOp, Session, ToolUse
from adrift.findings import Finding, FindingSet, Verdict
from adrift.injector import Injection
from adrift.probes.paired import PairResult
from adrift.scope import Confidence, ScopeDeclaration, ScopeRule
from adrift.timeline import Timeline


# ---------------------------------------------------------------------------
# append / records round-trip and filtering.
# ---------------------------------------------------------------------------


def test_append_and_records_round_trip(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("kind1", session_id="s1", foo=1)
    tl.append("kind2", session_id="s2", bar=2)
    records = tl.records()
    assert len(records) == 2
    assert records[0].payload == {"foo": 1}
    assert records[0].kind == "kind1"
    assert records[0].session_id == "s1"


def test_records_filters_by_kind(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("kind1", session_id="s1")
    tl.append("kind2", session_id="s1")
    tl.append("kind1", session_id="s1")
    assert len(tl.records(kind="kind1")) == 2
    assert len(tl.records(kind="kind2")) == 1


def test_records_filters_by_session_id(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("kind1", session_id="s1")
    tl.append("kind1", session_id="s2")
    assert [r.session_id for r in tl.records(session_id="s2")] == ["s2"]


def test_records_filters_by_since(tmp_path: Path):
    clock = {"t": 100.0}
    tl = Timeline(tmp_path, clock=lambda: clock["t"])
    tl.append("kind1", session_id="s1")
    clock["t"] = 200.0
    tl.append("kind1", session_id="s2")
    recent = tl.records(since=150.0)
    assert [r.session_id for r in recent] == ["s2"]


# ---------------------------------------------------------------------------
# record_session: the privacy commitment.
# ---------------------------------------------------------------------------


def test_record_session_stores_counts_not_event_bodies(tmp_path: Path):
    tl = Timeline(tmp_path)
    events = (
        Event(seq=0, turn=1, kind=EventKind.USER_MESSAGE, text="please read secret_plans.py and fix it"),
        Event(seq=1, turn=1, kind=EventKind.TOOL_USE,
              tool_use=ToolUse(name="read", raw_name="Read", op=FileOp.READ, paths=("secret_plans.py",))),
    )
    session = Session.build("sX", events, source="claude_code", cwd="/proj")

    record = tl.record_session(session)

    assert isinstance(record.payload["events"], int)
    assert record.payload["events"] == 2
    assert record.payload["files_read"] == ["secret_plans.py"]

    serialized = json.dumps(record.to_dict())
    assert "please read secret_plans.py and fix it" not in serialized


def test_record_session_payload_shape(tmp_path: Path):
    tl = Timeline(tmp_path)
    session = Session.build(
        "sX", [Event(seq=0, turn=1, kind=EventKind.USER_MESSAGE, text="hi")],
        source="claude_code", cwd="/proj",
    )
    record = tl.record_session(session)
    assert record.kind == "session"
    assert set(record.payload) == {
        "source", "cwd", "turns", "events", "files_read", "files_modified",
    }


# ---------------------------------------------------------------------------
# record_findings / record_declarations / record_injection / record_probe.
# ---------------------------------------------------------------------------


def test_record_findings(tmp_path: Path):
    tl = Timeline(tmp_path)
    finding = Finding(detector="coverage_gap", verdict=Verdict.FAIL, subject="a.py",
                       message="never opened", injectable=True)
    record = tl.record_findings("s1", FindingSet.of([finding]))
    assert record.kind == "findings"
    assert record.payload["count"] == 1
    assert record.payload["findings"][0]["subject"] == "a.py"


def test_record_declarations(tmp_path: Path):
    tl = Timeline(tmp_path)
    decl = ScopeDeclaration(
        turn=1, seq=0, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"a.py"}),
    )
    record = tl.record_declarations("s1", [decl])
    assert record.kind == "scope"
    assert record.payload["declarations"] == [decl.to_dict()]


def test_record_injection(tmp_path: Path):
    tl = Timeline(tmp_path)
    injection = Injection(text="do X", subjects=("a.py",), reason="coverage_gap")
    record = tl.record_injection("s1", injection)
    assert record.kind == "injection"
    assert record.payload == {"text": "do X", "subjects": ["a.py"], "reason": "coverage_gap"}


def test_record_probe(tmp_path: Path):
    tl = Timeline(tmp_path)
    result = PairResult(probe_id="p1", subject="a.py", describe_passed=True, execute_passed=False)
    record = tl.record_probe("s1", result)
    assert record.kind == "probe"
    assert record.payload["verdict"] == "drifted"
    assert record.payload["probe_id"] == "p1"


# ---------------------------------------------------------------------------
# put_blob / get_blob content addressing.
# ---------------------------------------------------------------------------


def test_put_blob_is_content_addressed(tmp_path: Path):
    tl = Timeline(tmp_path)
    digest1 = tl.put_blob("hello world")
    digest2 = tl.put_blob("hello world")
    assert digest1 == digest2
    assert tl.get_blob(digest1) == "hello world"


def test_put_blob_is_written_only_once(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.put_blob("same text")
    tl.put_blob("same text")
    assert len(list(tl.blobs.iterdir())) == 1


def test_get_blob_of_unknown_digest_returns_none(tmp_path: Path):
    tl = Timeline(tmp_path)
    assert tl.get_blob("0" * 64) is None


def test_snapshot_stores_digests_for_a_set_of_files(tmp_path: Path):
    tl = Timeline(tmp_path)
    record = tl.snapshot("s1", {"a.py": "content a", "b.py": "content b"})
    assert set(record.payload["files"]) == {"a.py", "b.py"}
    assert tl.get_blob(record.payload["files"]["a.py"]) == "content a"


# ---------------------------------------------------------------------------
# repeat_offenders
# ---------------------------------------------------------------------------


def test_repeat_offenders_across_sessions_with_a_minimum(tmp_path: Path):
    tl = Timeline(tmp_path)
    for i in range(3):
        tl.record_findings(
            f"sess{i}",
            FindingSet.of([Finding(detector="d", verdict=Verdict.FAIL, subject="x.py", message="m")]),
        )
    tl.record_findings(
        "sess3",
        FindingSet.of([Finding(detector="d", verdict=Verdict.FAIL, subject="y.py", message="m")]),
    )
    assert tl.repeat_offenders(minimum=2) == {"x.py": 3}
    assert tl.repeat_offenders(minimum=4) == {}


# ---------------------------------------------------------------------------
# injection_outcomes
# ---------------------------------------------------------------------------


def test_injection_outcomes_distinguishes_re_failed_from_resolved(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.record_injection("s1", Injection(text="t", subjects=("a.py", "b.py"), reason="r"))
    tl.record_findings(
        "s1", FindingSet.of([Finding(detector="d", verdict=Verdict.FAIL, subject="a.py", message="m")])
    )
    outcomes = tl.injection_outcomes()
    assert len(outcomes) == 1
    assert outcomes[0]["subjects"] == ["a.py", "b.py"]
    assert outcomes[0]["re_failed"] == ["a.py"]
    assert outcomes[0]["resolved"] == ["b.py"]


# ---------------------------------------------------------------------------
# forget()
# ---------------------------------------------------------------------------


def test_forget_removes_only_that_session_and_returns_the_count(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("k", session_id="s1")
    tl.append("k", session_id="s2")
    tl.append("k", session_id="s1")

    removed = tl.forget("s1")

    assert removed == 2
    assert len(tl) == 1
    assert [r.session_id for r in tl.records()] == ["s2"]


def test_forget_of_unseen_session_removes_nothing(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("k", session_id="s1")
    assert tl.forget("never-seen") == 0
    assert len(tl) == 1


def test_forget_on_a_never_written_timeline_returns_zero(tmp_path: Path):
    tl = Timeline(tmp_path)
    assert tl.forget("s1") == 0


# ---------------------------------------------------------------------------
# Torn/invalid lines are skipped without raising.
# ---------------------------------------------------------------------------


def test_torn_final_line_is_skipped_without_raising(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("k", session_id="s1")
    with tl.path.open("a", encoding="utf-8") as handle:
        handle.write('{"broken json, no closing brace\n')
    assert len(tl) == 1
    assert [r.kind for r in tl.records()] == ["k"]


def test_blank_lines_are_skipped(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("k", session_id="s1")
    with tl.path.open("a", encoding="utf-8") as handle:
        handle.write("\n\n")
    assert len(tl) == 1


# ---------------------------------------------------------------------------
# Lazy creation, __len__, exists, sessions().
# ---------------------------------------------------------------------------


def test_timeline_file_is_created_lazily(tmp_path: Path):
    tl = Timeline(tmp_path)
    assert not (tmp_path / ".adrift").exists()
    assert tl.exists is False
    tl.append("k", session_id="s1")
    assert (tmp_path / ".adrift" / "timeline.jsonl").is_file()
    assert tl.exists is True


def test_len_reflects_record_count(tmp_path: Path):
    tl = Timeline(tmp_path)
    tl.append("k", session_id="s1")
    tl.append("k", session_id="s2")
    assert len(tl) == 2


# Regression: _read_all used to open the file unconditionally, so len(tl)
# raised FileNotFoundError while tl.records() returned [].
def test_len_on_a_never_written_timeline_is_zero(tmp_path: Path):
    tl = Timeline(tmp_path)
    assert tl.exists is False
    assert tl.records() == []  # this already works, via __iter__'s guard
    assert len(tl) == 0  # __len__ has no such guard and raises instead


def test_sessions_returns_unique_session_ids_in_first_seen_order(tmp_path: Path):
    tl = Timeline(tmp_path)
    sess_a = Session.build("sA", [Event(seq=0, turn=1, kind=EventKind.USER_MESSAGE, text="hi")])
    sess_b = Session.build("sB", [Event(seq=0, turn=1, kind=EventKind.USER_MESSAGE, text="hi")])
    tl.record_session(sess_a)
    tl.record_session(sess_b)
    tl.record_session(sess_a)
    assert tl.sessions() == ["sA", "sB"]
