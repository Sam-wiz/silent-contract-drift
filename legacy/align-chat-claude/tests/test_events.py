"""Tests for adrift.events (Project Context.md §6.6, §6.2)."""

from __future__ import annotations

import pytest

from adrift.events import (
    SCHEMA_VERSION,
    Event,
    EventKind,
    FileOp,
    Session,
    ToolResult,
    ToolUse,
    build_events,
)
from adrift.paths import Effect


# ---------------------------------------------------------------------------
# FileOp
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "op,expected",
    [
        (FileOp.READ, True),
        (FileOp.PARTIAL_READ, True),
        (FileOp.WRITE, False),
        (FileOp.DELETE, False),
        (FileOp.EXECUTE, False),
        (FileOp.SEARCH, False),
        (FileOp.NONE, False),
    ],
)
def test_file_op_is_read(op, expected):
    assert op.is_read is expected


@pytest.mark.parametrize(
    "op,expected",
    [
        (FileOp.READ, False),
        (FileOp.PARTIAL_READ, False),
        (FileOp.WRITE, True),
        (FileOp.DELETE, True),
        (FileOp.EXECUTE, False),
        (FileOp.SEARCH, False),
        (FileOp.NONE, False),
    ],
)
def test_file_op_is_mutation(op, expected):
    assert op.is_mutation is expected


@pytest.mark.parametrize(
    "effect,expected_op",
    [
        (Effect.READ, FileOp.READ),
        (Effect.PARTIAL_READ, FileOp.PARTIAL_READ),
        (Effect.WRITE, FileOp.WRITE),
        (Effect.DELETE, FileOp.DELETE),
        (Effect.EXECUTE, FileOp.EXECUTE),
    ],
)
def test_file_op_from_effect_every_member(effect, expected_op):
    assert FileOp.from_effect(effect) is expected_op


# ---------------------------------------------------------------------------
# build_events: seq / turn bookkeeping and path normalisation
# ---------------------------------------------------------------------------


def test_build_events_seq_is_monotonic():
    raw = [
        {"kind": "assistant_message", "text": "a"},
        {"kind": "user_message", "text": "b"},
        {"kind": "assistant_message", "text": "c"},
    ]
    events = build_events(raw)
    assert [e.seq for e in events] == [0, 1, 2]


def test_build_events_turn_increments_only_on_user_message():
    raw = [
        {"kind": "assistant_message", "text": "before any user msg"},
        {"kind": "user_message", "text": "turn 1"},
        {"kind": "assistant_message", "text": "still turn 1"},
        {"kind": "tool_use", "tool_use": ToolUse(name="bash", raw_name="Bash")},
        {"kind": "user_message", "text": "turn 2"},
        {"kind": "assistant_message", "text": "turn 2 reply"},
    ]
    events = build_events(raw)
    assert [e.turn for e in events] == [0, 1, 1, 1, 2, 2]


def test_build_events_before_first_user_message_is_turn_zero():
    raw = [
        {"kind": "session_start", "text": ""},
        {"kind": "assistant_message", "text": "greetings"},
    ]
    events = build_events(raw)
    assert all(e.turn == 0 for e in events)


def test_build_events_normalizes_tool_use_paths_against_cwd():
    raw = [
        {
            "kind": "tool_use",
            "tool_use": ToolUse(
                name="read", raw_name="Read", op=FileOp.READ,
                paths=("/proj/src/a.py",), args={}, call_id="1",
            ),
        },
    ]
    events = build_events(raw, cwd="/proj")
    assert events[0].tool_use.paths == ("src/a.py",)


def test_build_events_normalizes_tool_use_dict_paths_against_cwd():
    raw = [
        {
            "kind": "tool_use",
            "tool_use": {
                "name": "read", "raw_name": "Read", "op": "read",
                "paths": ["/proj/a.py"], "args": {}, "call_id": "1",
            },
        },
    ]
    events = build_events(raw, cwd="/proj")
    assert events[0].tool_use.paths == ("a.py",)


def test_build_events_no_cwd_leaves_paths_relative_as_given():
    raw = [
        {
            "kind": "tool_use",
            "tool_use": ToolUse(name="read", raw_name="Read", op=FileOp.READ,
                                 paths=("a.py",), call_id="1"),
        },
    ]
    events = build_events(raw)
    assert events[0].tool_use.paths == ("a.py",)


def test_build_events_preserves_tool_result_and_meta():
    raw = [
        {
            "kind": "tool_result",
            "tool_result": {"call_id": "c1", "ok": False, "text": "boom"},
            "meta": {"tool": "Bash"},
            "ts": 12.5,
        },
    ]
    events = build_events(raw)
    ev = events[0]
    assert ev.tool_result == ToolResult(call_id="c1", ok=False, text="boom")
    assert ev.meta == {"tool": "Bash"}
    assert ev.ts == 12.5


# ---------------------------------------------------------------------------
# Session.build / __len__ / __iter__
# ---------------------------------------------------------------------------


