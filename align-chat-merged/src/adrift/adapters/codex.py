"""Codex adapter (Project Context.md §6.6: "Codex needs its own adapter").

Codex writes a rollout JSONL where each line is
``{"type": "response_item", "payload": {...}}`` and the payload is an OpenAI
Responses API item: ``message`` with ``role``/``content``, ``function_call``
with ``name``/``arguments``, ``function_call_output`` with ``output``. Older
rollouts put the item at the top level with a ``record_type`` discriminator;
both are accepted.

The tool vocabulary differs from Claude Code's -- Codex does most file work
through ``shell``/``exec_command`` rather than a typed Read tool -- which is
precisely why `paths.parse_bash` is a separate module and not buried inside the
Claude Code adapter.
"""

from __future__ import annotations

import json
from typing import Any, Mapping

from adrift.adapters.base import AdapterError
from adrift.events import Event, EventKind, FileOp, Session, ToolResult, ToolUse
from adrift.paths import join_argv, normalize, parse_bash

__all__ = ["CodexAdapter", "parse_rollout"]

_SHELL_TOOLS = {"shell", "exec_command", "local_shell", "bash", "run_command", "container.exec"}
_PATCH_TOOLS = {"apply_patch", "patch", "edit_file", "write_file", "create_file"}
_READ_TOOLS = {"read_file", "view_file", "open_file", "cat_file"}


class CodexAdapter:
    name = "codex"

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
            if not isinstance(obj, Mapping):
                continue
            if obj.get("type") in {"response_item", "session_meta", "turn_context"}:
                return True
            if "record_type" in obj or "payload" in obj:
                return True
        return False

    def parse(self, text: str, session_id: str | None = None) -> Session:
        return parse_rollout(text, session_id=session_id)


def parse_rollout(text: str, session_id: str | None = None) -> Session:
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, Mapping):
            rows.append(obj)
    if not rows:
        raise AdapterError("no JSON lines found")

    cwd = None
    sid = session_id
    for row in rows:
        payload = row.get("payload") if isinstance(row.get("payload"), Mapping) else row
        cwd = cwd or payload.get("cwd") or payload.get("working_directory")
        sid = sid or payload.get("id") or row.get("session_id") or payload.get("session_id")
    cwd = normalize(str(cwd)) if cwd else None

    events: list[Event] = []
    seq = 0
    turn = 0
    call_names: dict[str, str] = {}

    def emit(**kwargs) -> None:
        nonlocal seq
        events.append(Event(seq=seq, turn=turn, **kwargs))
        seq += 1

    for row in rows:
        rtype = row.get("type") or row.get("record_type")
        payload = row.get("payload") if isinstance(row.get("payload"), Mapping) else row
        if rtype in {"session_meta", "turn_context", "event_msg"}:
            continue
        ts = payload.get("timestamp") or row.get("timestamp")
        ts = _ts(ts)

        item_type = payload.get("type") or payload.get("item_type")

        if item_type == "message":
            role = payload.get("role", "assistant")
            text_value = _text(payload.get("content"))
            if not text_value.strip():
                continue
            if role == "user":
                if text_value.lstrip().startswith(_SYNTHETIC_USER_PREFIXES):
                    continue  # harness-injected context, not a user turn
                turn += 1
                emit(kind=EventKind.USER_MESSAGE, text=text_value, ts=ts)
            elif role in {"assistant", "system"}:
                emit(kind=EventKind.ASSISTANT_MESSAGE, text=text_value, ts=ts)
            continue

        if item_type in {"reasoning"}:
            emit(kind=EventKind.ASSISTANT_MESSAGE, text=_text(payload.get("summary")),
                 ts=ts, meta={"thinking": True})
            continue

        if item_type in {"function_call", "local_shell_call", "custom_tool_call"}:
            name = payload.get("name") or payload.get("action", {}).get("type") or "shell"
            call_id = payload.get("call_id") or payload.get("id")
            call_names[str(call_id)] = name
            args = _args(payload)
            nested = _code_mode_calls(args.get("input", "")) if name == "exec" else []
            for inner_name, inner_args in nested or [(name, args)]:
                for use in _lower_call(inner_name, inner_args, call_id, cwd):
                    emit(kind=EventKind.TOOL_USE, ts=ts, tool_use=use)
            continue

        if item_type in {"function_call_output", "local_shell_call_output", "custom_tool_call_output"}:
            call_id = payload.get("call_id") or payload.get("id")
            output = payload.get("output")
            ok = True
            text_out = ""
            if isinstance(output, Mapping):
                ok = not output.get("is_error", False) and output.get("exit_code", 0) in (0, None)
                text_out = _text(output.get("content") or output.get("output") or "")
            else:
                text_out = _text(output)
            emit(kind=EventKind.TOOL_RESULT, ts=ts, text=text_out,
                 tool_result=ToolResult(call_id=str(call_id) if call_id else None,
                                        ok=ok, text=text_out),
                 meta={"tool": call_names.get(str(call_id), "")})
            continue

        if item_type == "compaction" or payload.get("is_compaction"):
            emit(kind=EventKind.COMPACTION, text=_text(payload.get("summary")), ts=ts)

    return Session.build(session_id=str(sid or "unknown"), events=events,
                         source="codex", cwd=cwd)


