"""Tests for the trigger reordering (Next Analysis.md §0.1, §3) and the
search-crediting extension to `DetectorContext`.

Two source changes are covered here, and each test is pinned to *why* the
behaviour exists, not just what it returns:

* `adrift.probes.triggers` -- §0.1's correction that instruction-following
  failure (36.49%) dwarfs context loss (4.30%), so `Trigger.INSTRUCTION_TIME`
  and `Trigger.STALE_READ` are now the primary triggers and
  `Trigger.PRE_COMPACTION` is demoted to secondary (it fired zero times across
  63 real sessions).

* `adrift.detectors.base.DetectorContext` -- §3's point that an index query
  (a search) is a legitimate way to acquire knowledge without a `Read` event,
  so the coverage detector must credit search results as partial reads or it
  false-positives on anyone who navigates by search.
"""

from __future__ import annotations

import pytest

from adrift.detectors import coverage_gap
from adrift.events import FileOp, ToolUse
from adrift.probes.triggers import PRIMARY_TRIGGERS, Trigger, find_triggers
from adrift.scope import Confidence, ScopeDeclaration, ScopeRule
from helpers import assistant, compaction, make_ctx, make_session, read, result, user, write

# ---------------------------------------------------------------------------
# local builders (helpers.py has no search/MCP-tool row builder)
# ---------------------------------------------------------------------------


def _search_call(
    directory: str,
    call_id: str,
    name: str = "search",
    raw_name: str = "Grep",
    op: FileOp = FileOp.SEARCH,
) -> dict:
    """A `tool_use` row for a search-shaped or MCP-shaped call.

    A real Grep over a directory names no file in its own arguments -- the
    directory is metadata, not a path the file-op machinery ever reads --
    which is exactly the case `search_results()` exists to handle.
    """
    return {
        "kind": "tool_use",
        "tool_use": ToolUse(
            name=name, raw_name=raw_name, op=op,
            paths=(), args={"pattern": "TODO", "path": directory}, call_id=call_id,
        ),
    }


def _decl(turn: int, files=(), unbounded: bool = False, seq: int = 0) -> ScopeDeclaration:
    return ScopeDeclaration(
        turn=turn, seq=seq, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset(files), unbounded=unbounded,
    )


def _turns(n: int) -> list:
    """`n` turns, each a user/assistant pair -- seq 2*(t-1) is turn t's start."""
    rows = []
    for t in range(1, n + 1):
        rows += [user(f"turn {t}"), assistant(f"ack {t}")]
    return rows


# ---------------------------------------------------------------------------
# Trigger enum and PRIMARY_TRIGGERS
# ---------------------------------------------------------------------------


def test_trigger_has_exactly_four_members_with_expected_values():
    assert len(Trigger) == 4
    assert {t.name: t.value for t in Trigger} == {
        "INSTRUCTION_TIME": "instruction_time",
        "STALE_READ": "stale_read",
        "COMPLETION_CLAIM": "completion_claim",
        "PRE_COMPACTION": "pre_compaction",
    }


def test_primary_triggers_is_exactly_instruction_time_then_stale_read():
    # §0.1's correction, pinned: PRE_COMPACTION is no longer primary.
    assert PRIMARY_TRIGGERS == (Trigger.INSTRUCTION_TIME, Trigger.STALE_READ)


def test_pre_compaction_and_completion_claim_are_not_primary():
    assert Trigger.PRE_COMPACTION not in PRIMARY_TRIGGERS
    assert Trigger.COMPLETION_CLAIM not in PRIMARY_TRIGGERS


# ---------------------------------------------------------------------------
# find_triggers -- INSTRUCTION_TIME
# ---------------------------------------------------------------------------


def test_instruction_time_emits_one_hit_per_bounded_declaration_with_files():
    session = make_session(user("go"), assistant("ok"))
    decls = [_decl(turn=1, files={"a.py"}), _decl(turn=1, files={"b.py", "c.py"})]
    hits = find_triggers(session, declarations=decls, only_primary=True)
    instruction_hits = [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME]
    assert len(instruction_hits) == 2


