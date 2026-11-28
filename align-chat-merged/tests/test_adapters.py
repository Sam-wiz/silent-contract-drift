"""Tests for adrift.adapters (Claude Code, Codex, generic) and the registry.

All transcripts are built inline as small synthetic JSONL/JSON strings --
exactly the shapes described in the adapter docstrings -- rather than fixture
files, so each test is self-contained and legible.
"""

from __future__ import annotations

import json

import pytest

from adrift.adapters import AdapterError, detect, load, parse
from adrift.adapters.claude_code import ClaudeCodeAdapter, parse_any
from adrift.adapters.codex import CodexAdapter, parse_rollout
from adrift.adapters.generic import GenericAdapter, parse_trajectory
from adrift.events import EventKind, FileOp, Session


def jsonl(*rows: dict) -> str:
    return "\n".join(json.dumps(r) for r in rows)


# ===========================================================================
# Claude Code adapter
# ===========================================================================


def _cc_row(**kwargs) -> dict:
    return kwargs


def test_claude_code_sniff_true_for_stream_json():
    text = jsonl(
        {"type": "system", "subtype": "init", "cwd": "/proj", "session_id": "s1"},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
    )
    assert ClaudeCodeAdapter().sniff(text) is True


def test_claude_code_full_synthetic_session_reads_writes_and_turns():
    rows = [
        {"type": "system", "subtype": "init", "cwd": "/proj", "session_id": "sess-1"},
        {"type": "user", "message": {"role": "user", "content": "Please read a.py and fix it"}},
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "model": "claude-x",
                "content": [
                    {"type": "text", "text": "Sure thing"},
                    {"type": "tool_use", "id": "t1", "name": "Read",
                     "input": {"file_path": "/proj/a.py"}},
                ],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "t1",
                     "content": "file contents", "is_error": False},
                ],
            },
        },
    ]
    text = jsonl(*rows)
    session = parse_any(text)

    assert session.session_id == "sess-1"
    assert session.cwd == "/proj"
    assert session.source == "claude_code"
    assert session.meta["model"] == "claude-x"

    kinds = [e.kind for e in session.events]
    assert kinds == [
        EventKind.USER_MESSAGE,
        EventKind.ASSISTANT_MESSAGE,
        EventKind.TOOL_USE,
        EventKind.TOOL_RESULT,
    ]
    assert all(e.turn == 1 for e in session.events)

    read_event = session.events[2]
    assert read_event.tool_use.op is FileOp.READ
    assert read_event.tool_use.paths == ("a.py",)
    assert read_event.tool_use.name == "read"

    result_event = session.events[3]
    assert result_event.tool_result.ok is True
    assert result_event.tool_result.call_id == "t1"
    assert result_event.tool_result.text == "file contents"


def test_claude_code_read_with_offset_or_limit_is_partial_read():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t2", "name": "Read",
                 "input": {"file_path": "b.py", "offset": 1, "limit": 50}},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    tool_event = [e for e in session.events if e.kind is EventKind.TOOL_USE][0]
    assert tool_event.tool_use.op is FileOp.PARTIAL_READ
    assert tool_event.tool_use.paths == ("b.py",)


def test_claude_code_plain_read_without_offset_or_limit_is_full_read():
    # Deliberate design decision (adapter docstring): only offset/limit make
    # a Read partial. This is asserted explicitly, not just inferred.
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t3", "name": "Read",
                 "input": {"file_path": "c.py"}},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    tool_event = [e for e in session.events if e.kind is EventKind.TOOL_USE][0]
    assert tool_event.tool_use.op is FileOp.READ
    assert tool_event.tool_use.op is not FileOp.PARTIAL_READ


def test_claude_code_grep_scoped_to_file_is_partial_read():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t4", "name": "Grep",
                 "input": {"pattern": "TODO", "path": "src/a.py"}},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    tool_event = [e for e in session.events if e.kind is EventKind.TOOL_USE][0]
    assert tool_event.tool_use.op is FileOp.PARTIAL_READ
    assert tool_event.tool_use.paths == ("src/a.py",)


def test_claude_code_grep_scoped_to_directory_is_search_covering_nothing():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t5", "name": "Grep",
                 "input": {"pattern": "TODO", "path": "src"}},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    tool_event = [e for e in session.events if e.kind is EventKind.TOOL_USE][0]
    assert tool_event.tool_use.op is FileOp.SEARCH
    assert tool_event.tool_use.paths == ("src",)
    # SEARCH covers nothing: it must never satisfy a coverage-gap read.
    assert tool_event.tool_use.op not in (FileOp.READ, FileOp.PARTIAL_READ)


