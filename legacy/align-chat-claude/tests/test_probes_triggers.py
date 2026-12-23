"""Tests for adrift.probes.triggers (Project Context.md §4/§5, "Triggers, not
a counter" and the middle-of-session targeting implication).

Two design commitments pinned here:

* Probes fire at the pre-compaction boundary (freshest content before the
  summary is written) and before a completion claim -- and a completion claim
  is explicitly *not* evidence the work is finished, so `completion_claims`
  must not read the agent's own account as ground truth (assistant-only,
  thinking excluded).
* §5's degradation research says adherence to earlier-turn instructions
  degrades monotonically, so probe constraints from the *middle* of the
  session, not the ends, and a file that was never read is a coverage gap,
  not a probe target.
"""

from __future__ import annotations

import pytest

from adrift.events import Event, EventKind, Session, ToolUse, FileOp
from adrift.probes.triggers import (
    Trigger,
    completion_claims,
    estimate_context_fill,
    find_triggers,
    middle_turns,
    probe_targets,
)
from adrift.scope import Confidence, ScopeDeclaration, ScopeRule


def _event(kind, text="", turn=0, seq=0, meta=None, tool_use=None):
    return Event(seq=seq, turn=turn, kind=kind, text=text, tool_use=tool_use, meta=meta or {})


def _read_event(seq, turn, path):
    tu = ToolUse(name="read", raw_name="Read", op=FileOp.READ, paths=(path,))
    return Event(seq=seq, turn=turn, kind=EventKind.TOOL_USE, tool_use=tu)


# ---------------------------------------------------------------------------
# completion_claims
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "All tests pass now.",
        "Everything works now.",
        "The implementation is now complete.",
        "This is done.",
        "I've finished the refactor.",
        "I have completed the migration.",
        "That should be it.",
        "It should work now.",
        "Ready to merge.",
        "Fully implemented.",
        "No more issues.",
        "No remaining issues.",
    ],
)
def test_completion_claims_matches_a_range_of_phrasings(text):
    session = Session.build("s", [_event(EventKind.ASSISTANT_MESSAGE, text, turn=1, seq=0)])
    assert len(completion_claims(session)) == 1


@pytest.mark.parametrize(
    "text",
    [
        "I am still working on the tests.",
        "Let's see if this passes.",
        "The tests are failing currently.",
        "I will implement this next.",
        "Working on it now.",
    ],
)
def test_completion_claims_does_not_match_neutral_text(text):
    session = Session.build("s", [_event(EventKind.ASSISTANT_MESSAGE, text, turn=1, seq=0)])
    assert completion_claims(session) == []


def test_completion_claims_excludes_thinking_flagged_messages():
    session = Session.build("s", [
        _event(EventKind.ASSISTANT_MESSAGE, "All tests pass now.", turn=1, seq=0, meta={"thinking": True}),
    ])
    assert completion_claims(session) == []


def test_completion_claims_excludes_user_messages():
    session = Session.build("s", [
        _event(EventKind.USER_MESSAGE, "All tests pass now, right?", turn=1, seq=0),
    ])
    assert completion_claims(session) == []


# ---------------------------------------------------------------------------
# estimate_context_fill
# ---------------------------------------------------------------------------


def test_context_fill_grows_with_content():
    small = Session.build("s", [_event(EventKind.USER_MESSAGE, "x" * 100, turn=1, seq=0)])
    big = Session.build("s", [
        _event(EventKind.USER_MESSAGE, "x" * 100, turn=1, seq=0),
        _event(EventKind.ASSISTANT_MESSAGE, "y" * 200, turn=1, seq=1),
    ])
    assert estimate_context_fill(big, window_tokens=1000) > estimate_context_fill(small, window_tokens=1000)


def test_context_fill_resets_at_a_compaction_event():
    events = [
        _event(EventKind.USER_MESSAGE, "x" * 100, turn=1, seq=0),
        _event(EventKind.ASSISTANT_MESSAGE, "y" * 200, turn=1, seq=1),
    ]
    before_compaction = Session.build("s", events)
    after_compaction = Session.build("s", events + [
        _event(EventKind.COMPACTION, turn=1, seq=2),
        _event(EventKind.USER_MESSAGE, "z" * 10, turn=2, seq=3),
    ])
    assert estimate_context_fill(after_compaction, window_tokens=1000) < estimate_context_fill(
        before_compaction, window_tokens=1000
    )


# ---------------------------------------------------------------------------
# find_triggers
# ---------------------------------------------------------------------------


def test_find_triggers_emits_pre_compaction_at_seq_minus_one():
    events = [
        _event(EventKind.USER_MESSAGE, "hi", turn=1, seq=0),
        _event(EventKind.ASSISTANT_MESSAGE, "ok", turn=1, seq=1),
        _event(EventKind.COMPACTION, turn=1, seq=2),
    ]
    session = Session.build("s", events)
    hits = find_triggers(session)
    pre_compaction_hits = [h for h in hits if h.trigger is Trigger.PRE_COMPACTION]
    assert len(pre_compaction_hits) == 1
    assert pre_compaction_hits[0].seq == 1  # compaction event's seq (2) minus 1


def test_find_triggers_emits_fill_based_pre_compaction_when_over_threshold():
    session = Session.build("s", [_event(EventKind.USER_MESSAGE, "x" * 10_000, turn=1, seq=0)])
    hits = find_triggers(session, fill_threshold=0.001, window_tokens=100)
    pre_compaction_hits = [h for h in hits if h.trigger is Trigger.PRE_COMPACTION]
    assert len(pre_compaction_hits) == 1


