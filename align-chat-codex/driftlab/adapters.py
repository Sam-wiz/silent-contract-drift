"""Offline transcript adapters. Unsupported operations remain visible as unknown."""

from __future__ import annotations

import json
import re
import shlex
from pathlib import PurePosixPath
from typing import Any

from .events import Event, relative_path


def shell_reads(command: str, output: str, success: bool | None, root: str, cwd: str) -> list[tuple[str, dict]]:
    """Recognize only simple literal read commands, never execute transcript code."""
    try:
        words = shlex.split(command.strip())
    except ValueError:
        words = []
    if not words:
        return [("unknown", {"reason": "empty or malformed command", "command": command})]
    if words[0] in {"ls", "pwd", "find_file"} and not re.search(r"[;&|<>`$\n]", command.strip()):
        return []
    if re.search(r"[;&|<>`$*?\n]", command.strip()):
        return [("unknown", {"reason": "compound/dynamic command", "command": command})]
    tool = words[0]
    paths = []
    extent = "unknown"
    if tool == "cat" and len(words) > 1:
        paths = words[1:]
        if paths[0] == "--":
            paths = paths[1:]
        if any(p.startswith("-") for p in paths):
            paths = []
        extent = "full"
    elif tool == "open" and len(words) in {2, 3}:
        # SWE-agent's editor is windowed; validate its actual output header.
        header = re.search(r"\[File: ([^\n]+?) \((\d+) lines total\)\]", output)
        if header:
            paths = [header[1]]
            line_numbers = {int(n) for n in re.findall(r"^(\d+):", output, re.MULTILINE)}
            extent = "full" if line_numbers == set(range(1, int(header[2]) + 1)) else "partial"
            if success is None:
                success = True
    elif tool in {"head", "tail"} and len(words) == 2 and not words[1].startswith("-"):
        paths, extent = [words[1]], "partial"
    if not paths:
        return [("unknown", {"reason": "unsupported command", "command": command})]
    if success is None:
        return [("unknown", {"reason": "missing execution status", "command": command})]
    results = []
    for path in paths:
        try:
            absolute = str(PurePosixPath(cwd) / path)
            normalized = relative_path(absolute, root)
        except ValueError:
            results.append(("unknown", {"reason": "read outside known root", "command": command}))
            continue
        results.append(("read", {"path": normalized, "success": success, "extent": extent, "command": command}))
    return results


def normalize_claude(rows: list[dict], session: str, root: str) -> list[Event]:
    events: list[Event] = []
    pending: dict[str, dict] = {}
    turn = 0

    def emit(kind: str, data: dict) -> None:
        events.append(Event(session, len(events), turn, kind, data, "claude"))

    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Claude rows must be objects")
        message = row.get("message", {})
        if not isinstance(message, dict):
            raise ValueError("Claude message must be an object")
        role = message.get("role", row.get("type"))
        content = message.get("content", [])
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        if not isinstance(content, list) or not all(isinstance(c, dict) for c in content):
            raise ValueError("Claude content must be text or a list of content blocks")
        if role == "user" and any(c.get("type") == "text" for c in content):
            turn += 1
            emit("instruction", {"text": "\n".join(c.get("text", "") for c in content if c.get("type") == "text")})
        for block in content:
            if block.get("type") == "tool_use":
                identifier = block["id"]
                if identifier in pending:
                    raise ValueError("Duplicate pending Claude tool ID")
                pending[identifier] = block
            elif block.get("type") == "tool_result":
                call = pending.pop(block.get("tool_use_id"), None)
                if call is None:
                    emit("unknown", {"reason": "orphan tool result"})
                    continue
                args, name = call.get("input", {}), call.get("name")
                success = not block.get("is_error", False)
                if name == "Read":
                    try:
                        path = relative_path(args.get("file_path", ""), root)
                    except ValueError:
                        emit("unknown", {"reason": "unresolved Read path"})
                        continue
                    # Native Read may truncate even without a supplied limit.
                    emit("read", {"path": path, "success": success, "extent": "partial", "tool_id": call["id"]})
                elif name == "Bash":
                    for kind, data in shell_reads(args.get("command", ""), str(block.get("content", "")), success, root, row.get("cwd", root)):
                        emit(kind, data)
                elif name not in {"Glob", "TodoWrite"}:
                    emit("unknown", {"reason": "unsupported tool", "tool": name})
        if role == "assistant" and message.get("stop_reason") == "end_turn":
            for identifier in pending:
                emit("unknown", {"reason": "tool call without result before answer", "tool_id": identifier})
            emit("answer", {"text": "\n".join(c.get("text", "") for c in content if c.get("type") == "text")})
        if row.get("type") == "result" and row.get("subtype") == "success":
            for identifier in pending:
                emit("unknown", {"reason": "tool call without result before answer", "tool_id": identifier})
            if not events or events[-1].kind != "answer":
                emit("answer", {"text": row.get("result", "")})
    for identifier in pending:
        emit("unknown", {"reason": "tool call without result", "tool_id": identifier})
    return events