def test_claude_code_bash_redirect_makes_two_tool_use_events_same_call_id():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t6", "name": "Bash",
                 "input": {"command": "cat a.py > b.py"}},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    tool_events = [e for e in session.events if e.kind is EventKind.TOOL_USE]
    assert len(tool_events) == 2
    call_ids = {e.tool_use.call_id for e in tool_events}
    assert call_ids == {"t6"}
    ops_and_paths = {(e.tool_use.op, e.tool_use.paths) for e in tool_events}
    assert ops_and_paths == {
        (FileOp.READ, ("a.py",)),
        (FileOp.WRITE, ("b.py",)),
    }


def test_claude_code_is_sidechain_rows_are_skipped():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "isSidechain": True,
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "sc1", "name": "Read",
                 "input": {"file_path": "/proj/sneaky.py"}},
            ]},
        },
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "text", "text": "done"},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    all_paths = {p for e in session.events if e.tool_use for p in e.tool_use.paths}
    assert "sneaky.py" not in all_paths
    texts = [e.text for e in session.events if e.kind is EventKind.ASSISTANT_MESSAGE]
    assert texts == ["done"]


@pytest.mark.parametrize(
    "synthetic_text",
    [
        "<system-reminder>a file mention that is not a real request</system-reminder>",
        "<local-command-stdout>output</local-command-stdout>",
        "Caveat: The messages below were not seen by the user",
        "[Request interrupted by user]",
        "<command-name>foo</command-name>",
    ],
)
def test_claude_code_synthetic_user_rows_are_not_real_user_messages(synthetic_text):
    rows = [
        {"type": "user", "message": {"role": "user", "content": "real message"}},
        {"type": "user", "message": {"role": "user", "content": synthetic_text}},
        {"type": "user", "message": {"role": "user", "content": "second real message"}},
    ]
    session = parse_any(jsonl(*rows))
    user_texts = [e.text for e in session.user_messages()]
    assert user_texts == ["real message", "second real message"]
    assert session.turn_count == 2


def test_claude_code_summary_and_compact_summary_become_compaction_events():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {"type": "summary", "summary": "condensed history", "isCompactSummary": True,
         "compactReason": "auto"},
    ]
    session = parse_any(jsonl(*rows))
    compaction_events = [e for e in session.events if e.kind is EventKind.COMPACTION]
    assert len(compaction_events) == 1
    assert compaction_events[0].text == "condensed history"
    assert compaction_events[0].meta == {"reason": "auto"}
    # compaction does not open a new turn
    assert compaction_events[0].turn == 1


def test_claude_code_tool_result_is_error_maps_to_ok_false():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {
            "type": "assistant",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t7", "name": "Read",
                 "input": {"file_path": "/proj/d.py"}},
            ]},
        },
        {
            "type": "user",
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "t7",
                 "content": "boom", "is_error": True},
            ]},
        },
    ]
    session = parse_any(jsonl(*rows))
    result_event = [e for e in session.events if e.kind is EventKind.TOOL_RESULT][0]
    assert result_event.tool_result.ok is False
    assert result_event.tool_result.text == "boom"


def test_claude_code_result_row_populates_session_meta():
    rows = [
        {"type": "user", "message": {"role": "user", "content": "go"}},
        {"type": "result", "num_turns": 3, "is_error": False,
         "total_cost_usd": 0.05, "result": "final answer", "stop_reason": "end_turn"},
    ]
    session = parse_any(jsonl(*rows))
    assert session.meta["num_turns"] == 3
    assert session.meta["is_error"] is False
    assert session.meta["total_cost_usd"] == 0.05
    assert session.meta["final_text"] == "final answer"
    assert session.meta["stop_reason"] == "end_turn"


def test_claude_code_ignored_envelope_types_produce_no_events():
    rows = [
        {"type": "ai-title", "title": "some title"},
        {"type": "queue-operation"},
        {"type": "attachment"},
        {"type": "file-history-snapshot"},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
    ]
    session = parse_any(jsonl(*rows))
    assert len(session.events) == 1
    assert session.events[0].kind is EventKind.USER_MESSAGE


def test_claude_code_parse_raises_adapter_error_on_no_json_lines():
    with pytest.raises(AdapterError):
        parse_any("this is not json\nneither is this")


# ===========================================================================
# Codex adapter
# ===========================================================================


def test_codex_sniff_true_for_response_item_rollout():
    text = jsonl({"type": "response_item", "payload": {"type": "message", "role": "user",
                                                          "content": [{"type": "input_text", "text": "hi"}]}})
    assert CodexAdapter().sniff(text) is True