def _ev(seq, turn=0, kind=EventKind.ASSISTANT_MESSAGE, **kwargs) -> Event:
    return Event(seq=seq, turn=turn, kind=kind, **kwargs)


def test_session_build_sorts_by_seq():
    scrambled = [_ev(3), _ev(1), _ev(0), _ev(2)]
    session = Session.build("sid", scrambled)
    assert [e.seq for e in session.events] == [0, 1, 2, 3]


def test_session_len_and_iter():
    events = [_ev(0), _ev(1), _ev(2)]
    session = Session.build("sid", events)
    assert len(session) == 3
    assert list(session) == list(session.events)
    assert [e.seq for e in session] == [0, 1, 2]


# ---------------------------------------------------------------------------
# file views
# ---------------------------------------------------------------------------


def _tool_event(seq, op, paths, name="bash", turn=1, call_id=None) -> Event:
    return Event(
        seq=seq, turn=turn, kind=EventKind.TOOL_USE,
        tool_use=ToolUse(name=name, raw_name=name, op=op, paths=paths, call_id=call_id),
    )


def test_files_read_include_partial_true_vs_false():
    events = [
        _tool_event(0, FileOp.READ, ("a.py",)),
        _tool_event(1, FileOp.PARTIAL_READ, ("b.py",)),
    ]
    session = Session.build("sid", events)
    assert session.files_read(include_partial=True) == {"a.py", "b.py"}
    assert session.files_read(include_partial=False) == {"a.py"}


def test_files_modified_covers_write_and_delete_only():
    events = [
        _tool_event(0, FileOp.WRITE, ("c.py",)),
        _tool_event(1, FileOp.DELETE, ("d.py",)),
        _tool_event(2, FileOp.READ, ("a.py",)),
    ]
    session = Session.build("sid", events)
    assert session.files_modified() == {"c.py", "d.py"}


def test_files_touched_excludes_search():
    events = [
        _tool_event(0, FileOp.READ, ("a.py",)),
        _tool_event(1, FileOp.WRITE, ("b.py",)),
        _tool_event(2, FileOp.SEARCH, ("some_dir",)),
    ]
    session = Session.build("sid", events)
    touched = session.files_touched()
    assert touched == {"a.py", "b.py"}
    assert "some_dir" not in touched


def test_first_read_and_last_read():
    events = [
        _tool_event(0, FileOp.READ, ("x.py",)),
        _tool_event(5, FileOp.PARTIAL_READ, ("x.py",)),
        _tool_event(10, FileOp.READ, ("x.py",)),
    ]
    session = Session.build("sid", events)
    assert session.first_read("x.py", include_partial=True).seq == 0
    assert session.last_read("x.py", include_partial=True).seq == 10


def test_last_read_include_partial_false_ignores_later_partial_read():
    events = [
        _tool_event(0, FileOp.READ, ("y.py",)),
        _tool_event(5, FileOp.PARTIAL_READ, ("y.py",)),  # latest overall, but partial
    ]
    session = Session.build("sid", events)
    assert session.last_read("y.py", include_partial=True).seq == 5
    assert session.last_read("y.py", include_partial=False).seq == 0


def test_first_read_returns_none_when_never_read():
    session = Session.build("sid", [_tool_event(0, FileOp.WRITE, ("z.py",))])
    assert session.first_read("z.py") is None
    assert session.last_read("z.py") is None


def test_last_op_returns_latest_matching_event():
    events = [
        _tool_event(0, FileOp.WRITE, ("a.py",)),
        _tool_event(1, FileOp.READ, ("a.py",)),
        _tool_event(2, FileOp.WRITE, ("a.py",)),
    ]
    session = Session.build("sid", events)
    result = session.last_op("a.py", FileOp.WRITE)
    assert result is not None
    assert result.seq == 2


def test_last_op_returns_none_when_no_match():
    session = Session.build("sid", [_tool_event(0, FileOp.READ, ("a.py",))])
    assert session.last_op("a.py", FileOp.DELETE) is None


# ---------------------------------------------------------------------------
# turns / messages / tool_uses
# ---------------------------------------------------------------------------


def test_events_in_turn_and_turn_count():
    raw = [
        {"kind": "user_message", "text": "t1"},
        {"kind": "assistant_message", "text": "r1"},
        {"kind": "user_message", "text": "t2"},
        {"kind": "assistant_message", "text": "r2"},
        {"kind": "assistant_message", "text": "r2b"},
    ]
    session = Session.build("sid", build_events(raw))
    assert session.turn_count == 2
    turn2 = session.events_in_turn(2)
    assert len(turn2) == 3
    assert all(e.turn == 2 for e in turn2)


def test_turn_count_zero_for_empty_session():
    session = Session.build("sid", [])
    assert session.turn_count == 0


def test_user_messages_and_assistant_messages():
    raw = [
        {"kind": "user_message", "text": "hello"},
        {"kind": "assistant_message", "text": "hi there"},
        {"kind": "assistant_message", "text": "more"},
        {"kind": "user_message", "text": "second"},
    ]
    session = Session.build("sid", build_events(raw))
    user_texts = [e.text for e in session.user_messages()]
    assistant_texts = [e.text for e in session.assistant_messages()]
    assert user_texts == ["hello", "second"]
    assert assistant_texts == ["hi there", "more"]


