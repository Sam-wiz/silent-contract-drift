"""The tool-agnostic event schema (Project Context.md §6.6).

Every adapter -- Claude Code today, Codex tomorrow -- lowers its own transcript
format into these types, and every detector reads only these types. That
boundary is the whole point: a detector that knows what a Claude Code JSONL
line looks like is a detector that has to be rewritten for Codex.

`SCHEMA_VERSION` is stamped into everything the timeline persists, because the
timeline is the compounding asset (§6.2) and it has to stay readable across
versions of this package.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Iterable, Iterator, Mapping, Sequence

from adrift.paths import Effect, normalize

SCHEMA_VERSION = "1"

__all__ = [
    "SCHEMA_VERSION",
    "Event",
    "EventKind",
    "FileOp",
    "Session",
    "ToolResult",
    "ToolUse",
]


class EventKind(str, Enum):
    SESSION_START = "session_start"
    USER_MESSAGE = "user_message"
    ASSISTANT_MESSAGE = "assistant_message"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    COMPACTION = "compaction"
    #: Injected by us, recorded in the transcript so a later pass can tell the
    #: difference between what the agent knew and what we told it.
    INJECTION = "injection"


class FileOp(str, Enum):
    """Canonical file operation, independent of which tool performed it."""

    READ = "read"
    PARTIAL_READ = "partial_read"
    WRITE = "write"
    DELETE = "delete"
    EXECUTE = "execute"
    SEARCH = "search"
    NONE = "none"

    @classmethod
    def from_effect(cls, effect: Effect) -> "FileOp":
        return cls(effect.value)

    @property
    def is_read(self) -> bool:
        return self in (FileOp.READ, FileOp.PARTIAL_READ)

    @property
    def is_mutation(self) -> bool:
        return self in (FileOp.WRITE, FileOp.DELETE)


@dataclass(frozen=True)
class ToolUse:
    """A single tool invocation, normalised.

    `paths` holds every file the call touched with `op`. A call that touches
    files with *different* effects (`cat a.py > b.py`) is represented by the
    adapter as several `ToolUse` events sharing one `call_id`.
    """

    name: str                       # canonical: read | edit | write | bash | search | other
    raw_name: str                   # what the host tool actually called it
    op: FileOp = FileOp.NONE
    paths: tuple[str, ...] = ()
    args: Mapping[str, Any] = field(default_factory=dict)
    call_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "raw_name": self.raw_name,
            "op": self.op.value,
            "paths": list(self.paths),
            "args": dict(self.args),
            "call_id": self.call_id,
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "ToolUse":
        return cls(
            name=raw.get("name", "other"),
            raw_name=raw.get("raw_name", raw.get("name", "other")),
            op=FileOp(raw.get("op", "none")),
            paths=tuple(raw.get("paths", ())),
            args=dict(raw.get("args", {})),
            call_id=raw.get("call_id"),
        )


@dataclass(frozen=True)
class ToolResult:
    """The outcome of a tool call, as far as we can tell from the transcript."""

    call_id: str | None = None
    ok: bool = True
    text: str = ""

    def to_dict(self) -> dict:
        return {"call_id": self.call_id, "ok": self.ok, "text": self.text}

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "ToolResult":
        return cls(
            call_id=raw.get("call_id"),
            ok=bool(raw.get("ok", True)),
            text=raw.get("text", ""),
        )


@dataclass(frozen=True)
class Event:
    """One thing that happened, at a known position in the session.

    `seq` is the global ordering. `turn` counts user messages: turn 1 is the
    first user message and everything the agent did in response to it. That
    definition is load-bearing -- "turns elapsed between instruction and need"
    (§5(a)) is measured in exactly these units.
    """

    seq: int
    turn: int
    kind: EventKind
    text: str = ""
    tool_use: ToolUse | None = None
    tool_result: ToolResult | None = None
    ts: float | None = None
    meta: Mapping[str, Any] = field(default_factory=dict)

    @property
    def paths(self) -> tuple[str, ...]:
        return self.tool_use.paths if self.tool_use else ()

    @property
    def op(self) -> FileOp:
        return self.tool_use.op if self.tool_use else FileOp.NONE

    def to_dict(self) -> dict:
        return {
            "seq": self.seq,
            "turn": self.turn,
            "kind": self.kind.value,
            "text": self.text,
            "tool_use": self.tool_use.to_dict() if self.tool_use else None,
            "tool_result": self.tool_result.to_dict() if self.tool_result else None,
            "ts": self.ts,
            "meta": dict(self.meta),
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "Event":
        return cls(
            seq=int(raw["seq"]),
            turn=int(raw.get("turn", 0)),
            kind=EventKind(raw["kind"]),
            text=raw.get("text", ""),
            tool_use=ToolUse.from_dict(raw["tool_use"]) if raw.get("tool_use") else None,
            tool_result=ToolResult.from_dict(raw["tool_result"]) if raw.get("tool_result") else None,
            ts=raw.get("ts"),
            meta=dict(raw.get("meta", {})),
        )


@dataclass
class Session:
    """An ordered event log plus the context needed to interpret its paths."""

    session_id: str
    source: str = "unknown"
    cwd: str | None = None
    events: tuple[Event, ...] = ()
    meta: Mapping[str, Any] = field(default_factory=dict)

    # ---- construction -------------------------------------------------

    @classmethod
    def build(
        cls,
        session_id: str,
        events: Iterable[Event],
        source: str = "unknown",
        cwd: str | None = None,
        meta: Mapping[str, Any] | None = None,
    ) -> "Session":
        ordered = tuple(sorted(events, key=lambda e: e.seq))
        return cls(session_id=session_id, source=source, cwd=cwd,
                   events=ordered, meta=dict(meta or {}))

    def __iter__(self) -> Iterator[Event]:
        return iter(self.events)

    def __len__(self) -> int:
        return len(self.events)

    # ---- slicing ------------------------------------------------------

    @property
    def turn_count(self) -> int:
        return max((e.turn for e in self.events), default=0)

    def user_messages(self) -> list[Event]:
        return [e for e in self.events if e.kind is EventKind.USER_MESSAGE]

    def assistant_messages(self) -> list[Event]:
        return [e for e in self.events if e.kind is EventKind.ASSISTANT_MESSAGE]

    def tool_uses(self, op: FileOp | None = None, name: str | None = None) -> list[Event]:
        out = [e for e in self.events if e.kind is EventKind.TOOL_USE and e.tool_use]
        if op is not None:
            out = [e for e in out if e.tool_use.op is op]
        if name is not None:
            out = [e for e in out if e.tool_use.name == name]
        return out

    def events_in_turn(self, turn: int) -> list[Event]:
        return [e for e in self.events if e.turn == turn]

    def truncated(self, at_seq: int) -> "Session":
        """A copy containing only events with `seq < at_seq`.

        The primitive behind truncate-and-replay (§5(b)).
        """
        return Session(
            session_id=self.session_id,
            source=self.source,
            cwd=self.cwd,
            events=tuple(e for e in self.events if e.seq < at_seq),
            meta=dict(self.meta),
        )

    # ---- file views ---------------------------------------------------

    def file_ops(self) -> list[tuple[str, FileOp, Event]]:
        out = []
        for event in self.events:
            if event.kind is not EventKind.TOOL_USE or not event.tool_use:
                continue
            for path in event.tool_use.paths:
                out.append((path, event.tool_use.op, event))
        return out

    def files_read(self, include_partial: bool = True) -> set[str]:
        """Every file the agent actually opened.

        `include_partial=False` is the strict reading: a grep hit does not mean
        the agent understands the file. Both readings are reported; see
        `detectors.coverage_gap`.
        """
        ops = {FileOp.READ} if not include_partial else {FileOp.READ, FileOp.PARTIAL_READ}
        return {p for p, op, _ in self.file_ops() if op in ops}

    def files_modified(self) -> set[str]:
        return {p for p, op, _ in self.file_ops() if op.is_mutation}

    def files_touched(self) -> set[str]:
        return {p for p, op, _ in self.file_ops() if op is not FileOp.SEARCH}

    def first_read(self, path: str, include_partial: bool = True) -> Event | None:
        ops = {FileOp.READ} if not include_partial else {FileOp.READ, FileOp.PARTIAL_READ}
        for p, op, event in self.file_ops():
            if p == path and op in ops:
                return event
        return None

    def last_read(self, path: str, include_partial: bool = True) -> Event | None:
        ops = {FileOp.READ} if not include_partial else {FileOp.READ, FileOp.PARTIAL_READ}
        found = None
        for p, op, event in self.file_ops():
            if p == path and op in ops:
                found = event
        return found

    def last_op(self, path: str, op: FileOp) -> Event | None:
        found = None
        for p, o, event in self.file_ops():
            if p == path and o is op:
                found = event
        return found

    # ---- serialisation -------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "schema_version": SCHEMA_VERSION,
            "session_id": self.session_id,
            "source": self.source,
            "cwd": self.cwd,
            "meta": dict(self.meta),
            "events": [e.to_dict() for e in self.events],
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "Session":
        version = raw.get("schema_version", SCHEMA_VERSION)
        if str(version) != SCHEMA_VERSION:
            raise ValueError(
                f"session schema version {version!r} is not readable by "
                f"adrift schema {SCHEMA_VERSION!r}"
            )
        return cls(
            session_id=raw["session_id"],
            source=raw.get("source", "unknown"),
            cwd=raw.get("cwd"),
            events=tuple(Event.from_dict(e) for e in raw.get("events", ())),
            meta=dict(raw.get("meta", {})),
        )

    def to_json(self, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "Session":
        return cls.from_dict(json.loads(text))


def build_events(
    raw_events: Sequence[Mapping[str, Any]],
    cwd: str | None = None,
) -> tuple[Event, ...]:
    """Helper for adapters: assign `seq`/`turn` and normalise paths.

    Adapters emit dicts with `kind`, optional `text`, `tool_use`, `tool_result`
    and `ts`; the counters are this function's job so every adapter agrees on
    what a turn is.
    """
    out: list[Event] = []
    turn = 0
    for seq, raw in enumerate(raw_events):
        kind = EventKind(raw["kind"])
        if kind is EventKind.USER_MESSAGE:
            turn += 1
        tool_use = raw.get("tool_use")
        if isinstance(tool_use, ToolUse):
            tool_use = ToolUse(
                name=tool_use.name,
                raw_name=tool_use.raw_name,
                op=tool_use.op,
                paths=tuple(normalize(p, cwd) for p in tool_use.paths),
                args=tool_use.args,
                call_id=tool_use.call_id,
            )
        elif isinstance(tool_use, Mapping):
            tool_use = ToolUse.from_dict(tool_use)
            tool_use = ToolUse(
                name=tool_use.name,
                raw_name=tool_use.raw_name,
                op=tool_use.op,
                paths=tuple(normalize(p, cwd) for p in tool_use.paths),
                args=tool_use.args,
                call_id=tool_use.call_id,
            )
        result = raw.get("tool_result")
        if isinstance(result, Mapping):
            result = ToolResult.from_dict(result)
        out.append(Event(
            seq=seq,
            turn=turn,
            kind=kind,
            text=raw.get("text", ""),
            tool_use=tool_use,
            tool_result=result,
            ts=raw.get("ts"),
            meta=dict(raw.get("meta", {})),
        ))
    return tuple(out)