@pytest.mark.parametrize(
    "decl",
    [
        _decl(turn=1, files={"a.py"}, unbounded=True),
        _decl(turn=1, files=()),
    ],
    ids=["unbounded", "empty_files"],
)
def test_instruction_time_skips_unbounded_or_empty_declarations(decl):
    session = make_session(user("go"))
    hits = find_triggers(session, declarations=[decl], only_primary=True)
    assert [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME] == []


def test_instruction_time_lands_on_first_event_at_or_after_due_turn():
    # 5 turns of user/assistant pairs: seq 0..9, turn t starts at seq 2*(t-1).
    session = make_session(*_turns(5))
    decl = _decl(turn=1, files={"a.py"})
    hits = find_triggers(session, declarations=[decl], check_after_turns=2, only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME]
    # due = 1 + 2 = 3; turn 3 starts at seq 4.
    assert hit.seq == 4
    assert hit.turn == 3


@pytest.mark.parametrize(
    "check_after_turns,expected_seq,expected_turn",
    [
        (1, 2, 2),
        (2, 4, 3),
        (5, 10, 6),
    ],
)
def test_instruction_time_honours_check_after_turns(check_after_turns, expected_seq, expected_turn):
    session = make_session(*_turns(6))  # seq 0..11, turn_count == 6
    decl = _decl(turn=1, files={"a.py"})
    hits = find_triggers(
        session, declarations=[decl], check_after_turns=check_after_turns, only_primary=True,
    )
    [hit] = [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME]
    assert hit.seq == expected_seq
    assert hit.turn == expected_turn


def test_instruction_time_lands_on_last_event_when_check_never_comes_due():
    session = make_session(*_turns(3))  # turn_count == 3, last event seq == 5
    decl = _decl(turn=3, files={"a.py"})
    hits = find_triggers(session, declarations=[decl], check_after_turns=5, only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME]
    # due = 3 + 5 = 8, which the session never reaches: "the session finished
    # without ever opening these" -- lands on the last event, turn clamped.
    assert hit.seq == session.events[-1].seq == 5
    assert hit.turn == session.turn_count == 3


def test_instruction_time_on_empty_session_does_not_raise_and_lands_at_seq_zero():
    session = make_session()
    decl = _decl(turn=0, files={"a.py"})
    hits = find_triggers(session, declarations=[decl], only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME]
    assert hit.seq == 0
    assert hit.turn == 0


def test_instruction_time_reason_names_declaring_turn_and_file_count():
    session = make_session(user("go"))
    decl = _decl(turn=7, files={"a.py", "b.py", "c.py"})
    hits = find_triggers(session, declarations=[decl], only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.INSTRUCTION_TIME]
    assert "turn 7" in hit.reason
    assert "3 file(s)" in hit.reason


# ---------------------------------------------------------------------------
# find_triggers -- STALE_READ
# ---------------------------------------------------------------------------


def test_stale_read_one_hit_per_distinct_subject_deduplicated_first_seen_order():
    session = make_session(user("go"))
    hits = find_triggers(session, stale_subjects=["b.py", "a.py", "b.py"], only_primary=True)
    stale_hits = [h for h in hits if h.trigger is Trigger.STALE_READ]
    assert len(stale_hits) == 2
    assert "b.py" in stale_hits[0].reason
    assert "a.py" in stale_hits[1].reason


def test_stale_read_turn_is_the_last_read_turn():
    session = make_session(
        user("t1"), read("x.py", call_id="r1"),
        user("t2"), read("x.py", call_id="r2"),
    )
    hits = find_triggers(session, stale_subjects=["x.py"], only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.STALE_READ]
    assert hit.turn == 2


def test_stale_read_falls_back_to_turn_count_when_subject_never_read():
    session = make_session(user("t1"), assistant("a1"), user("t2"), assistant("a2"))
    hits = find_triggers(session, stale_subjects=["never.py"], only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.STALE_READ]
    assert hit.turn == session.turn_count == 2


def test_stale_read_seq_is_the_sessions_last_event_seq_not_the_reads_seq():
    session = make_session(user("t1"), read("x.py", call_id="r1"), assistant("done"))
    read_seq = session.last_read("x.py").seq
    hits = find_triggers(session, stale_subjects=["x.py"], only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.STALE_READ]
    assert hit.seq == session.events[-1].seq
    assert hit.seq != read_seq


