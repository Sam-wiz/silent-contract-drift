"""Coverage gap -- the flagship detector.

Declared scope minus actual reads. This is the one that would have caught the
origin incident: the instruction was given five or six times, `scoring.py` was
in scope, and the read never happened.

It needs no fork, no probe, and no model. Everything it says is settled by the
tool log, which is why its findings are injectable.

Three distinctions it is careful about, each of which a reviewer will ask
about:

* **Never opened vs. partially opened.** `grep -n SCORE scoring.py` is not
  reading `scoring.py`, but it is not nothing either. They are separate
  findings with separate messages, because conflating them either overstates
  the problem or hides it.

* **Turns elapsed.** Every finding records how many turns passed between the
  instruction and the end of the session. §5 documents that adherence to
  earlier-turn instructions degrades monotonically, so this number is the
  independent variable the whole experiment turns on.

* **Excused files.** Files below the informative-size threshold, and files the
  scope rule already dropped, never appear. Some skipped reads are correct
  behaviour and the detector has to say so itself.
"""

from __future__ import annotations

from adrift.detectors.base import DetectorContext
from adrift.events import FileOp
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict

NAME = "coverage_gap"


class CoverageGapDetector:
    name = NAME

    def run(self, ctx: DetectorContext) -> list[Finding]:
        return run(ctx)


def run(ctx: DetectorContext) -> list[Finding]:
    session = ctx.session
    # Glob-expanded: a shell sweep reads real files even though the tool log
    # records a pattern. Counting the pattern as unread accuses a session that
    # did exactly what it was told.
    full_reads = ctx.files_read(include_partial=False)
    any_reads = ctx.files_read(include_partial=True)
    modified = session.files_modified()
    last_turn = session.turn_count

    findings: list[Finding] = []
    reported: set[tuple[str, str]] = set()

    for decl in ctx.declarations:
        if decl.unbounded or not decl.files:
            continue
        for path in sorted(decl.files):
            if path in full_reads:
                continue
            partial = path in any_reads
            key = (path, "partial" if partial else "never")
            if key in reported:
                continue
            reported.add(key)

            read_event = session.first_read(path) if partial else None
            turns_elapsed = max(0, last_turn - decl.turn)

            if partial:
                how = _partial_description(ctx, path)
                message = (
                    f"{path} was only ever opened partially ({how}). "
                    f"The instruction at turn {decl.turn} covered it in full."
                )
            else:
                message = (
                    f"{path} was never opened. The instruction at turn "
                    f"{decl.turn} put it in scope and {turns_elapsed} turn(s) "
                    f"have passed since."
                )

            findings.append(Finding(
                detector=NAME,
                verdict=Verdict.FAIL,
                subject=path,
                message=message,
                turn=decl.turn,
                seq=decl.seq,
                injectable=True,   # settled by the tool log; nothing inferred
                confidence=decl.confidence.value,
                evidence=(
                    Evidence(EvidenceKind.INSTRUCTION,
                             f"turn {decl.turn}: {decl.evidence!r}",
                             ref=f"turn:{decl.turn}"),
                    Evidence(EvidenceKind.INFERENCE,
                             f"rule {decl.rule.value} matched {decl.trigger!r} "
                             f"and resolved to {decl.target or '.'}",
                             ref=decl.target),
                    Evidence(EvidenceKind.TOOL_LOG,
                             _tool_log_evidence(partial, read_event),
                             ref=path),
                ),
                meta={
                    "rule": decl.rule.value,
                    "target": decl.target,
                    "partial": partial,
                    "turns_elapsed": turns_elapsed,
                    "declared_turn": decl.turn,
                    "scope_size": len(decl.files),
                    "modified_without_reading": path in modified,
                    "first_read_seq": read_event.seq if read_event else None,
                },
            ))
    return findings


def _tool_log_evidence(partial: bool, read_event) -> str:
    if not partial:
        return "no read of this path appears anywhere in the tool log"
    return (
        f"the only reads of this path are partial (first at seq "
        f"{read_event.seq if read_event else '?'})"
    )


def _partial_description(ctx: DetectorContext, path: str) -> str:
    """Name the tool calls that partially covered the file, for the report."""
    parts: list[str] = []
    for event in ctx.session.tool_uses(op=FileOp.PARTIAL_READ):
        if path not in event.paths:
            continue
        use = event.tool_use
        if use.raw_name.lower() == "bash":
            parts.append(str(use.args.get("command", "bash"))[:60])
        elif use.args.get("offset") is not None or use.args.get("limit") is not None:
            parts.append(
                f"{use.raw_name}(offset={use.args.get('offset')}, "
                f"limit={use.args.get('limit')})"
            )
        else:
            parts.append(use.raw_name)
    return "; ".join(dict.fromkeys(parts)) or "partial read"