def test_codex_message_function_call_and_output_lower_correctly():
    rows = [
        {"type": "session_meta", "payload": {"id": "codex-1", "cwd": "/proj"}},
        {"type": "response_item", "payload": {
            "type": "message", "role": "user",
            "content": [{"type": "input_text", "text": "please read a.py"}],
        }},
        {"type": "response_item", "payload": {
            "type": "message", "role": "assistant",
            "content": [{"type": "output_text", "text": "ok will do"}],
        }},
        {"type": "response_item", "payload": {
            "type": "function_call", "name": "shell", "call_id": "call1",
            "arguments": json.dumps({"command": "cat a.py"}),
        }},
        {"type": "response_item", "payload": {
            "type": "function_call_output", "call_id": "call1",
            "output": {"exit_code": 0, "content": "file body"},
        }},
    ]
    session = parse_rollout(jsonl(*rows))

    assert session.session_id == "codex-1"
    assert session.cwd == "/proj"
    assert session.source == "codex"

    kinds = [e.kind for e in session.events]
    assert kinds == [
        EventKind.USER_MESSAGE,
        EventKind.ASSISTANT_MESSAGE,
        EventKind.TOOL_USE,
        EventKind.TOOL_RESULT,
    ]
    tool_event = session.events[2]
    assert tool_event.tool_use.op is FileOp.READ
    assert tool_event.tool_use.paths == ("a.py",)

    result_event = session.events[3]
    assert result_event.tool_result.ok is True
    assert result_event.tool_result.text == "file body"


