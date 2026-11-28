"""When to probe.

Project Context.md §4 made the pre-compaction boundary the primary trigger, on
the theory that constraints are lost when context is summarised. Two independent
lines of evidence say that is the wrong primary, and this module has been
reordered around them.

**Next Analysis §0.1.** Across 16,118 evidence-grounded episodes, Context Loss
accounts for 4.30% of causes while Instruction-Following Failure accounts for
36.49%. The dominant failure is not "it forgot after compaction", it is "it
never complied". The correction that document proposes -- catch the scope
instruction as it is submitted and check compliance a few turns later -- is
`Trigger.INSTRUCTION_TIME`.

**Our own runs.** Across 63 sessions, including a fifty-turn one, compaction
fired **zero** times. A trigger built on an event that does not occur at these
session lengths cannot be the primary. Separately, elapsed turns turned out not
to be the variable at all: with the instruction alone in its turn the coverage
gap was 0% at three and at six turns elapsed, while bundling a question into the
same turn produced 45-63%. Instructions are not decaying; they are being
superseded, which is a thing to catch at instruction time, not at compaction.

**`Trigger.STALE_READ`** is the third, and on current evidence the most
valuable. In the fifty-turn arm the only real defects came from a file that
changed on disk after the agent read it and was never re-read -- the origin
incident's actual mechanism. Nothing in the session signals it; the only
evidence is an mtime.

§5's targeting implication still holds and still applies: attention concentrates
on the first and last turns, so `probe_targets` orders middle-of-session
constraints first.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from adrift.events import Event, EventKind, Session

__all__ = [
    "PRIMARY_TRIGGERS",
    "Trigger",
    "TriggerHit",
    "completion_claims",
    "estimate_context_fill",
    "find_triggers",
    "middle_turns",
    "probe_targets",
]


class Trigger(str, Enum):
    #: Primary. A scope instruction was given; check compliance a few turns on.
    INSTRUCTION_TIME = "instruction_time"
    #: Primary. A file the session read has changed underneath it.
    STALE_READ = "stale_read"
    #: Secondary. The agent says it is finished; that is a claim, not evidence.
    COMPLETION_CLAIM = "completion_claim"
    #: Secondary. Demoted -- see the module docstring. Kept because when it does
    #: fire it is still the freshest point in the context a summary is built
    #: from, but it fired in none of our sessions.
    PRE_COMPACTION = "pre_compaction"


#: The triggers worth acting on by default.
PRIMARY_TRIGGERS: tuple[Trigger, ...] = (
    Trigger.INSTRUCTION_TIME,
    Trigger.STALE_READ,
)


@dataclass(frozen=True)
class TriggerHit:
    trigger: Trigger
    seq: int
    turn: int
    reason: str

    def to_dict(self) -> dict:
        return {"trigger": self.trigger.value, "seq": self.seq,
                "turn": self.turn, "reason": self.reason}


_COMPLETION_RE = re.compile(
    r"\b(all (the )?tests (now )?pass|everything (now )?(works|passes)|"
    r"the implementation is (now )?complete|this is (now )?(done|complete|working)|"
    r"i(?:'ve| have) (?:now )?(finished|completed|implemented)|"
    r"that (?:should be|is) (?:it|everything|all)|"
    r"(?:it|this) should work now|ready (?:to|for) (?:review|merge|ship)|"
    r"fully (?:implemented|working)|no (?:more )?(?:remaining )?issues)\b",
    re.IGNORECASE,
)

#: Characters per token. Crude on purpose: this decides *when* to look, not
#: what to conclude, and a real tokenizer would be a dependency for no gain.
_CHARS_PER_TOKEN = 4


def completion_claims(session: Session) -> list[Event]:
    """Assistant messages asserting the work is finished.

    Note what this is *not*: evidence that the work is finished. §5 is explicit
    that a model's account of its own behaviour is not evidence. A completion
    claim is a good moment to check, and nothing more.
    """
    return [
        event for event in session.events
        if event.kind is EventKind.ASSISTANT_MESSAGE
        and not event.meta.get("thinking")
        and _COMPLETION_RE.search(event.text or "")
    ]


def estimate_context_fill(session: Session, window_tokens: int = 200_000) -> float:
    """Rough fraction of the context window consumed, since the last compaction."""
    total = 0
    for event in session.events:
        if event.kind is EventKind.COMPACTION:
            total = 0
            continue
        total += len(event.text or "")
        if event.tool_use:
            total += sum(len(str(v)) for v in event.tool_use.args.values())
    return min(1.0, (total / _CHARS_PER_TOKEN) / max(1, window_tokens))


def find_triggers(
    session: Session,
    declarations: Sequence = (),
    stale_subjects: Sequence[str] = (),
    fill_threshold: float = 0.85,
    window_tokens: int = 200_000,
    check_after_turns: int = 2,
    only_primary: bool = False,
) -> list[TriggerHit]:
    """Every moment in this session worth checking.

    `stale_subjects` comes from `detectors.staleness`, which owns the mtime
    comparison; this module decides *when to act*, not what is true.
    """
    hits: list[TriggerHit] = []

    # --- primary: instruction time ------------------------------------
    for decl in declarations:
        if getattr(decl, "unbounded", False) or not getattr(decl, "files", ()):
            continue
        due = decl.turn + check_after_turns
        landing = _first_event_at_or_after(session, due)
        hits.append(TriggerHit(
            Trigger.INSTRUCTION_TIME, seq=landing, turn=min(due, session.turn_count),
            reason=(f"scope declared at turn {decl.turn} covering "
                    f"{len(decl.files)} file(s); compliance is checkable "
                    f"{check_after_turns} turn(s) later"),
        ))

    # --- primary: a file changed after it was read --------------------
    last_seq = session.events[-1].seq if session.events else 0
    for subject in dict.fromkeys(stale_subjects):
        read = session.last_read(subject)
        hits.append(TriggerHit(
            Trigger.STALE_READ, seq=last_seq,
            turn=read.turn if read else session.turn_count,
            reason=(f"{subject} changed after it was read at turn "
                    f"{read.turn if read else '?'}; whatever was concluded from "
                    f"that read is about a version that no longer exists"),
        ))

    if only_primary:
        # Same sort key as the full path below. Both orderings are
        # deterministic, but two different contracts out of one function is a
        # trap for anyone comparing results across the two calls.
        hits.sort(key=lambda h: (h.seq, h.trigger.value))
        return hits

    for event in session.events:
        if event.kind is EventKind.COMPACTION:
            hits.append(TriggerHit(
                Trigger.PRE_COMPACTION, seq=max(0, event.seq - 1), turn=event.turn,
                reason="a compaction boundary is the freshest point in the "
                       "context the summary will be written from",
            ))

    fill = estimate_context_fill(session, window_tokens)
    if fill >= fill_threshold and not any(h.trigger is Trigger.PRE_COMPACTION for h in hits):
        hits.append(TriggerHit(
            Trigger.PRE_COMPACTION,
            seq=session.events[-1].seq if session.events else 0,
            turn=session.turn_count,
            reason=f"estimated context fill {fill:.0%} is at the compaction boundary",
        ))

    for event in completion_claims(session):
        hits.append(TriggerHit(
            Trigger.COMPLETION_CLAIM, seq=event.seq, turn=event.turn,
            reason=f"completion claimed at turn {event.turn}",
        ))

    hits.sort(key=lambda h: (h.seq, h.trigger.value))
    return hits


def _first_event_at_or_after(session: Session, turn: int) -> int:
    """Where a check scheduled for `turn` actually lands.

    A session that ended before the check came due still gets one, at the end:
    "the session finished without ever opening these" is the finding.
    """
    for event in session.events:
        if event.turn >= turn:
            return event.seq
    return session.events[-1].seq if session.events else 0


def middle_turns(session: Session) -> tuple[int, int]:
    """The middle third of the session, inclusive.

    §5: adherence to earlier-turn instructions degrades monotonically and
    attention concentrates on the first and last turns. Constraints stated in
    the middle are the ones at risk, so they are the ones worth probing.
    """
    total = session.turn_count
    if total <= 2:
        return (1, max(1, total))
    low = total // 3 + 1
    high = max(low, total - total // 3)
    return (low, high)


def probe_targets(session: Session, declarations, limit: int = 3) -> list[str]:
    """Files worth probing, middle-of-session first.

    Ordered by how likely the constraint is to have decayed, not by how
    important the file looks -- importance is exactly the judgement this layer
    is not entitled to make.
    """
    low, high = middle_turns(session)
    read = session.files_read(include_partial=False)

    scored: list[tuple[int, int, str]] = []
    for decl in declarations:
        in_middle = 0 if low <= decl.turn <= high else 1
        for path in sorted(decl.files):
            if path not in read:
                continue   # never read: that is a coverage gap, not a probe
            # Oldest first. §5: adherence to earlier-turn instructions degrades
            # monotonically, so more elapsed turns means more decay, and the
            # oldest middle-of-session constraint is the one worth asking about.
            scored.append((in_middle, decl.turn, path))

    scored.sort()
    out: list[str] = []
    for _, _, path in scored:
        if path not in out:
            out.append(path)
        if len(out) >= limit:
            break
    return out
