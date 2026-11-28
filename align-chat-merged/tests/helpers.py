"""Small builders for constructing sessions and detector contexts in tests.

Not a conftest.py -- plain functions the test modules import directly, in
keeping with the source's own preference for explicit construction over
fixture magic. Each row-builder returns a dict shaped for
`adrift.events.build_events`; `bash()` returns a *list* of dicts because a
single shell command can carry several distinct file effects sharing one
call id, exactly as `adrift.adapters.claude_code._lower_tool_use` lowers it.
"""

from __future__ import annotations

import uuid
from typing import Any, Mapping

from adrift.config import Config
from adrift.detectors.base import DetectorContext
from adrift.events import FileOp, Session, ToolResult, ToolUse, build_events
from adrift.fsindex import FileIndex, FileSystem, InMemoryFileSystem
from adrift.paths import parse_bash


def _call_id() -> str:
    return f"call-{uuid.uuid4().hex[:8]}"


# ---------------------------------------------------------------------------
# session assembly
# ---------------------------------------------------------------------------


def make_session(
    *rows: Mapping[str, Any] | list[Mapping[str, Any]],
    session_id: str = "s",
    cwd: str | None = None,
    source: str = "test",
    meta: Mapping[str, Any] | None = None,
) -> Session:
    """Build a Session from row dicts, flattening the lists `bash()` returns."""
    flat: list[Mapping[str, Any]] = []
    for row in rows:
        if isinstance(row, list):
            flat.extend(row)
        else:
            flat.append(row)
    events = build_events(flat, cwd=cwd)
    return Session.build(session_id, events, source=source, cwd=cwd, meta=meta)


# ---------------------------------------------------------------------------
# row builders
# ---------------------------------------------------------------------------


def user(text: str, ts: float | None = None) -> dict:
    return {"kind": "user_message", "text": text, "ts": ts}


def assistant(text: str, ts: float | None = None) -> dict:
    return {"kind": "assistant_message", "text": text, "ts": ts}


def read(
    path: str,
    call_id: str | None = None,
    offset: int | None = None,
    limit: int | None = None,
    ts: float | None = None,
) -> dict:
    """A Read tool call. Partial iff `offset` or `limit` is given."""
    partial = offset is not None or limit is not None
    args: dict[str, Any] = {"file_path": path}
    if offset is not None:
        args["offset"] = offset
    if limit is not None:
        args["limit"] = limit
    return {
        "kind": "tool_use",
        "ts": ts,
        "tool_use": ToolUse(
            name="read", raw_name="Read",
            op=FileOp.PARTIAL_READ if partial else FileOp.READ,
            paths=(path,), args=args, call_id=call_id or _call_id(),
        ),
    }


def edit(path: str, old: str, new: str, call_id: str | None = None, ts: float | None = None) -> dict:
    return {
        "kind": "tool_use",
        "ts": ts,
        "tool_use": ToolUse(
            name="edit", raw_name="Edit", op=FileOp.WRITE,
            paths=(path,),
            args={"file_path": path, "old_string": old, "new_string": new},
            call_id=call_id or _call_id(),
        ),
    }


def write(path: str, content: str, call_id: str | None = None, ts: float | None = None) -> dict:
    return {
        "kind": "tool_use",
        "ts": ts,
        "tool_use": ToolUse(
            name="write", raw_name="Write", op=FileOp.WRITE,
            paths=(path,), args={"file_path": path, "content": content},
            call_id=call_id or _call_id(),
        ),
    }


def bash(
    command: str,
    call_id: str | None = None,
    ts: float | None = None,
    cwd: str | None = None,
) -> list[dict]:
    """One or more `tool_use` rows, grouped by effect the way the real
    Claude Code adapter groups a Bash call -- so `cat a.py > b.py` becomes
    two rows sharing `call_id`, and a plain `pytest ...` becomes one.
    """
    cid = call_id or _call_id()
    effects = parse_bash(command, cwd)
    if not effects:
        return [{
            "kind": "tool_use",
            "ts": ts,
            "tool_use": ToolUse(name="bash", raw_name="Bash", op=FileOp.NONE,
                                paths=(), args={"command": command}, call_id=cid),
        }]
    grouped: dict[FileOp, list[str]] = {}
    for eff in effects:
        grouped.setdefault(FileOp.from_effect(eff.effect), []).append(eff.path)
    return [
        {
            "kind": "tool_use",
            "ts": ts,
            "tool_use": ToolUse(
                name="bash", raw_name="Bash", op=op,
                paths=tuple(dict.fromkeys(paths)),
                args={"command": command}, call_id=cid,
            ),
        }
        for op, paths in grouped.items()
    ]


def result(call_id: str, text: str = "", ok: bool = True, ts: float | None = None) -> dict:
    return {
        "kind": "tool_result",
        "ts": ts,
        "text": text,
        "tool_result": ToolResult(call_id=call_id, ok=ok, text=text),
    }


def compaction(text: str = "", ts: float | None = None) -> dict:
    return {"kind": "compaction", "text": text, "ts": ts}


# ---------------------------------------------------------------------------
# detector context assembly
# ---------------------------------------------------------------------------


def make_ctx(
    session: Session,
    files: Mapping[str, int | str] | None = None,
    config: Config | None = None,
    fs: FileSystem | None = None,
    mtimes: Mapping[str, float] | None = None,
) -> DetectorContext:
    """Build a `FileIndex` (and, if any file value is a string, an
    `InMemoryFileSystem`) and wrap them in a `DetectorContext`.

    `files` maps path -> size in bytes (int) or full content (str). A str
    value both sets the indexed size and becomes readable through `fs`, which
    `dangling_requirement` and `staleness` both consult.
    """
    cfg = config or Config()
    files = files or {}
    if fs is None:
        contents = {p: v for p, v in files.items() if isinstance(v, str)}
        if contents:
            fs = InMemoryFileSystem(contents=dict(contents), mtimes=dict(mtimes or {}))
    sizes = {
        p: (len(v.encode("utf-8")) if isinstance(v, str) else int(v))
        for p, v in files.items()
    }
    index = FileIndex.from_paths(files.keys(), sizes=sizes, mtimes=mtimes, config=cfg)
    return DetectorContext(session=session, index=index, config=cfg, fs=fs)
