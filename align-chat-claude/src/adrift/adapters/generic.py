"""Generic trajectory adapter.

For the observational study (§9B) the corpus is SWE-bench / SWE-EVO /
Terminal-Bench style trajectories, which are neither Claude Code nor Codex.
Rather than write an adapter per benchmark, this reads one small documented
shape and expects the corpus loader to map into it:

    {"instance_id": "...", "cwd": "repo",
     "steps": [{"role": "user", "content": "..."},
               {"role": "assistant", "content": "...",
                "action": {"tool": "bash", "args": {"command": "cat a.py"}},
                "observation": "..."}]}

Also accepts a bare list of steps, and accepts adrift's own serialised
`Session` (so a saved analysis round-trips through the same door).
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Sequence

from adrift.adapters.base import AdapterError
from adrift.events import SCHEMA_VERSION, Event, EventKind, FileOp, Session, ToolResult, ToolUse
from adrift.paths import join_argv, normalize, parse_bash

__all__ = ["GenericAdapter", "parse_trajectory"]

_OP_BY_TOOL = {
    "read": FileOp.READ,
    "open": FileOp.READ,
    "cat": FileOp.READ,
    "view": FileOp.PARTIAL_READ,
    "goto": FileOp.PARTIAL_READ,
    "scroll_down": FileOp.PARTIAL_READ,
    "search_file": FileOp.PARTIAL_READ,
    "search_dir": FileOp.SEARCH,
    "find_file": FileOp.SEARCH,
    "ls": FileOp.SEARCH,
    "edit": FileOp.WRITE,
    "write": FileOp.WRITE,
    "create": FileOp.WRITE,
    "submit": FileOp.NONE,
}


class GenericAdapter:
    name = "generic"

    def sniff(self, text: str) -> bool:
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            return False
        if isinstance(obj, list):
            return True
        return isinstance(obj, Mapping) and ("steps" in obj or "events" in obj)

    def parse(self, text: str, session_id: str | None = None) -> Session:
        return parse_trajectory(text, session_id=session_id)


def parse_trajectory(text: str | Mapping | Sequence, session_id: str | None = None) -> Session:
    obj = json.loads(text) if isinstance(text, str) else text

    if isinstance(obj, Mapping) and "events" in obj and "session_id" in obj:
        if str(obj.get("schema_version", SCHEMA_VERSION)) != SCHEMA_VERSION:
            raise AdapterError(f"unsupported schema version {obj.get('schema_version')!r}")
        return Session.from_dict(obj)

    if isinstance(obj, Sequence) and not isinstance(obj, (str, bytes)):
        steps: Sequence = obj
        meta: Mapping = {}
    elif isinstance(obj, Mapping):
        steps = obj.get("steps") or obj.get("trajectory") or obj.get("history") or []
        meta = obj
    else:
        raise AdapterError("trajectory must be a list of steps or an object containing one")

    cwd = normalize(str(meta.get("cwd"))) if meta.get("cwd") else None
    sid = session_id or str(meta.get("instance_id") or meta.get("id") or "unknown")

    events: list[Event] = []
    seq = 0
    turn = 0

    def emit(**kwargs) -> None:
        nonlocal seq
        events.append(Event(seq=seq, turn=turn, **kwargs))
        seq += 1

    for index, step in enumerate(steps):
        if not isinstance(step, Mapping):
            continue
        role = step.get("role", "assistant")
        content = step.get("content") or step.get("thought") or ""
        if role in {"user", "human", "instruction"}:
            turn += 1
            emit(kind=EventKind.USER_MESSAGE, text=str(content))
            continue
        if content:
            emit(kind=EventKind.ASSISTANT_MESSAGE, text=str(content))

        action = step.get("action")
        if action is None:
            continue
        if isinstance(action, str):
            # SWE-agent style: the action *is* a shell command line.
            action = {"tool": "bash", "args": {"command": action}}
        if not isinstance(action, Mapping):
            continue

        tool = str(action.get("tool") or action.get("name") or "bash").lower()
        args = action.get("args") if isinstance(action.get("args"), Mapping) else {}
        call_id = str(action.get("id") or f"step-{index}")

        for use in _lower(tool, args, call_id, cwd):
            emit(kind=EventKind.TOOL_USE, tool_use=use)

        if "observation" in step or "result" in step:
            observation = str(step.get("observation") or step.get("result") or "")
            emit(kind=EventKind.TOOL_RESULT, text=observation,
                 tool_result=ToolResult(call_id=call_id,
                                        ok=not step.get("is_error", False),
                                        text=observation),
                 meta={"tool": tool})

    return Session.build(session_id=sid, events=events, source="generic", cwd=cwd,
                         meta={k: v for k, v in meta.items() if k in {"instance_id", "model", "repo"}})


def _lower(tool: str, args: Mapping[str, Any], call_id: str, cwd) -> list[ToolUse]:
    if tool in {"bash", "shell", "run", "execute", "exec"}:
        command = args.get("command") or args.get("cmd") or ""
        if isinstance(command, list):
            command = join_argv(command)
        effects = parse_bash(str(command), cwd)
        if not effects:
            return [ToolUse(name="bash", raw_name=tool, op=FileOp.NONE, paths=(),
                            args=dict(args), call_id=call_id)]
        grouped: dict[FileOp, list[str]] = {}
        for eff in effects:
            grouped.setdefault(FileOp.from_effect(eff.effect), []).append(eff.path)
        return [ToolUse(name="bash", raw_name=tool, op=op, paths=tuple(dict.fromkeys(paths)),
                        args=dict(args), call_id=call_id)
                for op, paths in grouped.items()]

    op = _OP_BY_TOOL.get(tool, FileOp.NONE)
    path = args.get("path") or args.get("file_path") or args.get("file") or ""
    name = {FileOp.READ: "read", FileOp.PARTIAL_READ: "read", FileOp.WRITE: "edit",
            FileOp.SEARCH: "search"}.get(op, "other")
    return [ToolUse(name=name, raw_name=tool, op=op,
                    paths=(normalize(str(path), cwd),) if path else (),
                    args=dict(args), call_id=call_id)]
