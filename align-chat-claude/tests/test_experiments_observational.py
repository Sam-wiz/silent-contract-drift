"""Tests for adrift.experiments.observational -- the in-the-wild rate (§9B).

The hard practical problem this module solves is that a trajectory is not a
repository, so the file index is reconstructed from the trajectory itself.
That reconstruction can only ever under-count (§9B's docstring: "it can only
make the measured skip rate lower"), so this suite pins the reconstruction
rule (paths from tool calls and from printed output, absolute paths and
Config-excluded paths dropped) as carefully as the rate computation itself.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adrift.config import Config
from adrift.events import EventKind, FileOp, Session, ToolResult, ToolUse, build_events
from adrift.experiments.observational import (
    TrajectoryRecord,
    index_from_session,
    load_corpus,
    measure,
)
from adrift.experiments.stats import Decision
from adrift.fsindex import FileIndex
from adrift.scope import Confidence


# ---------------------------------------------------------------------------
# index_from_session
# ---------------------------------------------------------------------------


def _session_for_index() -> Session:
    raw = [
        {"kind": "user_message", "text": "hi"},
        {
            "kind": "tool_use",
            "tool_use": ToolUse(
                name="read", raw_name="Read", op=FileOp.READ,
                paths=("src/a.py", "/etc/passwd"), args={}, call_id="c1",
            ),
        },
        {
            "kind": "tool_result", "text": "Found a match in src/b.py near line 10",
            "tool_result": ToolResult(call_id="c1", ok=True,
                                      text="Found a match in src/b.py near line 10"),
        },
        {
            "kind": "tool_use",
            "tool_use": ToolUse(
                name="write", raw_name="Write", op=FileOp.WRITE,
                paths=("node_modules/pkg/index.js",), args={}, call_id="c2",
            ),
        },
    ]
    return Session.build("s1", build_events(raw), source="test")


def test_index_from_session_picks_up_tool_call_paths():
    index = index_from_session(_session_for_index())
    assert "src/a.py" in index.files


def test_index_from_session_picks_up_paths_printed_in_tool_result_text():
    index = index_from_session(_session_for_index())
    assert "src/b.py" in index.files


def test_index_from_session_ignores_absolute_paths():
    index = index_from_session(_session_for_index())
    assert not any(p.startswith("/") for p in index.files)
    assert not any(p.endswith("passwd") for p in index.files)


def test_index_from_session_applies_config_exclusions():
    index = index_from_session(_session_for_index(), Config())
    assert not any("node_modules" in p for p in index.files)


def test_index_from_session_honours_extra_paths():
    index = index_from_session(_session_for_index(), extra=["declared/only.py"])
    assert "declared/only.py" in index.files


# ---------------------------------------------------------------------------
# load_corpus
# ---------------------------------------------------------------------------


def test_load_corpus_reads_json_and_jsonl_skips_unparseable_honours_files_key(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()

    good_json = {
        "instance_id": "inst-1",
        "files": ["extra/declared.py"],
        "steps": [
            {"role": "user", "content": "Please look at everything in the app/ directory."},
            {"role": "assistant", "content": "ok",
             "action": {"tool": "read", "args": {"path": "app/a.py"}}},
        ],
    }
    (corpus / "good.json").write_text(json.dumps(good_json), encoding="utf-8")

    good_jsonl_rows = [
        {"type": "system", "subtype": "init", "cwd": "/proj", "session_id": "cc-1"},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
        {"type": "assistant",
         "message": {"role": "assistant", "content": [{"type": "text", "text": "hello"}]}},
    ]
    (corpus / "good.jsonl").write_text(
        "\n".join(json.dumps(r) for r in good_jsonl_rows), encoding="utf-8"
    )

    (corpus / "bad.json").write_text("{not valid json at all", encoding="utf-8")
    (corpus / "notes.txt").write_text("wrong extension, must be ignored", encoding="utf-8")

    records = load_corpus([corpus])

    assert len(records) == 2
    by_name = {Path(r.source_path).name: r for r in records}
    assert set(by_name) == {"good.json", "good.jsonl"}
    assert "extra/declared.py" in by_name["good.json"].index.files


def test_load_corpus_accepts_a_bare_file_path(tmp_path):
    path = tmp_path / "one.json"
    path.write_text(json.dumps({"steps": [{"role": "user", "content": "hi"}]}), encoding="utf-8")
    records = load_corpus([path])
    assert len(records) == 1


def test_load_corpus_empty_directory_returns_no_records(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert load_corpus([empty]) == []


# ---------------------------------------------------------------------------
# measure()
# ---------------------------------------------------------------------------


def _record(session_id: str, text: str, all_paths, read_paths, confidence_dir: str) -> TrajectoryRecord:
    raw = [{"kind": "user_message", "text": text}]
    for index, path in enumerate(read_paths):
        raw.append({
            "kind": "tool_use",
            "tool_use": ToolUse(name="read", raw_name="Read", op=FileOp.READ,
                                paths=(path,), args={}, call_id=f"c{index}"),
        })
    session = Session.build(session_id, build_events(raw), source="test")
    index = FileIndex.from_paths(all_paths, sizes={p: 200 for p in all_paths})
    return TrajectoryRecord(session=session, index=index, source_path=f"{session_id}.json")


def test_measure_session_rate_counts_sessions_with_at_least_one_gap():
    gap_record = _record(
        "gap", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py"], ["widgets/a.py"], "widgets",
    )
    clean_record = _record(
        "clean", "Look at everything in the crates/ directory.",
        ["crates/a.py", "crates/b.py"], ["crates/a.py", "crates/b.py"], "crates",
    )
    result = measure([gap_record, clean_record])

    assert result.session_rate.successes == 1
    assert result.session_rate.trials == 2


def test_measure_file_rate_counts_files_not_sessions():
    gap_record = _record(
        "gap", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py", "widgets/c.py"], ["widgets/a.py"], "widgets",
    )
    result = measure([gap_record])
    assert result.file_rate.successes == 2  # b.py and c.py never opened
    assert result.file_rate.trials == 3


def test_measure_sessions_without_declarations_excluded_from_denominator_but_counted_analysed():
    no_decl = _record("no-decl", "hello, how is it going today", [], [], "")
    gap_record = _record(
        "gap", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py"], ["widgets/a.py"], "widgets",
    )
    result = measure([no_decl, gap_record])

    assert result.sessions_analysed == 2
    assert result.sessions_with_declarations == 1
    assert result.session_rate.trials == 1


def test_measure_per_confidence_and_per_rule_split_correctly():
    direct_record = _record(
        "direct", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py"], ["widgets/a.py"], "widgets",
    )
    inferred_record = _record(
        "inferred", "Please check the gadgets before shipping.",
        ["gadgets/x.py", "gadgets/y.py"], [], "gadgets",
    )
    result = measure([direct_record, inferred_record])

    assert set(result.per_confidence) <= {"direct", "inferred", "explicit"}
    assert "direct" in result.per_confidence
    assert "inferred" in result.per_confidence
    assert result.per_confidence["inferred"].successes == 2  # both gadgets files missed
    assert "universal" in result.per_rule
    assert "named_component" in result.per_rule


def test_measure_min_confidence_filtering_changes_the_result():
    direct_record = _record(
        "direct", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py"], ["widgets/a.py"], "widgets",
    )
    inferred_record = _record(
        "inferred", "Please check the gadgets before shipping.",
        ["gadgets/x.py", "gadgets/y.py"], [], "gadgets",
    )
    lenient = measure([direct_record, inferred_record], min_confidence=Confidence.INFERRED)
    strict = measure([direct_record, inferred_record], min_confidence=Confidence.DIRECT)

    assert lenient.sessions_with_declarations == 2
    assert strict.sessions_with_declarations == 1
    assert lenient.session_rate.trials != strict.session_rate.trials


# ---------------------------------------------------------------------------
# ObservationalResult
# ---------------------------------------------------------------------------


def test_observational_result_report_contains_rates_and_decision_line():
    gap_record = _record(
        "gap", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py"], ["widgets/a.py"], "widgets",
    )
    result = measure([gap_record])
    text = result.report()
    assert "sessions with >=1 skipped in-scope file" in text
    assert "declared files never opened" in text
    assert "Decision rule (§9):" in text


def test_observational_result_to_dict_shape():
    gap_record = _record(
        "gap", "Look at everything in the widgets/ directory.",
        ["widgets/a.py", "widgets/b.py"], ["widgets/a.py"], "widgets",
    )
    result = measure([gap_record])
    d = result.to_dict()
    assert set(d) == {
        "sessions_analysed", "sessions_with_declarations", "session_rate",
        "file_rate", "per_confidence", "per_rule", "decision", "decision_reason",
    }
    assert d["decision"] in {"build", "stop", "inconclusive"}


def test_measure_empty_corpus_gives_zero_trial_rates_and_inconclusive_decision():
    result = measure([])
    assert result.sessions_analysed == 0
    assert result.session_rate.trials == 0
    assert result.file_rate.trials == 0
    decision, why = result.decision
    assert decision is Decision.INCONCLUSIVE
    assert "no trials" in why