def test_stale_read_reason_names_subject_and_the_turn_it_was_read_on():
    session = make_session(user("t1"), read("core.py", call_id="r1"))
    hits = find_triggers(session, stale_subjects=["core.py"], only_primary=True)
    [hit] = [h for h in hits if h.trigger is Trigger.STALE_READ]
    assert "core.py" in hit.reason
    assert "turn 1" in hit.reason


def test_stale_read_absent_when_no_stale_subjects_given():
    session = make_session(user("go"))
    hits = find_triggers(session, only_primary=True)
    assert [h for h in hits if h.trigger is Trigger.STALE_READ] == []


# ---------------------------------------------------------------------------
# find_triggers -- composition
# ---------------------------------------------------------------------------


def test_only_primary_excludes_compaction_and_completion_claim_scan_entirely():
    session = make_session(
        user("read a.py"), assistant("ok"),
        compaction(),
        user("more"), assistant("This is done."),
    )
    decl = _decl(turn=1, files={"a.py"})
    hits = find_triggers(
        session, declarations=[decl], stale_subjects=["b.py"], only_primary=True,
    )
    triggers = {h.trigger for h in hits}
    assert triggers and triggers <= {Trigger.INSTRUCTION_TIME, Trigger.STALE_READ}
    assert Trigger.PRE_COMPACTION not in triggers
    assert Trigger.COMPLETION_CLAIM not in triggers


def test_only_primary_false_still_returns_the_secondary_triggers():
    # Regression: demoting PRE_COMPACTION must not delete it or COMPLETION_CLAIM.
    session = make_session(
        user("read a.py"), assistant("ok"),
        compaction(),
        user("more"), assistant("This is done."),
    )
    decl = _decl(turn=1, files={"a.py"})
    hits = find_triggers(
        session, declarations=[decl], stale_subjects=["b.py"], only_primary=False,
    )
    triggers = {h.trigger for h in hits}
    assert Trigger.PRE_COMPACTION in triggers
    assert Trigger.COMPLETION_CLAIM in triggers
    assert Trigger.INSTRUCTION_TIME in triggers
    assert Trigger.STALE_READ in triggers


def test_hits_sharing_a_seq_are_ordered_deterministically_by_seq_then_trigger_value():
    session = make_session(user("hi"), assistant("This is done."))
    hits = find_triggers(session, stale_subjects=["x.py"])  # x.py is never read
    last_seq = session.events[-1].seq
    tied = [h for h in hits if h.seq == last_seq]
    # "completion_claim" < "stale_read" lexicographically.
    assert [h.trigger for h in tied] == [Trigger.COMPLETION_CLAIM, Trigger.STALE_READ]


def test_find_triggers_defaults_behave_as_before_the_reorder():
    session = make_session(user("hi"), assistant("ok"), compaction())
    hits = find_triggers(session)
    assert [h for h in hits if h.trigger is Trigger.PRE_COMPACTION]
    assert [h for h in hits if h.trigger in (Trigger.INSTRUCTION_TIME, Trigger.STALE_READ)] == []


# ---------------------------------------------------------------------------
# DetectorContext.search_results and files_read
# ---------------------------------------------------------------------------


def test_search_over_directory_credits_named_indexed_files_as_partial_reads():
    session = make_session(
        user("look around"),
        _search_call("src", call_id="c1"),
        result("c1", text="src/a.py:1:TODO\nsrc/b.py:4:TODO\nsrc/c.py:9:TODO\n"),
    )
    ctx = make_ctx(session, files={"src/a.py": 200, "src/b.py": 200, "src/c.py": 200})
    with_partial = ctx.files_read(include_partial=True)
    without_partial = ctx.files_read(include_partial=False)
    assert {"src/a.py", "src/b.py", "src/c.py"} <= with_partial
    assert without_partial.isdisjoint({"src/a.py", "src/b.py", "src/c.py"})


