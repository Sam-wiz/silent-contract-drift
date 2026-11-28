"""Devin CLI adapter: ATIF session exports (``devin --export``).

ATIF carries ``steps`` with ``source`` (system/user/agent). Agent steps hold
``tool_calls`` ({tool_call_id, function_name, arguments}) paired with an
``observation.results`` list ({source_call_id, content}) on the same or a
following step. Tool names are Devin's own (``read``, ``exec``, ``edit``...).

Two decisions mirror the Claude adapter:
* ``read`` with ``offset``/``limit`` is a PARTIAL_READ.
* ``run_subagent`` is not merged into the parent session -- the child has its
  own trajectory.
"""
from __future__ import annotations

import json
import re
from typing import Any, Mapping

from adrift.adapters.base import AdapterError
from adrift.events import Event, EventKind, FileOp, Session, ToolResult, ToolUse
from adrift.paths import normalize, parse_bash

__all__ = ["DevinAdapter"]

_CWD_RE = re.compile(r"(/[^\s]+)\s*\(cwd\)")
# Only match explicit compaction notices; incidental mentions of the word in
# prompts or skills blobs must not produce phantom COMPACTION events.
_COMPACT_RE = re.compile(
    r"compaction (?:summary|complete|occurred)|context (?:was |has been )?compact"
    r"|conversation (?:was |has been )?(?:summarized|compact)", re.I)


class DevinAdapter:
    name = "devin"

    def sniff(self, text: str) -> bool:
        head = text[:2000]
        return '"schema_version"' in head and '"ATIF' in head and '"steps"' in head

    def parse(self, text: str, session_id: str | None = None) -> Session:
        try:
            doc = json.loads(text)
        except json.JSONDecodeError as exc:
            raise AdapterError(f"ATIF export is not JSON: {exc}") from exc
        steps = doc.get("steps")
        if not isinstance(steps, list):
            raise AdapterError("ATIF export has no steps")

        events: list[Event] = []
        seq = 0
        turn = 0
        pending_names: dict[str, str] = {}
        cwd = None

        def emit(**kw):
            nonlocal seq
            events.append(Event(seq=seq, turn=turn, **kw))
            seq += 1

        for step in steps:
            source = step.get("source")
            ts = step.get("timestamp")
            if source == "system":
                m = _CWD_RE.search(step.get("message") or "")
                if m:
                    cwd = cwd or normalize(m.group(1))
                msg = step.get("message") or ""
                # A compaction notice is a short mid-session system step; the
                # (huge) opening system prompt mentions the word but is one.
                if turn > 0 and len(msg) < 8000 and _COMPACT_RE.search(msg):
                    emit(kind=EventKind.COMPACTION, text=msg[:500], ts=ts)
                continue
            if source == "user":
                text_ = step.get("message") or ""
                if text_.strip():
                    turn += 1
                    emit(kind=EventKind.USER_MESSAGE, text=text_, ts=ts)
                continue
            if source != "agent":
                continue
            if step.get("reasoning_content"):
                emit(kind=EventKind.ASSISTANT_MESSAGE, text=step["reasoning_content"],
                     ts=ts, meta={"thinking": True})
            if step.get("message"):
                emit(kind=EventKind.ASSISTANT_MESSAGE, text=step["message"], ts=ts)
            for call in step.get("tool_calls") or []:
                call_id = call.get("tool_call_id")
                raw = call.get("function_name", "")
                pending_names[call_id or ""] = raw
                for use in _lower_tool(raw, call.get("arguments") or {}, call_id, cwd):
                    emit(kind=EventKind.TOOL_USE, ts=ts, tool_use=use)
            obs = step.get("observation") or {}
            for item in obs.get("results") or []:
                cid = item.get("source_call_id")
                content = item.get("content", "")
                emit(kind=EventKind.TOOL_RESULT, ts=ts, text=str(content),
                     tool_result=ToolResult(call_id=cid, ok=True, text=str(content)),
                     meta={"tool": pending_names.get(cid or "", "")})
        if not events:
            raise AdapterError("ATIF export contained no usable steps")
        return Session.build(
            session_id=session_id or doc.get("session_id") or "unknown",
            events=events, source="devin", cwd=cwd,
            meta={"model": (doc.get("agent") or {}).get("model_name"),
                  "metrics": doc.get("final_metrics")},
        )


def _lower_tool(raw: str, args: Mapping[str, Any], call_id, cwd) -> list[ToolUse]:
    name = (raw or "").lower()
    if name in {"read", "notebook_read"}:
        path = args.get("file_path") or ""
        partial = args.get("offset") is not None or args.get("limit") is not None
        return [ToolUse(name="read", raw_name=raw,
                        op=FileOp.PARTIAL_READ if partial else FileOp.READ,
                        paths=(normalize(str(path), cwd),) if path else (),
                        args=dict(args), call_id=call_id)]
    if name in {"write", "edit", "notebook_edit"}:
        path = args.get("file_path") or args.get("notebook_path") or ""
        return [ToolUse(name="edit" if name != "write" else "write", raw_name=raw,
                        op=FileOp.WRITE,
                        paths=(normalize(str(path), cwd),) if path else (),
                        args=dict(args), call_id=call_id)]
    if name == "apply_patch":
        patch = str(args.get("patch") or args.get("command") or "")
        paths = re.findall(r"^\*\*\* (?:Update File|Add File|Delete File|Move to): (.+)$", patch, re.M)
        return [ToolUse(name="edit", raw_name=raw, op=FileOp.WRITE,
                        paths=tuple(normalize(p, cwd) for p in paths),
                        args=dict(args), call_id=call_id)]
    if name == "exec":
        command = str(args.get("command", ""))
        effects = parse_bash(command, cwd)
        if not effects:
            return [ToolUse(name="bash", raw_name=raw, op=FileOp.NONE,
                            paths=(), args=dict(args), call_id=call_id)]
        grouped: dict[FileOp, list[str]] = {}
        for eff in effects:
            grouped.setdefault(FileOp.from_effect(eff.effect), []).append(eff.path)
        return [ToolUse(name="bash", raw_name=raw, op=op, paths=tuple(paths),
                        args=dict(args), call_id=call_id)
                for op, paths in grouped.items()]
    if name in {"grep", "glob", "find_file_by_name"}:
        path = str(args.get("path") or args.get("pattern") or "")
        looks_file = name == "grep" and "." in path.rsplit("/", 1)[-1]
        return [ToolUse(name="search", raw_name=raw,
                        op=FileOp.PARTIAL_READ if looks_file else FileOp.SEARCH,
                        paths=(normalize(path, cwd),) if path else (),
                        args=dict(args), call_id=call_id)]
    return [ToolUse(name="other", raw_name=raw, op=FileOp.NONE, paths=(),
                    args=dict(args), call_id=call_id)]
