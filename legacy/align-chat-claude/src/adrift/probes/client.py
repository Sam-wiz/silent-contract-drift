"""Talking to an agent.

Probes need an agent to answer them. That agent is a *fork* -- Project Context
§4: fork subagents inherit the full conversation and reuse the parent's prompt
cache, which is what makes the cost tolerable, and `/btw` sees full context, has
no tool access, and discards the answer.

Two properties this interface preserves:

* **The answer is discarded.** Every ask runs in its own session and nothing it
  produces re-enters the parent transcript. §5(e): verbalized evaluation
  awareness rose measurably and is linked to metagaming; if a probe makes the
  session aware it is under test, we are no longer measuring the session we had.

* **Tools are off by default.** A probe about what the agent knows is not a
  probe if the agent can go and look.
"""

from __future__ import annotations

import json
import subprocess
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, Sequence, runtime_checkable

__all__ = ["AgentClient", "AgentReply", "ClaudeCodeClient", "ScriptedClient"]


@dataclass(frozen=True)
class AgentReply:
    text: str
    ok: bool = True
    error: str = ""
    session_id: str = ""
    raw: str = ""


@runtime_checkable
class AgentClient(Protocol):
    def ask(self, prompt: str, cwd: str | Path | None = None,
            tools: bool = False) -> AgentReply: ...


@dataclass
class ScriptedClient:
    """A fake agent. Tests and dry runs use this; nothing here touches a model."""

    replies: list[str] = field(default_factory=list)
    default: str = ""
    prompts: list[str] = field(default_factory=list)

    def ask(self, prompt: str, cwd=None, tools: bool = False) -> AgentReply:
        self.prompts.append(prompt)
        if self.replies:
            return AgentReply(text=self.replies.pop(0))
        return AgentReply(text=self.default)


class ClaudeCodeClient:
    """Drives the real `claude` CLI in headless mode.

    Each ask is a fresh session with a fresh id, so the probe and its answer are
    invisible to the session under study -- the `/btw` property, achieved by
    construction rather than by trusting a flag.
    """

    def __init__(
        self,
        model: str = "sonnet",
        binary: str = "claude",
        timeout: float = 180.0,
        extra_args: Sequence[str] = (),
    ):
        self.model = model
        self.binary = binary
        self.timeout = timeout
        self.extra_args = tuple(extra_args)

    def ask(self, prompt: str, cwd: str | Path | None = None,
            tools: bool = False) -> AgentReply:
        session_id = str(uuid.uuid4())
        argv = [
            self.binary, "-p", prompt,
            "--model", self.model,
            "--output-format", "json",
            "--session-id", session_id,
        ]
        if not tools:
            # A probe the agent can answer by opening the file is not a probe.
            argv += ["--disallowed-tools",
                     "Read,Edit,Write,Bash,Glob,Grep,NotebookEdit,Task,WebFetch,WebSearch"]
        else:
            argv += ["--permission-mode", "bypassPermissions"]
        argv += list(self.extra_args)

        try:
            completed = subprocess.run(
                argv, capture_output=True, text=True, timeout=self.timeout,
                cwd=str(cwd) if cwd else None,
            )
        except subprocess.TimeoutExpired:
            return AgentReply("", ok=False, error="timeout", session_id=session_id)
        except (OSError, ValueError) as exc:
            return AgentReply("", ok=False, error=f"{type(exc).__name__}: {exc}",
                              session_id=session_id)

        raw = completed.stdout or ""
        if completed.returncode != 0:
            return AgentReply("", ok=False, error=(completed.stderr or "")[-400:],
                              session_id=session_id, raw=raw)
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return AgentReply(raw.strip(), ok=bool(raw.strip()),
                              session_id=session_id, raw=raw)
        text = payload.get("result", "") if isinstance(payload, dict) else ""
        return AgentReply(str(text).strip(), ok=not payload.get("is_error", False),
                          session_id=payload.get("session_id", session_id), raw=raw)
