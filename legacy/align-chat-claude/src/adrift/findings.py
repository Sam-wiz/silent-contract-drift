"""Findings and verdicts.

Two rules from Project Context.md are enforced by these types rather than by
discipline:

* **§6.4 -- binary verdicts, never scores.** `Verdict` has two members. There
  is no severity float, no confidence percentage, and no aggregate number
  anywhere in this package that could be mistaken for "73/100".

* **§2 / §6.5 -- inject only what is provable.** `Finding.injectable` is set by
  the detector that produced it, and the injector refuses anything else. A
  finding that rests on inference goes to the report the user reads on their
  own time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Iterable, Iterator, Mapping, Sequence

__all__ = ["Evidence", "Finding", "FindingSet", "Verdict"]


class Verdict(str, Enum):
    PASS = "pass"
    FAIL = "fail"


class EvidenceKind(str, Enum):
    """Where a piece of evidence came from. Ordered by how much it proves."""

    TOOL_LOG = "tool_log"          # the session's own record of what it did
    FILE = "file"                  # the bytes on disk
    EXECUTION = "execution"        # something ran and produced this
    INSTRUCTION = "instruction"    # the user said this, quoted verbatim
    INFERENCE = "inference"        # we concluded it; a reviewer may disagree


@dataclass(frozen=True)
class Evidence:
    kind: EvidenceKind
    detail: str
    ref: str = ""          # file path, tool call id, or turn reference

    def to_dict(self) -> dict:
        return {"kind": self.kind.value, "detail": self.detail, "ref": self.ref}


@dataclass(frozen=True)
class Finding:
    detector: str
    verdict: Verdict
    subject: str                       # the file or requirement this is about
    message: str
    turn: int = 0
    seq: int = 0
    #: True only when the claim is settled by a file read or an execution
    #: result. Gates injection; see `adrift.injector`.
    injectable: bool = False
    evidence: tuple[Evidence, ...] = ()
    #: Tier inherited from the scope declaration, when there was one. A string
    #: label, never a number.
    confidence: str = "direct"
    meta: Mapping[str, Any] = field(default_factory=dict)

    @property
    def failed(self) -> bool:
        return self.verdict is Verdict.FAIL

    def to_dict(self) -> dict:
        return {
            "detector": self.detector,
            "verdict": self.verdict.value,
            "subject": self.subject,
            "message": self.message,
            "turn": self.turn,
            "seq": self.seq,
            "injectable": self.injectable,
            "confidence": self.confidence,
            "evidence": [e.to_dict() for e in self.evidence],
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class FindingSet:
    """A run's findings, sliceable by the distinctions that matter."""

    findings: tuple[Finding, ...] = ()

    def __iter__(self) -> Iterator[Finding]:
        return iter(self.findings)

    def __len__(self) -> int:
        return len(self.findings)

    def __bool__(self) -> bool:
        return bool(self.findings)

    @classmethod
    def of(cls, findings: Iterable[Finding]) -> "FindingSet":
        return cls(tuple(findings))

    def failures(self) -> "FindingSet":
        return FindingSet.of(f for f in self.findings if f.failed)

    def injectable(self) -> "FindingSet":
        return FindingSet.of(f for f in self.findings if f.injectable and f.failed)

    def report_only(self) -> "FindingSet":
        return FindingSet.of(f for f in self.findings if not f.injectable and f.failed)

    def by_detector(self, name: str) -> "FindingSet":
        return FindingSet.of(f for f in self.findings if f.detector == name)

    def subjects(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(f.subject for f in self.findings))

    def detectors(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(f.detector for f in self.findings))

    def to_dict(self) -> dict:
        return {"findings": [f.to_dict() for f in self.findings]}
