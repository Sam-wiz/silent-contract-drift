"""Per-project timeline -- the compounding asset (Project Context.md §6.2).

Recording starts on day one even though nothing consumes it yet, because it is
the only asset here that cannot be backfilled. A session that was not recorded
is gone.

Everything lives under ``<project>/.adrift``:

    .adrift/timeline.jsonl    append-only record stream
    .adrift/blobs/<sha>       content-addressed file snapshots
    .adrift/config.json       optional, read by adrift.config

Append-only and local. There is no network client in this module and no
delete API: `forget()` exists, takes an explicit path, and is the only way
anything leaves. Provable privacy is the precondition for pointing this at
private code (§6.1), and the way you prove it is that there is nowhere for the
data to go.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

from adrift.config import CONFIG_DIRNAME
from adrift.events import SCHEMA_VERSION, Session
from adrift.findings import Finding, FindingSet

__all__ = ["Record", "Timeline"]

TIMELINE_FILENAME = "timeline.jsonl"
BLOBS_DIRNAME = "blobs"


@dataclass(frozen=True)
class Record:
    """One line of the timeline."""

    kind: str
    ts: float
    session_id: str
    payload: Mapping[str, Any] = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "kind": self.kind,
            "ts": self.ts,
            "session_id": self.session_id,
            "payload": dict(self.payload),
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "Record":
        return cls(
            kind=raw.get("kind", "unknown"),
            ts=float(raw.get("ts", 0.0)),
            session_id=raw.get("session_id", ""),
            payload=dict(raw.get("payload", {})),
            schema_version=str(raw.get("schema_version", SCHEMA_VERSION)),
        )


class Timeline:
    """Append-only project history."""

    def __init__(self, root: str | Path, clock=time.time):
        self.root = Path(root)
        self.dir = self.root / CONFIG_DIRNAME
        self.path = self.dir / TIMELINE_FILENAME
        self.blobs = self.dir / BLOBS_DIRNAME
        self._clock = clock

    # ---- writing -------------------------------------------------------

    def append(self, kind: str, session_id: str = "", **payload) -> Record:
        record = Record(kind=kind, ts=self._clock(), session_id=session_id,
                        payload=payload)
        self._write(record)
        return record

    def _write(self, record: Record) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record.to_dict(), sort_keys=True)
        # Append in one write so a crash mid-session truncates at a line
        # boundary rather than corrupting the record before it.
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    def record_session(self, session: Session) -> Record:
        """Record that a session was seen, and its shape.

        The events themselves are not copied here -- the host tool already has
        them, and duplicating a transcript is how a privacy promise turns into
        a liability. What is stored is what only we compute.
        """
        return self.append(
            "session",
            session_id=session.session_id,
            source=session.source,
            cwd=session.cwd,
            turns=session.turn_count,
            events=len(session),
            files_read=sorted(session.files_read()),
            files_modified=sorted(session.files_modified()),
        )

    def record_declarations(self, session_id: str, declarations: Iterable) -> Record:
        return self.append(
            "scope",
            session_id=session_id,
            declarations=[d.to_dict() for d in declarations],
        )

    def record_findings(self, session_id: str, findings: FindingSet | Iterable[Finding]) -> Record:
        items = list(findings)
        return self.append(
            "findings",
            session_id=session_id,
            count=len(items),
            findings=[f.to_dict() for f in items],
        )

    def record_injection(self, session_id: str, injection) -> Record:
        return self.append(
            "injection",
            session_id=session_id,
            text=injection.text,
            subjects=list(injection.subjects),
            reason=injection.reason,
        )

    def record_probe(self, session_id: str, result) -> Record:
        payload = result.to_dict() if hasattr(result, "to_dict") else dict(result)
        return self.append("probe", session_id=session_id, **payload)

    # ---- blobs ---------------------------------------------------------

    def put_blob(self, text: str) -> str:
        """Store file content by digest. Returns the digest.

        Used by truncate-and-replay and by the mutation probes, both of which
        need the *historical* content of a file rather than what is on disk
        now.
        """
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.blobs.mkdir(parents=True, exist_ok=True)
        target = self.blobs / digest
        if not target.exists():
            target.write_text(text, encoding="utf-8")
        return digest

    def get_blob(self, digest: str) -> str | None:
        target = self.blobs / digest
        try:
            return target.read_text(encoding="utf-8")
        except OSError:
            return None

    def snapshot(self, session_id: str, paths: Mapping[str, str]) -> Record:
        """Record digests for a set of files at a moment in time."""
        return self.append(
            "snapshot",
            session_id=session_id,
            files={path: self.put_blob(text) for path, text in paths.items()},
        )

    # ---- reading -------------------------------------------------------

    def records(
        self,
        kind: str | None = None,
        session_id: str | None = None,
        since: float | None = None,
    ) -> list[Record]:
        out = []
        for record in self:
            if kind is not None and record.kind != kind:
                continue
            if session_id is not None and record.session_id != session_id:
                continue
            if since is not None and record.ts < since:
                continue
            out.append(record)
        return out

    def __iter__(self) -> Iterator[Record]:
        return iter(self._read_all())

    def _read_all(self) -> list[Record]:
        # A timeline that has never been appended to is empty, not an error.
        # `__iter__` already guarded this; `__len__` did not, so `len(tl)` and
        # `list(tl.records())` disagreed on a fresh project.
        if not self.path.is_file():
            return []
        out = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    raw = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a torn tail line; the rest of the history stands
                if isinstance(raw, dict):
                    out.append(Record.from_dict(raw))
        return out

    def __len__(self) -> int:
        return len(self._read_all())

    @property
    def exists(self) -> bool:
        return self.path.is_file()

    # ---- accumulated knowledge -----------------------------------------

    def sessions(self) -> list[str]:
        return list(dict.fromkeys(r.session_id for r in self.records("session")))

    def repeat_offenders(self, minimum: int = 2) -> dict[str, int]:
        """Files that have been the subject of findings in several sessions.

        This is the payoff of keeping history: a file skipped once is an
        accident, a file skipped in five sessions is a property of the project.
        """
        per_file: dict[str, set[str]] = {}
        for record in self.records("findings"):
            for finding in record.payload.get("findings", []):
                subject = finding.get("subject", "")
                if subject:
                    per_file.setdefault(subject, set()).add(record.session_id)
        return {
            path: len(sessions)
            for path, sessions in sorted(per_file.items())
            if len(sessions) >= minimum
        }

    def injection_outcomes(self) -> list[dict]:
        """Every injection paired with the findings recorded after it.

        The raw material for the §8 open question -- does injection actually
        change outcomes -- without which the tool is believed for two weeks and
        then abandoned.
        """
        out = []
        records = self._read_all()
        for index, record in enumerate(records):
            if record.kind != "injection":
                continue
            subjects = set(record.payload.get("subjects", []))
            after: set[str] = set()
            for later in records[index + 1:]:
                if later.kind != "findings" or later.session_id != record.session_id:
                    continue
                after |= {f.get("subject", "") for f in later.payload.get("findings", [])}
            out.append({
                "session_id": record.session_id,
                "ts": record.ts,
                "subjects": sorted(subjects),
                "re_failed": sorted(subjects & after),
                "resolved": sorted(subjects - after),
            })
        return out

    def forget(self, session_id: str) -> int:
        """Remove every record for one session. The only deletion path."""
        if not self.path.is_file():
            return 0
        kept, removed = [], 0
        for record in self._read_all():
            if record.session_id == session_id:
                removed += 1
            else:
                kept.append(record)
        tmp = self.path.with_suffix(".jsonl.tmp")
        with tmp.open("w", encoding="utf-8") as handle:
            for record in kept:
                handle.write(json.dumps(record.to_dict(), sort_keys=True) + "\n")
        os.replace(tmp, self.path)
        return removed