def test_find_triggers_does_not_duplicate_pre_compaction_when_a_compaction_event_exists():
    events = [
        _event(EventKind.USER_MESSAGE, "x" * 10_000, turn=1, seq=0),
        _event(EventKind.COMPACTION, turn=1, seq=1),
    ]
    session = Session.build("s", events)
    hits = find_triggers(session, fill_threshold=0.001, window_tokens=100)
    pre_compaction_hits = [h for h in hits if h.trigger is Trigger.PRE_COMPACTION]
    assert len(pre_compaction_hits) == 1
    assert pre_compaction_hits[0].seq == 0  # from the compaction event, not the fill estimate


def test_find_triggers_emits_one_completion_claim_per_claim_sorted_by_seq():
    events = [
        _event(EventKind.USER_MESSAGE, "go", turn=1, seq=0),
        _event(EventKind.ASSISTANT_MESSAGE, "This is done.", turn=1, seq=1),
        _event(EventKind.USER_MESSAGE, "more", turn=2, seq=2),
        _event(EventKind.ASSISTANT_MESSAGE, "All tests pass now.", turn=2, seq=3),
    ]
    session = Session.build("s", events)
    hits = find_triggers(session)
    claim_hits = [h for h in hits if h.trigger is Trigger.COMPLETION_CLAIM]
    assert [h.seq for h in claim_hits] == [1, 3]


def test_find_triggers_overall_result_is_sorted_by_seq():
    events = [
        _event(EventKind.USER_MESSAGE, "go", turn=1, seq=0),
        _event(EventKind.ASSISTANT_MESSAGE, "This is done.", turn=1, seq=1),
        _event(EventKind.COMPACTION, turn=1, seq=2),
    ]
    session = Session.build("s", events)
    hits = find_triggers(session)
    seqs = [h.seq for h in hits]
    assert seqs == sorted(seqs)


# ---------------------------------------------------------------------------
# middle_turns
# ---------------------------------------------------------------------------


class _FakeSessionWithTurnCount:
    def __init__(self, turn_count):
        self.turn_count = turn_count


@pytest.mark.parametrize(
    "total,expected",
    [
        (0, (1, 1)),
        (1, (1, 1)),
        (2, (1, 2)),
        (3, (2, 2)),
        (6, (3, 4)),
        (9, (4, 6)),
        (10, (4, 7)),
    ],
)
def test_middle_turns_exact_values(total, expected):
    assert middle_turns(_FakeSessionWithTurnCount(total)) == expected


# ---------------------------------------------------------------------------
# probe_targets
# ---------------------------------------------------------------------------


def _nine_turn_session_with_reads(read_paths_by_turn):
    events = [_event(EventKind.USER_MESSAGE, "go", turn=1, seq=0)]
    for t in range(2, 10):
        events.append(_event(EventKind.USER_MESSAGE, "turn", turn=t, seq=len(events)))
    for turn, path in read_paths_by_turn:
        events.append(_read_event(len(events), turn, path))
    return Session.build("s", events)


def test_probe_targets_only_considers_files_actually_read():
    # middle_turns(9) == (4, 6); "never_read.py" is declared but never opened.
    session = _nine_turn_session_with_reads([(5, "src/a.py")])
    decl = ScopeDeclaration(
        turn=5, seq=0, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"src/a.py", "src/never_read.py"}),
    )
    targets = probe_targets(session, [decl], limit=5)
    assert targets == ["src/a.py"]
    assert "src/never_read.py" not in targets


def test_probe_targets_orders_middle_declarations_before_edge_declarations():
    session = _nine_turn_session_with_reads([(5, "src/middle.py"), (1, "src/edge.py")])
    decl_middle = ScopeDeclaration(
        turn=5, seq=0, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"src/middle.py"}),
    )
    decl_edge = ScopeDeclaration(
        turn=1, seq=1, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"src/edge.py"}),
    )
    targets = probe_targets(session, [decl_edge, decl_middle], limit=5)
    assert targets[0] == "src/middle.py"
    assert targets == ["src/middle.py", "src/edge.py"]


def test_probe_targets_respects_limit():
    session = _nine_turn_session_with_reads([(5, "src/a.py"), (6, "src/b.py")])
    decl_a = ScopeDeclaration(
        turn=5, seq=0, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"src/a.py"}),
    )
    decl_b = ScopeDeclaration(
        turn=6, seq=1, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"src/b.py"}),
    )
    targets = probe_targets(session, [decl_a, decl_b], limit=1)
    assert len(targets) == 1


def test_probe_targets_deduplicates():
    session = _nine_turn_session_with_reads([(5, "src/a.py")])
    decl_1 = ScopeDeclaration(
        turn=5, seq=0, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"src/a.py"}),
    )
    decl_2 = ScopeDeclaration(
        turn=5, seq=1, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="y", evidence="y", files=frozenset({"src/a.py"}),
    )
    targets = probe_targets(session, [decl_1, decl_2], limit=5)
    assert targets == ["src/a.py"]
    assert targets.count("src/a.py") == 1


# Regression: probe_targets once sorted middle-turn declarations by
# -decl.turn, probing the freshest constraint first. Oldest decays most.
def test_probe_targets_orders_the_oldest_middle_declaration_first():
    # middle_turns(9) == (4, 6). Both declarations are in the middle; turn=4
    # is the oldest (most turns have elapsed since it was made) and, per the
    # module's own docstring ("Ordered by how likely the constraint is to
    # have decayed"), should be probed before turn=6.
    session = _nine_turn_session_with_reads([(4, "old.py"), (6, "new.py")])
    decl_old = ScopeDeclaration(
        turn=4, seq=0, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"old.py"}),
    )
    decl_new = ScopeDeclaration(
        turn=6, seq=1, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="x", evidence="x", files=frozenset({"new.py"}),
    )
    targets = probe_targets(session, [decl_old, decl_new], limit=5)
    assert targets == ["old.py", "new.py"]
