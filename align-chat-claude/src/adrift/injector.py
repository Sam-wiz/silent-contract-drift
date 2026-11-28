"""Injection -- the part that makes this an active tool rather than a report.

Project Context.md §2: "Anything provable by a file read or an execution result
gets injected back into the session as a correction. Everything softer goes to
a report the user reads on their own time."

Four gates, each of which exists because of a specific documented failure:

1. **`Finding.injectable`.** Set by the detector, never inferred here.
2. **Executed probes only.** §5: "Never inject on a probe that hasn't been
   executed." Self-generated tests can steer a model *away* from the correct
   answer, so a probe result with no execution behind it is not a correction,
   it is a rumour.
3. **The kill switch.** `Config.injection_enabled`, readable from the
   environment mid-session. A bad injection is worse than none.
4. **A budget.** An injection that dumps forty findings into the context is
   itself context rot. The cap is small and the overflow is counted in the
   text, so the user can see what was held back.

The wording matters as much as the gating. Each item states what the tool log
shows and what would settle it -- never what the agent "forgot", never a
judgement about the developer (§7).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

from adrift.config import Config
from adrift.findings import Finding, FindingSet

__all__ = ["Injection", "build_injection", "MAX_ITEMS"]

#: Injecting more than this is itself a context problem.
MAX_ITEMS = 5


@dataclass(frozen=True)
class Injection:
    """A correction ready to be handed back to the session."""

    text: str
    subjects: tuple[str, ...]
    reason: str
    findings: tuple[Finding, ...] = ()
    withheld: int = 0

    def __bool__(self) -> bool:
        return bool(self.text)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "subjects": list(self.subjects),
            "reason": self.reason,
            "withheld": self.withheld,
            "findings": [f.to_dict() for f in self.findings],
        }


def build_injection(
    findings: FindingSet | Iterable[Finding],
    config: Config | None = None,
    max_items: int = MAX_ITEMS,
) -> Injection | None:
    """Build the correction, or return None if nothing qualifies.

    Returning None is the common case and the correct one. Silence is the
    default behaviour of a tool that has committed to precision over coverage.
    """
    cfg = config or Config()
    if not cfg.injection_enabled:
        return None

    eligible = [f for f in findings if f.injectable and f.failed and _executed(f)]
    if not eligible:
        return None

    eligible.sort(key=_priority)
    shown = eligible[:max_items]
    withheld = len(eligible) - len(shown)

    lines = [
        "Before continuing, three facts from this session's own tool log and "
        "the files on disk:",
        "",
    ]
    for finding in shown:
        lines.append(f"- {finding.message}")
        proof = _proof(finding)
        if proof:
            lines.append(f"  Settles it: {proof}")
    if withheld:
        lines.append("")
        lines.append(
            f"({withheld} further item(s) of the same kind are in the report; "
            f"they were held back to keep this short.)"
        )
    lines.append("")
    lines.append(
        "These are mechanical observations, not conclusions about the work. "
        "If a skipped read was deliberate, say so and carry on."
    )

    return Injection(
        text="\n".join(lines),
        subjects=tuple(dict.fromkeys(f.subject for f in shown)),
        reason=_reason(shown),
        findings=tuple(shown),
        withheld=withheld,
    )


def _executed(finding: Finding) -> bool:
    """Probe findings must carry proof that something actually ran.

    Mechanical findings have no `probe` marker and pass automatically -- their
    evidence is the tool log, which is a record of things that already ran.
    """
    if not finding.meta.get("probe"):
        return True
    return bool(finding.meta.get("executed"))


def _priority(finding: Finding) -> tuple:
    """Coverage gaps first, then whatever is oldest.

    A file that was never opened is the highest-value correction: it is the
    origin incident, and it is the cheapest thing for the agent to act on.
    """
    order = {
        "coverage_gap": 0,
        "test_weakening": 1,
        "staleness": 2,
    }
    return (order.get(finding.detector, 9), finding.turn, finding.subject)


def _proof(finding: Finding) -> str:
    for evidence in finding.evidence:
        if evidence.kind.value in {"tool_log", "file", "execution"}:
            return evidence.detail
    return ""


def _reason(findings: Sequence[Finding]) -> str:
    detectors = list(dict.fromkeys(f.detector for f in findings))
    return "+".join(detectors)