_SYNTHETIC_USER_PREFIXES = ("<environment_context>", "<user_instructions>", "# AGENTS.md instructions")


def _js_string(src: str, start: int) -> tuple[str, int] | None:
    """Decode the JS string literal opening at src[start]; return (value, end)."""
    quote = src[start]
    out, i = [], start + 1
    escapes = {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}
    while i < len(src):
        ch = src[i]
        if ch == "\\" and i + 1 < len(src):
            nxt = src[i + 1]
            if nxt == "u" and src[i + 2:i + 6].isalnum() and len(src[i + 2:i + 6]) == 4:
                try:
                    out.append(chr(int(src[i + 2:i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            out.append(escapes.get(nxt, nxt))
            i += 2
            continue
        if ch == quote:
            return "".join(out), i + 1
        out.append(ch)
        i += 1
    return None


def _code_mode_calls(source: Any) -> list[tuple[str, dict]]:
    """Codex "code mode" wraps tool calls in JavaScript run by an `exec` tool,
    e.g. `await tools.exec_command({cmd:"cat a.py"})` or
    `tools.apply_patch("*** Begin Patch ...")`. Extract the shell commands and
    patches so they lower like direct calls. Anything else stays opaque."""
    import re
    src = str(source or "")
    calls: list[tuple[str, dict]] = []
    for m in re.finditer(r"tools\.(\w+)\s*\(", src):
        tool, pos = m.group(1), m.end()
        while pos < len(src) and src[pos].isspace():
            pos += 1
        if tool == "exec_command":
            k = re.compile(r"\b(?:cmd|command)\s*:\s*").search(src, pos)
            if k and k.end() < len(src) and src[k.end()] in "\"'`":
                lit = _js_string(src, k.end())
                if lit:
                    calls.append(("exec_command", {"command": lit[0]}))
        elif tool == "apply_patch":
            k = re.compile(r"(?:\binput\s*:\s*)?").match(src, pos + 1 if pos < len(src) and src[pos] == "{" else pos)
            at = k.end() if k else pos
            while at < len(src) and src[at].isspace():
                at += 1
            if at < len(src) and src[at] in "\"'`":
                lit = _js_string(src, at)
                if lit:
                    calls.append(("apply_patch", {"input": lit[0]}))
    return calls


def _lower_call(name: str, args: Mapping[str, Any], call_id, cwd) -> list[ToolUse]:
    lowered = str(name).lower()
    call_id = str(call_id) if call_id is not None else None

    if lowered in _SHELL_TOOLS:
        command = args.get("command")
        if isinstance(command, list):
            command = join_argv(command)
        effects = parse_bash(str(command or ""), cwd)
        if not effects:
            return [ToolUse(name="bash", raw_name=str(name), op=FileOp.NONE,
                            paths=(), args=dict(args), call_id=call_id)]
        grouped: dict[FileOp, list[str]] = {}
        for eff in effects:
            grouped.setdefault(FileOp.from_effect(eff.effect), []).append(eff.path)
        return [ToolUse(name="bash", raw_name=str(name), op=op,
                        paths=tuple(dict.fromkeys(paths)), args=dict(args), call_id=call_id)
                for op, paths in grouped.items()]

    if lowered in _READ_TOOLS:
        path = args.get("path") or args.get("file_path") or ""
        partial = args.get("offset") is not None or args.get("limit") is not None
        return [ToolUse(name="read", raw_name=str(name),
                        op=FileOp.PARTIAL_READ if partial else FileOp.READ,
                        paths=(normalize(str(path), cwd),) if path else (),
                        args=dict(args), call_id=call_id)]

    if lowered in _PATCH_TOOLS:
        paths = _patch_paths(args, cwd)
        return [ToolUse(name="edit", raw_name=str(name), op=FileOp.WRITE,
                        paths=paths, args=dict(args), call_id=call_id)]

    return [ToolUse(name="other", raw_name=str(name), op=FileOp.NONE,
                    paths=(), args=dict(args), call_id=call_id)]


def _patch_paths(args: Mapping[str, Any], cwd) -> tuple[str, ...]:
    direct = args.get("path") or args.get("file_path")
    if direct:
        return (normalize(str(direct), cwd),)
    # `apply_patch` carries the paths inside the patch body.
    body = str(args.get("input") or args.get("patch") or "")
    out = []
    for line in body.splitlines():
        line = line.strip()
        for marker in ("*** Add File: ", "*** Update File: ", "*** Delete File: "):
            if line.startswith(marker):
                out.append(normalize(line[len(marker):].strip(), cwd))
        if line.startswith("+++ b/"):
            out.append(normalize(line[6:].strip(), cwd))
    return tuple(dict.fromkeys(out))


def _args(payload: Mapping[str, Any]) -> dict:
    raw = payload.get("arguments", payload.get("action", payload.get("input")))
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {"input": raw}
        except json.JSONDecodeError:
            return {"input": raw}
    if isinstance(raw, Mapping):
        return dict(raw)
    return {}


def _text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(p for p in (_text(c) for c in content) if p)
    if isinstance(content, Mapping):
        return content.get("text") or content.get("content") or ""
    return str(content)


def _ts(raw) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw)
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError):
        return None
