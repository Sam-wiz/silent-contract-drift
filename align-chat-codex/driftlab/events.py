"""Versioned, tool-independent evidence and append-only project history."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

KINDS = {"instruction", "read", "write", "test", "answer", "unknown", "boundary"}


def relative_path(value: str, root: str = ".") -> str:
    """Normalize lexical POSIX transcript paths; never touch the host filesystem."""
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("Path must be a nonempty string")
    path = PurePosixPath(value)
    if path.is_absolute():
        try:
            path = path.relative_to(PurePosixPath(root))
        except ValueError as exc:
            raise ValueError(f"Path outside repository: {value}") from exc
    parts: list[str] = []
    for part in path.parts:
        if part == "..":
            if not parts:
                raise ValueError(f"Path escapes repository: {value}")
            parts.pop()
        elif part != ".":
            parts.append(part)
    return "/".join(parts) or "."


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Event:
    session: str
    seq: int
    turn: int
    kind: str
    data: dict[str, Any] = field(default_factory=dict)
    source: str = "normalized"
    version: int = 1

    def __post_init__(self) -> None:
        if type(self.version) is not int or self.version != 1 or self.kind not in KINDS:
            raise ValueError("Unsupported event version or kind")
        if not isinstance(self.session, str) or not self.session or type(self.seq) is not int or type(self.turn) is not int:
            raise ValueError("Session and integer sequence/turn are required")
        if self.seq < 0 or self.turn < 0 or not isinstance(self.data, dict):
            raise ValueError("Invalid event sequence, turn, or data")
        if not isinstance(self.source, str) or not self.source:
            raise ValueError("Event source must be a nonempty string")
        if self.kind == "instruction" and not isinstance(self.data.get("text", ""), str):
            raise ValueError("Instruction text must be a string")
        if self.kind in {"read", "write"}:
            relative_path(self.data.get("path", ""))
        if self.kind == "read":
            if type(self.data.get("success")) is not bool:
                raise ValueError("Read evidence requires explicit success")
            if self.data.get("extent") not in {"full", "partial", "unknown"}:
                raise ValueError("Read evidence requires extent")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def validate_events(events: list[Event]) -> list[Event]:
    previous: dict[str, tuple[int, int]] = {}
    for event in events:
        seq, turn = previous.get(event.session, (-1, -1))
        if event.seq <= seq or event.turn < turn:
            raise ValueError("Events must have increasing sequence and nondecreasing turn")
        previous[event.session] = (event.seq, event.turn)
    return events


def read_events(path: Path) -> list[Event]:
    events = []
    for line_number, line in enumerate(path.read_text().splitlines(), 1):
        if line.strip():
            try:
                events.append(Event(**json.loads(line)))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
    return validate_events(events)


def write_events(path: Path, events: list[Event]) -> None:
    validate_events(events)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        for event in events:
            stream.write(json.dumps(event.to_dict(), sort_keys=True) + "\n")


def inventory(root: Path) -> dict[str, str]:
    """Snapshot regular files; omit VCS, generated state and all symlinks."""
    root = root.resolve(strict=True)
    result = {}
    excluded = {".git", ".venv", "node_modules", "__pycache__", ".driftlab"}
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in excluded and not (Path(directory) / d).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            if path.is_file() and not path.is_symlink():
                result[path.relative_to(root).as_posix()] = digest(path.read_bytes())
    return result


class Timeline:
    """SQLite transactions make concurrent imports atomic; conflicting IDs fail."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS events (session TEXT, seq INTEGER, payload TEXT, PRIMARY KEY(session, seq))")
            db.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, payload TEXT)")

    def append(self, events: list[Event]) -> int:
        validate_events(events)
        added = 0
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for event in events:
                payload = json.dumps(event.to_dict(), sort_keys=True)
                existing = db.execute("SELECT payload FROM events WHERE session=? AND seq=?", (event.session, event.seq)).fetchone()
                if existing:
                    if existing[0] != payload:
                        raise ValueError("Conflicting evidence for existing event ID")
                    continue
                last = db.execute("SELECT payload FROM events WHERE session=? ORDER BY seq DESC LIMIT 1", (event.session,)).fetchone()
                if last:
                    previous = Event(**json.loads(last[0]))
                    validate_events([previous, event])
                db.execute("INSERT INTO events VALUES (?, ?, ?)", (event.session, event.seq, payload))
                added += 1
        return added

    def snapshot(self, files: dict[str, str]) -> str:
        payload = json.dumps(files, sort_keys=True)
        identifier = digest(payload.encode())
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO snapshots VALUES (?, ?)", (identifier, payload))
        return identifier

    def events(self) -> list[Event]:
        with closing(sqlite3.connect(self.path)) as db:
            return [Event(**json.loads(row[0])) for row in db.execute("SELECT payload FROM events ORDER BY session, seq")]
