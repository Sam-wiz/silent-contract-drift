"""Adapter registry.

`detect` sniffs a transcript and picks an adapter. Adding a host tool means
adding a module here and nothing else -- no detector, no experiment, and no CLI
command knows which agent produced the session it is looking at.
"""

from __future__ import annotations

from pathlib import Path

from adrift.adapters.antigravity import AntigravityAdapter
from adrift.adapters.base import Adapter, AdapterError
from adrift.adapters.claude_code import ClaudeCodeAdapter
from adrift.adapters.codex import CodexAdapter
from adrift.adapters.devin import DevinAdapter
from adrift.adapters.generic import GenericAdapter
from adrift.events import Session

__all__ = [
    "ADAPTERS",
    "Adapter",
    "AdapterError",
    "AntigravityAdapter",
    "ClaudeCodeAdapter",
    "CodexAdapter",
    "GenericAdapter",
    "detect",
    "load",
    "parse",
]

#: Order matters: the specific formats sniff before the permissive one.
ADAPTERS: tuple[Adapter, ...] = (ClaudeCodeAdapter(), CodexAdapter(), AntigravityAdapter(), DevinAdapter(), GenericAdapter())


def detect(text: str) -> Adapter:
    for adapter in ADAPTERS:
        if adapter.sniff(text):
            return adapter
    raise AdapterError("no adapter recognised this transcript")


def parse(text: str, source: str | None = None, session_id: str | None = None) -> Session:
    """Parse a transcript, auto-detecting the format unless `source` is given."""
    if source:
        for adapter in ADAPTERS:
            if adapter.name == source:
                return adapter.parse(text, session_id=session_id)
        raise AdapterError(f"unknown adapter {source!r}")
    return detect(text).parse(text, session_id=session_id)


def load(path: str | Path, source: str | None = None) -> Session:
    p = Path(path)
    return parse(p.read_text(encoding="utf-8", errors="replace"),
                 source=source, session_id=p.stem)
