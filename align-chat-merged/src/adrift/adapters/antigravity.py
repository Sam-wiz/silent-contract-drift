"""Antigravity CLI (`agy`) adapter.

`agy` writes one JSON object per step to
``~/.gemini/antigravity-cli/brain/<conversation>/.system_generated/logs/transcript_full.jsonl``:
``{"step_index", "source", "type", "content", "tool_calls": [{"name", "args"}], ...}``.
A ``USER_INPUT`` step from ``USER_EXPLICIT`` opens a turn; ``PLANNER_RESPONSE``
steps carry the model's text and tool calls; ``GENERIC`` steps carry tool output.
Resumed conversations append to the same file. The log records no working
directory, so the harness prepends one ``{"agy_meta": {"cwd": ...}}`` line.

Tools seen: ``read_file``/``view_file`` (``Path``/``AbsolutePath``, optional line
range), ``write_file``/``write_to_file``/``replace_file_content``/
``multi_replace_file_content`` (``Path``/``TargetFile``), ``run_command``
(``CommandLine``, ``Cwd``), ``grep_search`` (``SearchPath``), ``list_dir`` and
``find_by_name``. As for Claude Code, a search scoped to one file is a
PARTIAL_READ; scoped to a directory it is a SEARCH.
"""

from __future__ import annotations

import json
from typing import Any, Mapping

from adrift.adapters.base import AdapterError
from adrift.events import Event, EventKind, FileOp, Session, ToolUse
from adrift.paths import normalize, parse_bash

__all__ = ["AntigravityAdapter"]

_READ = {"read_file", "view_file", "view_code_item", "view_file_outline"}
_WRITE = {"write_file", "write_to_file", "replace_file_content", "multi_replace_file_content", "edit_file",
          "create_file"}
_SHELL = {"run_command", "run_shell_command", "shell"}
_SEARCH = {"grep_search", "codebase_search", "search_file"}


def _arg(args: Mapping[str, Any], *keys: str) -> Any:
    for k in keys:
        if k in args and args[k] not in (None, ""):
            return args[k]
    return None


class AntigravityAdapter:
    name = "antigravity"

    def sniff(self, text: str, window: int = 5) -> bool:
        for line in text.splitlines()[:window]:
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, Mapping) and ("agy_meta" in obj or ("step_index" in obj and "source" in obj)):
                return True
        return False

    def parse(self, text: str, session_id: str | None = None) -> Session:
        rows = []
        for line in text.splitlines():
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, Mapping):
                rows.append(obj)
        if not rows:
            raise AdapterError("no JSON lines found")
        events: list[Event] = []
        turn = 0
        cwd = None

        def emit(**kw) -> None:
            events.append(Event(seq=len(events), turn=turn, **kw))

        for row in rows:
            if isinstance(row.get("agy_meta"), Mapping):  # header written by the harness
                cwd = normalize(str(row["agy_meta"].get("cwd") or "")) or cwd
                continue
            ts = _ts(row.get("created_at"))
            if row.get("type") == "USER_INPUT" and row.get("source") == "USER_EXPLICIT":
                turn += 1
                emit(kind=EventKind.USER_MESSAGE, text=str(row.get("content") or ""), ts=ts)
                continue
            if row.get("type") != "PLANNER_RESPONSE":
                continue
            for call in row.get("tool_calls") or []:
                name = str(call.get("name") or "")
                args = call.get("args") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {"input": args}
                for use in _lower(name, args, cwd):
                    emit(kind=EventKind.TOOL_USE, ts=ts, tool_use=use)
            if row.get("content"):
                emit(kind=EventKind.ASSISTANT_MESSAGE, text=str(row["content"]), ts=ts)
        return Session.build(session_id=str(session_id or "unknown"), events=events,
                             source="antigravity", cwd=cwd)


def _lower(name: str, args: Mapping[str, Any], cwd) -> list[ToolUse]:
    low = name.lower()
    if low in _READ:
        path = _arg(args, "Path", "AbsolutePath", "File", "FilePath", "path")
        partial = _arg(args, "StartLine", "EndLine", "Offset", "Limit") is not None
        return [ToolUse(name="read", raw_name=name, op=FileOp.PARTIAL_READ if partial else FileOp.READ,
                        paths=(normalize(str(path), cwd),) if path else (), args=dict(args))]
    if low in _WRITE:
        path = _arg(args, "Path", "TargetFile", "AbsolutePath", "File", "path")
        return [ToolUse(name="edit", raw_name=name, op=FileOp.WRITE,
                        paths=(normalize(str(path), cwd),) if path else (), args=dict(args))]
    if low in _SHELL:
        command = str(_arg(args, "CommandLine", "Command", "command") or "")
        where = _arg(args, "Cwd") or cwd
        effects = parse_bash(command, where)
        if not effects:
            return [ToolUse(name="bash", raw_name=name, op=FileOp.NONE, paths=(), args=dict(args))]
        grouped: dict[FileOp, list[str]] = {}
        for eff in effects:
            grouped.setdefault(FileOp.from_effect(eff.effect), []).append(eff.path)
        return [ToolUse(name="bash", raw_name=name, op=op, paths=tuple(dict.fromkeys(p)), args=dict(args))
                for op, p in grouped.items()]
    if low in _SEARCH:
        path = str(_arg(args, "SearchPath", "Path", "path") or "")
        is_file = bool(path) and "." in path.rsplit("/", 1)[-1]
        return [ToolUse(name="search", raw_name=name, op=FileOp.PARTIAL_READ if is_file else FileOp.SEARCH,
                        paths=(normalize(path, cwd),) if path else (), args=dict(args))]
    return [ToolUse(name="other", raw_name=name, op=FileOp.NONE, paths=(), args=dict(args))]


def _ts(raw) -> float | None:
    if not raw:
        return None
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None
