"""Devin ATIF adapter: the third transcript format, on the same schema."""
import json

import pytest

from adrift.adapters import parse
from adrift.events import FileOp


def _atif(steps):
    return json.dumps({
        "schema_version": "ATIF-v1.7", "session_id": "test-session",
        "agent": {"name": "devin", "model_name": "SWE-2 Max"},
        "steps": steps, "final_metrics": {"total_steps": len(steps)},
    })


def test_parses_tool_calls_and_turns():
    doc = _atif([
        {"step_id": "1", "source": "system",
         "message": "<system_info>Current workspace directories:\n  /tmp/proj (cwd)\n</system_info>"},
        {"step_id": "2", "source": "user", "message": "read the file"},
        {"step_id": "3", "source": "agent", "message": "ok",
         "tool_calls": [{"tool_call_id": "c1", "function_name": "read",
                         "arguments": {"file_path": "/tmp/proj/a.py"}}],
         "observation": {"results": [{"source_call_id": "c1", "content": "x=1"}]}},
        {"step_id": "4", "source": "agent", "message": "done"},
        {"step_id": "5", "source": "user", "message": "now write"},
        {"step_id": "6", "source": "agent",
         "tool_calls": [{"tool_call_id": "c2", "function_name": "exec",
                         "arguments": {"command": "cat b.py"}}],
         "observation": {"results": [{"source_call_id": "c2", "content": "y=2"}]}},
    ])
    s = parse(doc, source="devin")
    assert s.session_id == "test-session"
    assert s.cwd == "/tmp/proj"
    assert s.turn_count == 2
    assert s.meta["model"] == "SWE-2 Max"
    uses = [e.tool_use for e in s.events if e.tool_use]
    assert uses[0].op == FileOp.READ and uses[0].paths == ("a.py",)
    exec_uses = [u for u in uses if u.raw_name == "exec"]
    assert any(u.op == FileOp.READ for u in exec_uses)


def test_partial_read_and_prompt_blob_not_compaction():
    doc = _atif([
        {"step_id": "1", "source": "user", "message": "hi"},
        {"step_id": "2", "source": "system",
         "message": "hooks support PostCompaction events"},  # mentions it, is not one
        {"step_id": "3", "source": "agent",
         "tool_calls": [{"tool_call_id": "c", "function_name": "read",
                         "arguments": {"file_path": "/a.py", "offset": 1, "limit": 5}}]},
    ])
    s = parse(doc, source="devin")
    assert not any(e.kind.value == "compaction" for e in s.events)
    uses = [e.tool_use for e in s.events if e.tool_use]
    assert uses[0].op == FileOp.PARTIAL_READ


def test_sniff_rejects_non_atif():
    from adrift.adapters.devin import DevinAdapter
    assert not DevinAdapter().sniff('{"type": "user", "message": {}}')
    assert DevinAdapter().sniff('{"schema_version": "ATIF-v1.7", "steps": []}')