def test_search_credited_files_are_reported_partial_not_never_opened_by_coverage_gap():
    session = make_session(
        user("look at src"),
        _search_call("src", call_id="c1"),
        result("c1", text="src/a.py:1:TODO\nsrc/b.py:4:TODO\nsrc/c.py:9:TODO\n"),
    )
    ctx = make_ctx(session, files={"src/a.py": 200, "src/b.py": 200, "src/c.py": 200})
    decl = ScopeDeclaration(
        turn=1, seq=0, rule=ScopeRule.EXPLICIT_DIR, confidence=Confidence.DIRECT,
        trigger="src", evidence="look at src",
        files=frozenset({"src/a.py", "src/b.py", "src/c.py"}),
    )
    findings = coverage_gap.run(ctx.with_declarations([decl]))
    assert len(findings) == 3
    for finding in findings:
        assert finding.meta["partial"] is True
        assert "partially" in finding.message
        assert "never opened" not in finding.message


def test_search_result_path_not_in_the_index_is_ignored():
    session = make_session(
        user("look around"),
        _search_call("src", call_id="c1"),
        result("c1", text="src/a.py:1:TODO\nsome/made/up.py:2:TODO\n"),
    )
    ctx = make_ctx(session, files={"src/a.py": 200})
    assert ctx.search_results() == frozenset({"src/a.py"})
    assert "some/made/up.py" not in ctx.files_read(include_partial=True)


def test_unknown_mcp_style_tool_result_credits_indexed_files():
    session = make_session(
        user("query the index"),
        _search_call("", call_id="c1", name="other", raw_name="mcp_code_index", op=FileOp.NONE),
        result("c1", text="Found symbol Foo in src/a.py and src/b.py."),
    )
    ctx = make_ctx(session, files={"src/a.py": 200, "src/b.py": 200})
    assert ctx.search_results() == frozenset({"src/a.py", "src/b.py"})
    assert {"src/a.py", "src/b.py"} <= ctx.files_read(include_partial=True)


def test_tool_call_without_a_result_event_contributes_nothing():
    session = make_session(
        user("look around"),
        _search_call("src", call_id="orphan"),   # no matching result row
        _search_call("docs", call_id="c2"),
        result("c2", text="docs/readme.md: TODO"),
    )
    ctx = make_ctx(session, files={"src/a.py": 200, "docs/readme.md": 200})
    assert ctx.search_results() == frozenset({"docs/readme.md"})
    assert "src/a.py" not in ctx.search_results()


def test_read_tool_result_text_does_not_leak_extra_coverage():
    session = make_session(
        user("read target"),
        read("src/target.py", call_id="c1"),
        result("c1", text="... see also src/sneaky.py for context ..."),
    )
    ctx = make_ctx(session, files={"src/target.py": 200, "src/sneaky.py": 200})
    assert ctx.files_read(include_partial=True) == {"src/target.py"}
    assert ctx.search_results() == frozenset()


def test_write_tool_result_text_does_not_leak_extra_coverage():
    session = make_session(
        user("write target"),
        write("src/target.py", "new content", call_id="c1"),
        result("c1", text="wrote src/target.py, related: src/sneaky.py"),
    )
    ctx = make_ctx(session, files={"src/target.py": 200, "src/sneaky.py": 200})
    assert ctx.search_results() == frozenset()
    assert "src/sneaky.py" not in ctx.files_read(include_partial=True)


def test_glob_expansion_and_search_crediting_combine_in_one_session():
    session = make_session(
        user("sweep and search"),
        read("src/*.py", call_id="c1"),
        _search_call("docs", call_id="c2"),
        result("c2", text="docs/readme.md: TODO"),
    )
    ctx = make_ctx(session, files={"src/g1.py": 100, "src/g2.py": 100, "docs/readme.md": 100})
    with_partial = ctx.files_read(include_partial=True)
    without_partial = ctx.files_read(include_partial=False)
    assert with_partial == {"src/g1.py", "src/g2.py", "docs/readme.md"}
    assert without_partial == {"src/g1.py", "src/g2.py"}


def test_search_results_empty_when_no_search_calls_present():
    session = make_session(user("hi"), assistant("ok"))
    ctx = make_ctx(session, files={"src/a.py": 200})
    assert ctx.search_results() == frozenset()