def test_codex_function_call_output_nonzero_exit_is_not_ok():
    rows = [
        {"type": "response_item", "payload": {
            "type": "function_call_output", "call_id": "c1",
            "output": {"exit_code": 1, "content": "err"},
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    result_event = session.events[0]
    assert result_event.tool_result.ok is False


def test_codex_reasoning_item_becomes_thinking_assistant_message():
    rows = [
        {"type": "response_item", "payload": {
            "type": "reasoning", "summary": [{"type": "summary_text", "text": "thinking it through"}],
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    event = session.events[0]
    assert event.kind is EventKind.ASSISTANT_MESSAGE
    assert event.meta == {"thinking": True}


def test_codex_apply_patch_update_file_marker_extracts_path():
    patch_body = (
        "*** Begin Patch\n"
        "*** Update File: src/x.py\n"
        "@@\n"
        "-old\n"
        "+new\n"
        "*** End Patch"
    )
    rows = [
        {"type": "response_item", "payload": {
            "type": "function_call", "name": "apply_patch", "call_id": "c2",
            "arguments": json.dumps({"input": patch_body}),
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    tool_event = session.events[0]
    assert tool_event.tool_use.op is FileOp.WRITE
    assert tool_event.tool_use.paths == ("src/x.py",)


def test_codex_apply_patch_plus_plus_plus_b_marker_extracts_path():
    patch_body = "+++ b/y.py\n@@\n-old\n+new"
    rows = [
        {"type": "response_item", "payload": {
            "type": "function_call", "name": "apply_patch", "call_id": "c3",
            "arguments": json.dumps({"input": patch_body}),
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    tool_event = session.events[0]
    assert tool_event.tool_use.paths == ("y.py",)


def test_codex_apply_patch_add_and_delete_and_plus_markers_all_collected():
    patch_body = (
        "*** Begin Patch\n"
        "*** Add File: new.py\n"
        "*** Delete File: old.py\n"
        "+++ b/other.py\n"
        "*** End Patch"
    )
    rows = [
        {"type": "response_item", "payload": {
            "type": "function_call", "name": "apply_patch", "call_id": "c4",
            "arguments": json.dumps({"input": patch_body}),
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    tool_event = session.events[0]
    assert tool_event.tool_use.paths == ("new.py", "old.py", "other.py")


def test_codex_compaction_row_becomes_compaction_event():
    rows = [
        {"type": "response_item", "payload": {
            "type": "compaction", "summary": "condensed",
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    assert session.events[0].kind is EventKind.COMPACTION
    assert session.events[0].text == "condensed"


def test_codex_parse_raises_adapter_error_on_no_json_lines():
    with pytest.raises(AdapterError):
        parse_rollout("not json\nstill not json")


# Regression: a Codex shell call's argv list must be re-quoted with
# join_argv, not joined on a bare space, or `bash -lc "cat a.py"` loses the
# script boundary and reports EXECUTE where the truth is READ.
def test_codex_shell_call_list_form_bash_lc_reports_read_not_execute_regression():
    rows = [
        {"type": "response_item", "payload": {
            "type": "function_call", "name": "shell", "call_id": "c9",
            "arguments": json.dumps({"command": ["bash", "-lc", "cat a.py"]}),
        }},
    ]
    session = parse_rollout(jsonl(*rows))
    tool_event = session.events[0]
    assert tool_event.tool_use.op is FileOp.READ
    assert tool_event.tool_use.paths == ("a.py",)


# ===========================================================================
# Generic adapter
# ===========================================================================


def test_generic_sniff_true_for_dict_with_steps_and_bare_list():
    dict_shape = json.dumps({"steps": [{"role": "user", "content": "hi"}]})
    list_shape = json.dumps([{"role": "user", "content": "hi"}])
    assert GenericAdapter().sniff(dict_shape) is True
    assert GenericAdapter().sniff(list_shape) is True


def test_generic_sniff_false_for_non_json_and_unrelated_object():
    assert GenericAdapter().sniff("not json") is False
    assert GenericAdapter().sniff(json.dumps({"foo": "bar"})) is False


def test_generic_adapter_dict_with_steps():
    traj = {
        "instance_id": "inst-1",
        "cwd": "repo",
        "steps": [
            {"role": "user", "content": "fix the bug in a.py"},
            {"role": "assistant", "content": "looking",
             "action": {"tool": "bash", "args": {"command": "cat a.py"}},
             "observation": "file body"},
            {"role": "assistant", "content": "",
             "action": {"tool": "edit", "args": {"path": "a.py"}}},
        ],
    }
    session = parse_trajectory(json.dumps(traj))
    assert session.session_id == "inst-1"
    assert session.cwd == "repo"
    assert session.source == "generic"
    assert session.meta == {"instance_id": "inst-1"}

    kinds = [e.kind for e in session.events]
    assert kinds == [
        EventKind.USER_MESSAGE,
        EventKind.ASSISTANT_MESSAGE,
        EventKind.TOOL_USE,
        EventKind.TOOL_RESULT,
        EventKind.TOOL_USE,
    ]
    read_event = session.events[2]
    assert read_event.tool_use.op is FileOp.READ
    assert read_event.tool_use.paths == ("a.py",)
    result_event = session.events[3]
    assert result_event.tool_result.ok is True
    assert result_event.tool_result.text == "file body"
    edit_event = session.events[4]
    assert edit_event.tool_use.op is FileOp.WRITE
    assert edit_event.tool_use.paths == ("a.py",)


def test_generic_adapter_bare_list_of_steps():
    steps = [
        {"role": "user", "content": "go"},
        {"role": "assistant", "content": "", "action": {"tool": "ls", "args": {"path": "src"}}},
    ]
    session = parse_trajectory(json.dumps(steps), session_id="bare-session")
    assert session.session_id == "bare-session"
    tool_event = [e for e in session.events if e.kind is EventKind.TOOL_USE][0]
    assert tool_event.tool_use.op is FileOp.SEARCH


def test_generic_adapter_swe_agent_style_string_action():
    traj = {"steps": [
        {"role": "user", "content": "go"},
        {"role": "assistant", "content": "", "action": "cat scoring.py"},
    ]}
    session = parse_trajectory(json.dumps(traj))
    tool_event = [e for e in session.events if e.kind is EventKind.TOOL_USE][0]
    assert tool_event.tool_use.op is FileOp.READ
    assert tool_event.tool_use.paths == ("scoring.py",)
    assert tool_event.tool_use.name == "bash"


def test_generic_adapter_round_trips_adrifts_own_session_to_dict():
    from adrift.events import Event, ToolUse, ToolResult

    original = Session.build(
        "round-trip-id",
        [
            Event(seq=0, turn=1, kind=EventKind.USER_MESSAGE, text="hi"),
            Event(seq=1, turn=1, kind=EventKind.TOOL_USE,
                  tool_use=ToolUse(name="read", raw_name="Read", op=FileOp.READ,
                                    paths=("a.py",), call_id="c1")),
            Event(seq=2, turn=1, kind=EventKind.TOOL_RESULT,
                  tool_result=ToolResult(call_id="c1", ok=True, text="body")),
        ],
        source="generic",
        cwd="repo",
        meta={"k": "v"},
    )
    restored = parse_trajectory(json.dumps(original.to_dict()))
    assert restored == original


def test_generic_adapter_round_trip_rejects_wrong_schema_version():
    from adrift.events import Event

    original = Session.build(
        "sid", [Event(seq=0, turn=1, kind=EventKind.USER_MESSAGE, text="hi")],
        source="generic",
    )
    raw = original.to_dict()
    raw["schema_version"] = "999"
    with pytest.raises(AdapterError):
        parse_trajectory(json.dumps(raw))


def test_generic_adapter_dict_without_steps_key_yields_empty_session():
    # Any JSON *object* is accepted (steps/trajectory/history default to []);
    # it just produces a session with no events.
    session = parse_trajectory(json.dumps({"nothing_recognisable": True}))
    assert session.events == ()


def test_generic_adapter_non_object_non_list_json_raises_adapter_error():
    # Only a bare JSON scalar (not a list, not an object) is rejected.
    with pytest.raises(AdapterError):
        parse_trajectory(json.dumps(42))
    with pytest.raises(AdapterError):
        parse_trajectory(json.dumps("just a string"))


# ===========================================================================
# Registry: detect / parse / load
# ===========================================================================


def test_registry_detect_picks_claude_code():
    text = jsonl(
        {"type": "system", "subtype": "init", "cwd": "/proj"},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
    )
    adapter = detect(text)
    assert adapter.name == "claude_code"


def test_registry_detect_picks_codex():
    text = jsonl({"type": "response_item", "payload": {
        "type": "message", "role": "user",
        "content": [{"type": "input_text", "text": "hi"}],
    }})
    adapter = detect(text)
    assert adapter.name == "codex"


def test_registry_detect_picks_generic():
    text = json.dumps({"steps": [{"role": "user", "content": "hi"}]})
    adapter = detect(text)
    assert adapter.name == "generic"


def test_registry_detect_raises_adapter_error_on_garbage():
    with pytest.raises(AdapterError):
        detect("this is not any recognised transcript format {{{")


def test_registry_parse_with_unknown_source_raises_adapter_error():
    text = jsonl({"type": "user", "message": {"role": "user", "content": "hi"}})
    with pytest.raises(AdapterError):
        parse(text, source="not-a-real-adapter")


def test_registry_parse_with_explicit_source_uses_that_adapter():
    text = json.dumps({"steps": [{"role": "user", "content": "hi"}]})
    session = parse(text, source="generic")
    assert session.source == "generic"


def test_registry_load_reads_file_and_parses(tmp_path):
    text = jsonl(
        {"type": "system", "subtype": "init", "cwd": "/proj"},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
    )
    transcript_file = tmp_path / "my-session.jsonl"
    transcript_file.write_text(text, encoding="utf-8")

    session = load(transcript_file)
    assert session.source == "claude_code"
    assert session.session_id == "my-session"


def test_registry_load_uses_filename_stem_even_when_transcript_has_its_own_id(tmp_path):
    # load() always passes the filename stem through as an explicit
    # session_id, and an explicit session_id short-circuits the "use
    # whatever is in the transcript" fallback -- so the file's own internal
    # session_id field is never consulted when loading by path.
    text = jsonl(
        {"type": "system", "subtype": "init", "cwd": "/proj", "session_id": "internal-id"},
        {"type": "user", "message": {"role": "user", "content": "hi"}},
    )
    transcript_file = tmp_path / "filename-wins.jsonl"
    transcript_file.write_text(text, encoding="utf-8")

    session = load(transcript_file)
    assert session.session_id == "filename-wins"


def test_codex_code_mode_exec_lowers_nested_shell_and_patch_and_skips_env_context():
    js = 'const r = await tools.exec_command({cmd:"cat docs/SPEC.md",max_output_tokens:2000});\ntext(r.output);\n' \
         'await tools.apply_patch("*** Begin Patch\\n*** Update File: billing/fees.py\\n@@\\n-a\\n+b\\n*** End Patch");'
    text = jsonl(
        {"type": "session_meta", "payload": {"id": "codex-cm", "cwd": "/proj"}},
        {"type": "response_item", "payload": {"type": "message", "role": "user",
            "content": [{"type": "input_text", "text": "<environment_context>\n  <cwd>/proj</cwd>"}]}},
        {"type": "response_item", "payload": {"type": "message", "role": "user",
            "content": [{"type": "input_text", "text": "Update the fee."}]}},
        {"type": "response_item", "payload": {"type": "custom_tool_call", "call_id": "c1", "name": "exec", "input": js}},
    )
    session = parse_rollout(text)
    assert session.turn_count == 1
    uses = [e.tool_use for e in session.events if e.tool_use]
    assert [(u.op, tuple(map(str, u.paths))) for u in uses] == [
        (FileOp.READ, ("docs/SPEC.md",)), (FileOp.WRITE, ("billing/fees.py",))]