def test_tool_uses_filters_by_op_and_name():
    events = [
        _tool_event(0, FileOp.READ, ("a.py",), name="read"),
        _tool_event(1, FileOp.WRITE, ("b.py",), name="edit"),
        _tool_event(2, FileOp.READ, ("c.py",), name="bash"),
    ]
    session = Session.build("sid", events)
    reads = session.tool_uses(op=FileOp.READ)
    assert {e.tool_use.paths[0] for e in reads} == {"a.py", "c.py"}

    named = session.tool_uses(name="edit")
    assert len(named) == 1
    assert named[0].tool_use.paths == ("b.py",)

    both = session.tool_uses(op=FileOp.READ, name="bash")
    assert len(both) == 1
    assert both[0].tool_use.paths == ("c.py",)

    none_match = session.tool_uses(op=FileOp.DELETE)
    assert none_match == []


def test_tool_uses_excludes_non_tool_use_events():
    events = [
        _ev(0, kind=EventKind.USER_MESSAGE, text="hi"),
        _tool_event(1, FileOp.READ, ("a.py",)),
    ]
    session = Session.build("sid", events)
    assert len(session.tool_uses()) == 1


# ---------------------------------------------------------------------------
# truncated
# ---------------------------------------------------------------------------


def test_truncated_keeps_only_seq_less_than_at_seq():
    events = [_ev(0), _ev(1), _ev(2), _ev(3)]
    session = Session.build("sid", events, meta={"k": "v"})
    truncated = session.truncated(2)
    assert [e.seq for e in truncated.events] == [0, 1]
    # boundary: seq == at_seq is excluded, not included
    assert 2 not in [e.seq for e in truncated.events]


def test_truncated_is_a_real_copy():
    events = [_ev(0), _ev(1), _ev(2)]
    session = Session.build("sid", events, meta={"k": "v"})
    truncated = session.truncated(2)
    assert truncated is not session
    assert truncated.meta is not session.meta
    truncated.meta["k"] = "mutated"
    assert session.meta["k"] == "v"
    # original session is untouched
    assert len(session.events) == 3


def test_truncated_preserves_session_identity_fields():
    session = Session.build("sid-123", [_ev(0), _ev(1)], source="codex", cwd="proj")
    truncated = session.truncated(1)
    assert truncated.session_id == "sid-123"
    assert truncated.source == "codex"
    assert truncated.cwd == "proj"


# ---------------------------------------------------------------------------
# serialisation round-trip
# ---------------------------------------------------------------------------


def _full_session() -> Session:
    events = [
        Event(seq=0, turn=0, kind=EventKind.SESSION_START, text="start",
              ts=1.0, meta={"k": "v"}),
        Event(seq=1, turn=1, kind=EventKind.USER_MESSAGE, text="do it", ts=2.0),
        Event(
            seq=2, turn=1, kind=EventKind.TOOL_USE, ts=3.0,
            tool_use=ToolUse(
                name="read", raw_name="Read", op=FileOp.READ,
                paths=("a.py",), args={"file_path": "a.py"}, call_id="c1",
            ),
        ),
        Event(
            seq=3, turn=1, kind=EventKind.TOOL_RESULT, ts=4.0,
            tool_result=ToolResult(call_id="c1", ok=False, text="boom"),
            meta={"tool": "Read"},
        ),
        Event(seq=4, turn=1, kind=EventKind.COMPACTION, text="summary",
              meta={"reason": "auto"}),
    ]
    return Session.build(
        "sid-full", events, source="claude_code", cwd="proj",
        meta={"model": "claude", "num_turns": 1},
    )


def test_to_dict_from_dict_round_trip_preserves_every_field():
    session = _full_session()
    restored = Session.from_dict(session.to_dict())
    assert restored == session
    assert restored.events[3].tool_result == ToolResult(call_id="c1", ok=False, text="boom")
    assert restored.events[3].meta == {"tool": "Read"}
    assert restored.events[2].tool_use.args == {"file_path": "a.py"}
    assert restored.meta == {"model": "claude", "num_turns": 1}


def test_to_json_from_json_round_trip_preserves_every_field():
    session = _full_session()
    text = session.to_json(indent=2)
    restored = Session.from_json(text)
    assert restored == session


def test_to_dict_stamps_schema_version():
    session = _full_session()
    assert session.to_dict()["schema_version"] == SCHEMA_VERSION


def test_from_dict_raises_on_wrong_schema_version():
    session = _full_session()
    raw = session.to_dict()
    raw["schema_version"] = "999"
    with pytest.raises(ValueError):
        Session.from_dict(raw)


def test_from_dict_missing_schema_version_defaults_to_current():
    session = _full_session()
    raw = session.to_dict()
    del raw["schema_version"]
    restored = Session.from_dict(raw)
    assert restored.session_id == session.session_id
