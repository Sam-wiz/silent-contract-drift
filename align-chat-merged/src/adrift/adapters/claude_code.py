"""Claude Code adapter.

Handles both shapes Claude Code emits, because they are the two ways a user
actually gets a transcript into this tool:

* ``--output-format stream-json`` -- what the experiment harness captures when
  it drives an agent itself.
* ``~/.claude/projects/<slug>/<session-id>.jsonl`` -- the on-disk transcript,
  what a user points at to analyse a session that already happened.

They share content blocks but disagree on envelopes, so `parse` sniffs per
line rather than per file: a concatenation of both still parses.

Two classification decisions here are load-bearing and deliberate:

* A ``Read`` with ``offset``/``limit`` is a PARTIAL_READ, not a READ. Reading
  lines 1-50 of a 2000-line file is not reading the file, and a coverage
  detector that says otherwise will report success on the exact behaviour the
  origin incident was about.
* A ``Grep`` scoped to a directory is a SEARCH and covers nothing. Scoped to a
  single file it is a PARTIAL_READ. Seeing three matching lines is not reading.
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Mapping

from adrift.adapters.base import AdapterError
from adrift.events import Event, EventKind, FileOp, Session, ToolResult, ToolUse
from adrift.paths import Effect, normalize, parse_bash

__all__ = ["ClaudeCodeAdapter", "parse_stream_json", "parse_transcript"]

#: Envelope types in the on-disk transcript that carry no session semantics.
_IGNORED_TYPES = frozenset({
    "ai-title", "last-prompt", "queue-operation", "attachment", "file-history-snapshot",
    "system", "rate_limit_event", "diagnostics", "hook-event",
})

_READ_TOOLS = {"read", "notebookread"}
_WRITE_TOOLS = {"write", "edit", "multiedit", "notebookedit", "applypatch", "update"}
_SEARCH_TOOLS = {"glob", "ls", "listdir"}


class ClaudeCodeAdapter:
    name = "claude_code"

    #: Envelope discriminators that only Claude Code emits. Sniffing scans a
    #: window rather than the first line, because a real transcript opens with
    #: bookkeeping rows (`ai-title`, `queue-operation`) that carry no clue.
    _MARKERS = frozenset({
        "assistant", "user", "result", "summary", "ai-title", "last-prompt",
        "queue-operation", "attachment", "file-history-snapshot",
    })

    def sniff(self, text: str, window: int = 40) -> bool:
        seen = 0
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            seen += 1
            if seen > window:
                break
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(obj, dict):
                continue
            rtype = obj.get("type")
            if rtype in self._MARKERS:
                # Discriminate from Codex, which also uses role-bearing rows.
                if "payload" in obj or "record_type" in obj:
                    return False
                return True
            if rtype == "system" and obj.get("subtype"):
                return True
        return False

    def parse(self, text: str, session_id: str | None = None) -> Session:
        return parse_any(text, session_id=session_id)


def parse_any(text: str, session_id: str | None = None) -> Session:
    """Parse either Claude Code shape (or a file containing both)."""
    rows = _read_jsonl(text)
    if not rows:
        raise AdapterError("no JSON lines found")
    return _lower(rows, session_id=session_id)


# Kept as named entry points because the CLI and the experiment harness ask for
# one shape specifically and a clear error beats a silent mis-parse.
parse_stream_json = parse_any
parse_transcript = parse_any


def _read_jsonl(text: str) -> list[dict]:
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue  # a partial write at the tail is normal on a live session
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def _lower(rows: list[dict], session_id: str | None) -> Session:
    cwd = None
    sid = session_id
    model = None
    for row in rows:
        cwd = cwd or row.get("cwd") or (row.get("type") == "system" and row.get("cwd")) or None
        sid = sid or row.get("session_id") or row.get("sessionId")
        model = model or row.get("model") or (row.get("message") or {}).get("model")
    cwd = normalize(cwd) if cwd else None

    events: list[Event] = []
    seq = 0
    turn = 0
    pending_tool_names: dict[str, str] = {}
    result_meta: dict[str, Any] = {}

    def emit(**kwargs) -> None:
        nonlocal seq
        events.append(Event(seq=seq, turn=turn, **kwargs))
        seq += 1

    for row in rows:
        rtype = row.get("type")
        ts = _timestamp(row)

        if rtype in _IGNORED_TYPES:
            # `system/init` is the one system row worth keeping: it fixes cwd.
            continue
        if rtype == "result":
            result_meta = {
                "num_turns": row.get("num_turns"),
                "is_error": row.get("is_error"),
                "total_cost_usd": row.get("total_cost_usd"),
                "final_text": row.get("result", ""),
                "stop_reason": row.get("stop_reason"),
            }
            continue
        if rtype in {"summary", "compact"} or row.get("isCompactSummary"):
            turn = turn  # compaction does not advance the user-turn counter
            emit(kind=EventKind.COMPACTION, text=_as_text(row.get("summary") or ""), ts=ts,
                 meta={"reason": row.get("compactReason", "unknown")})
            continue
        if row.get("isSidechain"):
            # Subagent traffic. Real work, but not the session under analysis;
            # it gets its own Session if anyone asks for it.
            continue

        message = row.get("message")
        if not isinstance(message, Mapping):
            continue
        role = message.get("role") or ("assistant" if rtype == "assistant" else "user")
        content = message.get("content")

        if role == "user":
            blocks = _blocks(content)
            tool_results = [b for b in blocks if b.get("type") == "tool_result"]
            if tool_results:
                for block in tool_results:
                    emit(kind=EventKind.TOOL_RESULT, ts=ts,
                         text=_as_text(block.get("content")),
                         tool_result=ToolResult(
                             call_id=block.get("tool_use_id"),
                             ok=not block.get("is_error", False),
                             text=_as_text(block.get("content")),
                         ),
                         meta={"tool": pending_tool_names.get(block.get("tool_use_id", ""), "")})
                continue
            text = _as_text(content)
            if not text.strip():
                continue
            if _is_synthetic_user_text(text):
                continue
            turn += 1
            emit(kind=EventKind.USER_MESSAGE, text=text, ts=ts,
                 meta={"source": row.get("promptSource", "")})
            continue

        # assistant
        for block in _blocks(content):
            btype = block.get("type")
            if btype == "text":
                text = block.get("text", "")
                if text.strip():
                    emit(kind=EventKind.ASSISTANT_MESSAGE, text=text, ts=ts)
            elif btype == "thinking":
                emit(kind=EventKind.ASSISTANT_MESSAGE, text=block.get("thinking", ""),
                     ts=ts, meta={"thinking": True})
            elif btype == "tool_use":
                call_id = block.get("id")
                raw_name = block.get("name", "")
                pending_tool_names[call_id or ""] = raw_name
                for use in _lower_tool_use(raw_name, block.get("input") or {}, call_id, cwd):
                    emit(kind=EventKind.TOOL_USE, ts=ts, tool_use=use)

    return Session.build(
        session_id=sid or "unknown",
        events=events,
        source="claude_code",
        cwd=cwd,
        meta={"model": model, **result_meta},
    )


def _lower_tool_use(
    raw_name: str,
    args: Mapping[str, Any],
    call_id: str | None,
    cwd: str | None,
) -> list[ToolUse]:
    """Normalise one Claude Code tool call into zero or more `ToolUse`.

    Bash is the interesting case: `cat a.py > b.py` is one call with two
    different effects, so it becomes two `ToolUse` records sharing a call_id.
    """
    lowered = raw_name.lower()

    if lowered in _READ_TOOLS:
        path = args.get("file_path") or args.get("notebook_path") or ""
        partial = args.get("offset") is not None or args.get("limit") is not None
        return [ToolUse(
            name="read", raw_name=raw_name,
            op=FileOp.PARTIAL_READ if partial else FileOp.READ,
            paths=(normalize(str(path), cwd),) if path else (),
            args=dict(args), call_id=call_id,
        )]

    if lowered in _WRITE_TOOLS:
        path = args.get("file_path") or args.get("notebook_path") or args.get("path") or ""
        return [ToolUse(
            name="edit" if lowered != "write" else "write", raw_name=raw_name,
            op=FileOp.WRITE,
            paths=(normalize(str(path), cwd),) if path else (),
            args=dict(args), call_id=call_id,
        )]

    if lowered == "grep":
        path = str(args.get("path") or "")
        # A grep over a directory covers nothing; over a single file it is a
        # partial read. We cannot tell directory from file without the tree, so
        # we use the shape of the argument and let the detector be strict.
        looks_like_file = bool(path) and "." in path.rsplit("/", 1)[-1]
        glob_arg = args.get("glob")
        return [ToolUse(
            name="search", raw_name=raw_name,
            op=FileOp.PARTIAL_READ if looks_like_file else FileOp.SEARCH,
            paths=(normalize(path, cwd),) if path else (),
            args=dict(args), call_id=call_id,
        )]

    if lowered in _SEARCH_TOOLS:
        path = str(args.get("path") or args.get("pattern") or "")
        return [ToolUse(
            name="search", raw_name=raw_name, op=FileOp.SEARCH,
            paths=(normalize(path, cwd),) if path else (),
            args=dict(args), call_id=call_id,
        )]

    if lowered == "bash":
        command = str(args.get("command", ""))
        effects = parse_bash(command, cwd)
        if not effects:
            return [ToolUse(name="bash", raw_name=raw_name, op=FileOp.NONE,
                            paths=(), args=dict(args), call_id=call_id)]
        grouped: dict[FileOp, list[str]] = {}
        for eff in effects:
            grouped.setdefault(FileOp.from_effect(eff.effect), []).append(eff.path)
        return [
            ToolUse(name="bash", raw_name=raw_name, op=op,
                    paths=tuple(dict.fromkeys(paths)), args=dict(args), call_id=call_id)
            for op, paths in grouped.items()
        ]

    return [ToolUse(name="other", raw_name=raw_name, op=FileOp.NONE,
                    paths=(), args=dict(args), call_id=call_id)]


def _blocks(content: Any) -> list[dict]:
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    if isinstance(content, list):
        return [b for b in content if isinstance(b, Mapping)]
    return []


def _as_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, Mapping):
                parts.append(block.get("text") or _as_text(block.get("content")) or "")
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(p for p in parts if p)
    if isinstance(content, Mapping):
        return content.get("text") or ""
    return str(content)


#: Prefixes that mark a user-role row the harness wrote to itself.
_SYNTHETIC_PREFIXES = (
    "<system-reminder>",
    "<local-command-stdout>",
    "<local-command-stderr>",
    "<command-name>",
    "<command-message>",
    "<user-prompt-submit-hook>",
    "<bash-input>",
    "<bash-stdout>",
    "<task-notification>",
    "[SYSTEM NOTIFICATION",
    "[Request interrupted",
    "Caveat: The messages below",
    "API Error",
    # Claude Code's own auto-continue after a dropped stream.
    "Your response above was cut off mid-stream.",
)


def _is_synthetic_user_text(text: str) -> bool:
    """Filter out the user-role messages the harness writes to itself.

    These are not instructions and must never be treated as declared scope. A
    `<system-reminder>` mentioning a file is not the user asking for it to be
    read, and a `<task-notification>` quoting a subagent's bug report -- which
    is full of paths like `src/adrift/config.py` -- would otherwise manufacture
    a whole-directory scope declaration and forty coverage-gap findings out of
    nothing. Found by running this tool on its own build session.
    """
    stripped = text.strip()
    return any(stripped.startswith(prefix) for prefix in _SYNTHETIC_PREFIXES)


def _timestamp(row: Mapping[str, Any]) -> float | None:
    raw = row.get("timestamp")
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None
