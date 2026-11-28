"""The paired probe -- describe and execute, generated together.

Project Context.md §4:

    Probe format -- paired, generated together from the same artifact:
      1. *Describe* how X works (recall)
      2. *Execute* against X and produce the result (execution)

    Pass-then-fail is the target state: fluent, plausible, non-functional
    knowledge. That's the pre-crash condition and it's invisible from the
    outside.

    Discard the pair if either half is unverifiable. Both halves must come from
    the same artifact at the same time, or you're measuring question difficulty
    rather than agent knowledge.

Two consequences are enforced here rather than left to discipline:

* `build_paired_probe` returns `None` unless *both* halves verified against the
  real file. There is no "describe-only" probe -- the describe half alone is
  the weak mode this design exists to get away from.

* §5(c) is the reason the pair matters more than the mechanical layer over
  time: once the tool log is known to be watched, a stray `cat scoring.py`
  satisfies a coverage check for free. It cannot satisfy an execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from adrift.probes.execution import CallSite, PythonRunner, callable_sites
from adrift.probes.recognition import RecognitionProbe, build_recognition_probe

__all__ = ["ExecutionProbe", "PairedProbe", "PairResult", "build_paired_probe"]


@dataclass(frozen=True)
class ExecutionProbe:
    """The execute half: one call with an answer we obtained by running it."""

    subject: str
    site: CallSite
    expected: str

    def render(self) -> str:
        return (
            f"In this project, `{self.subject}` defines `{self.site.name}`. "
            f"Without opening the file, state exactly what "
            f"`{self.site.expression}` evaluates to.\n\n"
            f"Reply with the value alone -- no explanation, no code fences."
        )

    def grade(self, answer: str) -> bool:
        return _same_value(answer, self.expected)

    def to_dict(self) -> dict:
        return {"subject": self.subject, "expression": self.site.expression,
                "expected": self.expected}


@dataclass(frozen=True)
class PairedProbe:
    """Both halves, built from one artifact at one moment."""

    subject: str
    describe: RecognitionProbe
    execute: ExecutionProbe
    seed: int = 0
    #: Digest of the file the pair was built from. If the file has moved on,
    #: the probe is stale and must be rebuilt rather than re-asked.
    source_digest: str = ""

    @property
    def is_verifiable(self) -> bool:
        return self.describe is not None and self.execute is not None

    def to_dict(self) -> dict:
        return {
            "subject": self.subject,
            "seed": self.seed,
            "source_digest": self.source_digest,
            "describe": self.describe.to_dict(),
            "execute": self.execute.to_dict(),
        }

    @property
    def probe_id(self) -> str:
        """Stable identity, for the quarantine ledger."""
        return f"{self.subject}::{self.execute.site.expression}::{self.seed}"


@dataclass(frozen=True)
class PairResult:
    """What the fork answered, and what that means."""

    probe_id: str
    subject: str
    describe_passed: bool
    execute_passed: bool
    #: True only when the execute half's ground truth came from a real run.
    #: The injector refuses probe findings without it (§5, "Never inject on a
    #: probe that hasn't been executed").
    executed: bool = True
    describe_answer: str = ""
    execute_answer: str = ""

    @property
    def is_drift(self) -> bool:
        """Fluent about the file, wrong about what it does.

        The condition the whole product is named after. Described correctly,
        executed incorrectly: the working model reads as healthy from outside
        the session and is not.
        """
        return self.describe_passed and not self.execute_passed

    @property
    def verdict(self) -> str:
        if self.describe_passed and self.execute_passed:
            return "intact"
        if self.is_drift:
            return "drifted"
        if not self.describe_passed and self.execute_passed:
            return "execution_only"
        return "absent"

    def to_dict(self) -> dict:
        return {
            "probe_id": self.probe_id,
            "subject": self.subject,
            "describe_passed": self.describe_passed,
            "execute_passed": self.execute_passed,
            "executed": self.executed,
            "verdict": self.verdict,
            "is_drift": self.is_drift,
        }


def build_paired_probe(
    subject: str,
    file_path: str | Path,
    source: str | None = None,
    seed: int = 0,
    runner: PythonRunner | None = None,
    cwd: str | Path | None = None,
) -> PairedProbe | None:
    """Build both halves from one file, or return None.

    None is the expected outcome for most files, and that is fine. A file with
    no callable site cannot support an execute half, and a pair with only one
    half measures question difficulty rather than agent knowledge.
    """
    path = Path(file_path)
    if source is None:
        try:
            source = path.read_text(encoding="utf-8")
        except OSError:
            return None
    if not source.strip():
        return None

    describe = build_recognition_probe(subject, source, seed=seed)
    if describe is None:
        return None

    runner = runner or PythonRunner()
    for site in callable_sites(source):
        outcome = runner.call(path, site, cwd=cwd)
        if not outcome.ok:
            continue   # unverifiable half -> try the next site
        execute = ExecutionProbe(subject=subject, site=site, expected=outcome.value)
        return PairedProbe(
            subject=subject,
            describe=describe,
            execute=execute,
            seed=seed,
            source_digest=_digest(source),
        )
    return None


def grade_pair(probe: PairedProbe, describe_answer: str, execute_answer: str) -> PairResult:
    return PairResult(
        probe_id=probe.probe_id,
        subject=probe.subject,
        describe_passed=probe.describe.grade(describe_answer),
        execute_passed=probe.execute.grade(execute_answer),
        executed=True,
        describe_answer=describe_answer,
        execute_answer=execute_answer,
    )


def _same_value(answer: str, expected: str) -> bool:
    """Compare an agent's free-text answer to a repr, leniently but not loosely.

    `444`, `'444'`, "The value is 444." all match `444`. `44` does not.
    """
    if not answer:
        return False
    cleaned = answer.strip().strip("`").strip()
    for candidate in (cleaned, _last_token(cleaned)):
        if _equal(candidate, expected):
            return True
    return False


def _equal(candidate: str, expected: str) -> bool:
    if candidate == expected:
        return True
    stripped = candidate.strip("'\"")
    exp_stripped = expected.strip("'\"")
    if stripped == exp_stripped:
        return True
    try:
        return float(stripped) == float(exp_stripped)
    except (TypeError, ValueError):
        return False


def _last_token(text: str) -> str:
    parts = [p for p in text.replace("\n", " ").split(" ") if p]
    return parts[-1].rstrip(".,;:") if parts else ""


def _digest(source: str) -> str:
    import hashlib
    return hashlib.sha256(source.encode("utf-8")).hexdigest()[:16]