def normalize_swe(document: dict, session: str, root: str, instruction: str | None = None) -> list[Event]:
    if not isinstance(document, dict):
        raise ValueError("SWE-agent document must be an object")
    events: list[Event] = []

    def emit(turn: int, kind: str, data: dict) -> None:
        events.append(Event(session, len(events), turn, kind, data, "swe-agent"))

    if instruction is None:
        # Only the initial user task, never assistant thoughts or tool output.
        instruction = next((m.get("content", "") for m in document.get("history", []) if m.get("role") == "user"), "")
    emit(0, "instruction", {"text": instruction})
    steps = document.get("trajectory")
    if not isinstance(steps, list):
        raise ValueError("SWE-agent trajectory must be a list")
    for turn, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            raise ValueError("SWE-agent steps must be objects")
        action, output = step.get("action", ""), step.get("observation", "")
        if not isinstance(action, str) or not isinstance(output, str):
            emit(turn, "unknown", {"reason": "unsupported SWE step shape"})
            continue
        if action.strip() == "submit":
            emit(turn, "answer", {"text": document.get("info", {}).get("submission", "")})
            continue
        state = step.get("state", {})
        if isinstance(state, str):
            try:
                state = json.loads(state)
            except ValueError:
                state = {}
        if not isinstance(state, dict):
            state = {}
        status = step.get("exit_code")
        for kind, data in shell_reads(action, output, status == 0 if type(status) is int else None, root, state.get("working_dir", root)):
            emit(turn, kind, data)
    return events


def normalize_codex(rows: list[dict], session: str, root: str, instruction: str) -> list[Event]:
    """codex exec --json events; final answer is the last message in a completed turn."""
    events = [Event(session, 0, 0, "instruction", {"text": instruction}, "codex")]
    last_message = None
    pending_items = set()
    turn = 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Codex rows must be objects")
        if row.get("type") == "item.started":
            pending_items.add(row.get("item", {}).get("id"))
        if row.get("type") == "item.completed":
            item = row.get("item", {})
            pending_items.discard(item.get("id"))
            if item.get("type") == "command_execution":
                status = item.get("exit_code")
                command = item.get("command", "")
                # CLI renders shell wrappers; unwrap only one literal -c argument.
                try:
                    words = shlex.split(command)
                    if len(words) == 3 and words[0] in {"/bin/zsh", "/bin/bash", "bash", "zsh", "sh"} and words[1] in {"-c", "-lc"}:
                        command = words[2]
                except ValueError:
                    pass
                for kind, data in shell_reads(command, item.get("aggregated_output", ""), status == 0 if type(status) is int else None, root, item.get("cwd", root)):
                    events.append(Event(session, len(events), turn, kind, data, "codex"))
            elif item.get("type") == "agent_message":
                last_message = item.get("text", "")
            elif item.get("type") != "reasoning":
                events.append(Event(session, len(events), turn, "unknown", {"reason": "unsupported Codex item", "type": item.get("type")}, "codex"))
        elif row.get("type") == "turn.completed":
            if pending_items:
                events.append(Event(session, len(events), turn, "unknown", {"reason": "incomplete tool items before answer"}, "codex"))
            if last_message is not None:
                events.append(Event(session, len(events), turn, "answer", {"text": last_message}, "codex"))
            last_message = None
            turn += 1
        elif row.get("type") in {"error", "turn.failed"}:
            events.append(Event(session, len(events), turn, "unknown", {"reason": "Codex execution failed"}, "codex"))
    return events


def normalize_nebius(document: dict, session: str, root: str) -> list[Event]:
    """Nebius SWE-agent release: ai actions alternate with user-role observations.

    After the initial user task, `user` means tool output in this dataset, NOT a
    new human instruction. Parse one code block only; never execute its contents.
    """
    messages = document["trajectory"]
    if isinstance(messages, str):
        messages = json.loads(messages)
    if not isinstance(messages, list) or not all(isinstance(m, dict) and isinstance(m.get("text", ""), (str, type(None))) for m in messages):
        raise ValueError("Nebius trajectory must contain message objects")
    initial = next((m["text"] for m in messages if m["role"] == "user"), "")
    steps = []
    cwd = root
    for index, message in enumerate(messages):
        if message["role"] != "ai":
            continue
        blocks = re.findall(r"```(?:bash|sh|python)?\s*\n(.*?)```", message.get("text", ""), re.DOTALL)
        following = messages[index + 1] if index + 1 < len(messages) else {}
        observation = following.get("text", "") if following.get("role") == "user" else ""
        action = blocks[0].strip() if len(blocks) == 1 else "__unparsed_action__"
        if not observation and not (action == "submit" and document.get("exit_status") in {"submitted", "submitted (exit_context)"}):
            action = "__missing_observation__"
        steps.append({"action": action, "observation": observation, "state": {"working_dir": cwd}})
        working = re.search(r"\(Current directory: ([^\n]+)\)", observation)
        if working:
            cwd = working[1]
    return normalize_swe({"history": [{"role": "user", "content": initial}], "trajectory": steps,
                          "info": {"submission": document.get("generated_patch", "")}}, session, root)
