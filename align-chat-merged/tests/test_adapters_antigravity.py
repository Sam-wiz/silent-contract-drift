"""Antigravity CLI adapter: transcript_full.jsonl steps with a harness cwd header."""
import json

from adrift.adapters import detect, parse
from adrift.events import FileOp


def _log(steps, cwd="/tmp/proj"):
    rows = [{"agy_meta": {"cwd": cwd, "model": "gemini-4-neon-medium"}}] + steps
    return "\n".join(json.dumps(r) for r in rows)


def _user(i, text):
    return {"step_index": i, "source": "USER_EXPLICIT", "type": "USER_INPUT", "content": text,
            "created_at": "2026-12-04T05:00:00Z"}


def _plan(i, calls, text=""):
    return {"step_index": i, "source": "MODEL", "type": "PLANNER_RESPONSE", "content": text,
            "tool_calls": [{"name": n, "args": a} for n, a in calls]}


def test_turns_reads_writes_and_shell():
    doc = _log([
        _user(0, "read the spec"),
        _plan(1, [("read_file", {"Path": "/tmp/proj/docs/SPEC.md"})], "ok"),
        {"step_index": 2, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "server restart"},
        _user(3, "write code"),
        _plan(4, [("edit_file", {"Path": "/tmp/proj/a.py", "Target": "x", "Replacement": "y"}),
                  ("run_command", {"CommandLine": "cat docs/SPEC.md", "Cwd": "/tmp/proj"}),
                  ("read_file", {"Path": "/tmp/proj/b.py", "StartLine": 1, "EndLine": 5}),
                  ("grep_search", {"SearchPath": "/tmp/proj/docs/SPEC.md", "Query": "fee"})]),
    ])
    assert detect(doc).name == "antigravity"
    s = parse(doc, source="antigravity")
    assert s.cwd == "/tmp/proj"
    assert s.turn_count == 2
    uses = [(e.turn, e.tool_use) for e in s.events if e.tool_use]
    assert uses[0][0] == 1 and uses[0][1].op == FileOp.READ and uses[0][1].paths == ("docs/SPEC.md",)
    ops = [(u.raw_name, u.op, u.paths) for t, u in uses if t == 2]
    assert ("edit_file", FileOp.WRITE, ("a.py",)) in ops
    assert ("run_command", FileOp.READ, ("docs/SPEC.md",)) in ops
    assert ("read_file", FileOp.PARTIAL_READ, ("b.py",)) in ops
    assert ("grep_search", FileOp.PARTIAL_READ, ("docs/SPEC.md",)) in ops


def test_system_messages_do_not_open_turns():
    doc = _log([_user(0, "hi"), {"step_index": 1, "source": "SYSTEM", "type": "USER_INPUT", "content": "x"}])
    assert parse(doc, source="antigravity").turn_count == 1
