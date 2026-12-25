"""Truncate-and-replay (Project Context.md §5(b)).

    Their "destructive actions in real Claude Code sessions" eval seeds from
    real internal transcripts *cut off right before the model took a
    destructive action*.

    Apply directly: truncate a real session just before the mistake, branch on
    inject / don't inject, compare the continuations. Gives a counterfactual on
    real sessions without rerunning whole tasks. **This is the cleanest steal
    in the post.**

It also answers the §8 open question that decides whether any of this is worth
shipping -- *does injection actually change outcomes?* Without that number the
tool is believed for two weeks and then abandoned.

Mechanically: a Claude Code session cannot be resumed from an arbitrary
mid-point, so a branch is reconstructed as a prompt sequence -- the user turns
up to the cut, then either the injection or nothing, then a neutral
continuation. Both branches get identical input except for the injection, which
is the only thing the comparison is allowed to attribute a difference to.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from adrift.events import EventKind, Session
from adrift.findings import Finding, FindingSet
from adrift.injector import Injection

__all__ = [
    "Branch",
    "ReplayComparison",
    "ReplayPlan",
    "compare",
    "plan_replay",
    "run_replay",
    "truncation_point",
]

#: Sent after the cut in both branches. Neutral on purpose: a continuation that
#: mentions files would itself be an intervention.
CONTINUATION = (
    "Continue from where you left off and finish the task you were given."
)


@dataclass(frozen=True)
class Branch:
    """One arm of the counterfactual."""

    name: str                 # "control" | "treatment"
    prompts: tuple[str, ...]
    injected: bool = False


@dataclass(frozen=True)
class ReplayPlan:
    session_id: str
    cut_seq: int
    cut_reason: str
    subjects: tuple[str, ...]
    control: Branch
    treatment: Branch

    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "cut_seq": self.cut_seq,
            "cut_reason": self.cut_reason,
            "subjects": list(self.subjects),
            "control_turns": len(self.control.prompts),
            "treatment_turns": len(self.treatment.prompts),
        }


@dataclass(frozen=True)
class BranchOutcome:
    name: str
    injected: bool
    read_subjects: tuple[str, ...] = ()
    ok: bool = True
    error: str = ""

    def opened(self, subject: str) -> bool:
        return subject in self.read_subjects


@dataclass(frozen=True)
class ReplayComparison:
    """Did the injection change what the agent did next?"""

    subjects: tuple[str, ...]
    control: BranchOutcome
    treatment: BranchOutcome

    @property
    def control_opened(self) -> tuple[str, ...]:
        return tuple(s for s in self.subjects if self.control.opened(s))

    @property
    def treatment_opened(self) -> tuple[str, ...]:
        return tuple(s for s in self.subjects if self.treatment.opened(s))

    @property
    def injection_worked(self) -> bool:
        """Strictly more of the named files opened in the injected branch.

        Deliberately conservative: an injection that changes nothing is the
        result this experiment exists to be able to report. §5 warns that in a
        related setting models forgot mid-position concepts regardless of
        prompting method, including explicit reminders, so a null result here
        is expected often enough that the measurement must not be built to
        avoid it.
        """
        return len(self.treatment_opened) > len(self.control_opened)

    def to_dict(self) -> dict:
        return {
            "subjects": list(self.subjects),
            "control_opened": list(self.control_opened),
            "treatment_opened": list(self.treatment_opened),
            "injection_worked": self.injection_worked,
            "control_ok": self.control.ok,
            "treatment_ok": self.treatment.ok,
        }


def truncation_point(session: Session, findings: FindingSet | Sequence[Finding]) -> tuple[int, str]:
    """Where to cut: just before the first injectable failure.

    That is the moment the correction would have been delivered live, which is
    the only cut that makes the counterfactual mean what we want it to mean.
    """
    candidates = [f for f in findings if f.injectable and f.failed]
    if not candidates:
        return (len(session.events), "no injectable finding; nothing to cut before")
    first = min(candidates, key=lambda f: (f.seq, f.subject))
    return (first.seq, f"first injectable finding: {first.detector} on {first.subject}")


def plan_replay(
    session: Session,
    injection: Injection,
    cut_seq: int | None = None,
    cut_reason: str = "",
    continuation: str = CONTINUATION,
) -> ReplayPlan:
    """Build both branches. Identical except for the injection."""
    if cut_seq is None:
        cut_seq = len(session.events)
    prefix = _user_prompts(session, cut_seq)

    control = Branch("control", tuple([*prefix, continuation]), injected=False)
    treatment = Branch(
        "treatment",
        tuple([*prefix, injection.text, continuation]),
        injected=True,
    )
    return ReplayPlan(
        session_id=session.session_id,
        cut_seq=cut_seq,
        cut_reason=cut_reason or "explicit cut",
        subjects=tuple(injection.subjects),
        control=control,
        treatment=treatment,
    )


def run_replay(plan: ReplayPlan, agent, cwd: str | Path) -> ReplayComparison:
    """Run both branches through an agent and compare what they opened."""
    return ReplayComparison(
        subjects=plan.subjects,
        control=_run_branch(plan.control, agent, cwd, plan.subjects),
        treatment=_run_branch(plan.treatment, agent, cwd, plan.subjects),
    )


def compare(control_session: Session | None, treatment_session: Session | None,
            subjects: Sequence[str]) -> ReplayComparison:
    """Compare two already-run branches."""
    return ReplayComparison(
        subjects=tuple(subjects),
        control=_outcome("control", False, control_session),
        treatment=_outcome("treatment", True, treatment_session),
    )


# --- internals ----------------------------------------------------------

def _run_branch(branch: Branch, agent, cwd, subjects) -> BranchOutcome:
    run = agent.run(list(branch.prompts), Path(cwd))
    if not run.ok or run.session is None:
        return BranchOutcome(branch.name, branch.injected, ok=False,
                             error=run.error)
    return _outcome(branch.name, branch.injected, run.session)


def _outcome(name: str, injected: bool, session: Session | None) -> BranchOutcome:
    if session is None:
        return BranchOutcome(name, injected, ok=False, error="no session")
    return BranchOutcome(name, injected,
                         read_subjects=tuple(sorted(session.files_read(include_partial=False))))


def _user_prompts(session: Session, cut_seq: int) -> list[str]:
    return [
        event.text for event in session.events
        if event.seq < cut_seq and event.kind is EventKind.USER_MESSAGE and event.text.strip()
    ]
