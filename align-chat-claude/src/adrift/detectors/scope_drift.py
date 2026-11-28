"""Scope drift -- files touched that no prompt ever mentioned.

Report-only, deliberately. Whether an unmentioned file *should* have been
touched is a question about intent, and §2 is explicit that only what a file
read or an execution result can settle gets injected. Creating a helper module
nobody asked for by name is usually fine; it is still worth a line in the
report, because the same signal covers the case where an agent starts editing a
neighbouring subsystem it was never pointed at.

The rule is conservative on purpose:

* a file inside a directory the user did name is not drift
* a file whose name appears anywhere in any user message is not drift
* a file the session itself created and then edited is reported once, as a
  creation, not as an edit to something pre-existing
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from adrift.detectors.base import DetectorContext
from adrift.events import EventKind, FileOp
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict

NAME = "scope_drift"


class ScopeDriftDetector:
    name = NAME

    def run(self, ctx: DetectorContext) -> list[Finding]:
        return run(ctx)


def run(ctx: DetectorContext) -> list[Finding]:
    session = ctx.session
    mentioned = _mentioned_paths(ctx)
    declared_dirs = {d.target for d in ctx.declarations if d.target and d.target != "."}
    declared_files = {f for d in ctx.declarations for f in (d.files | d.excused)}
    if any(d.target == "." and not d.unbounded for d in ctx.declarations):
        # "look at everything" declares the whole project; nothing is drift.
        return []

    findings: list[Finding] = []
    seen: set[str] = set()

    for event in session.events:
        if event.kind is not EventKind.TOOL_USE or not event.tool_use:
            continue
        if not event.tool_use.op.is_mutation:
            continue
        for path in event.paths:
            if not path or path in seen:
                continue
            if path in declared_files or _under_any(path, declared_dirs):
                continue
            if _is_mentioned(path, mentioned):
                continue
            if ctx.config.is_excluded(path):
                continue
            created = _created_by_session(ctx, path, event)
            if created and not declared_dirs and not declared_files:
                # A greenfield session -- "build me X", no files named -- has no
                # baseline to drift from, and every file it authors would be
                # reported. Authoring a file is not drifting into one. Editing
                # a file that already existed and was never mentioned still is.
                continue
            seen.add(path)
            verb = "created" if created else "modified"
            findings.append(Finding(
                detector=NAME,
                verdict=Verdict.FAIL,
                subject=path,
                message=(
                    f"{path} was {verb} at turn {event.turn} but no instruction "
                    f"in this session names it or the directory it sits in."
                ),
                turn=event.turn,
                seq=event.seq,
                injectable=False,   # a claim about intent, not about the tree
                confidence="inferred",
                evidence=(
                    Evidence(EvidenceKind.TOOL_LOG,
                             f"{event.tool_use.raw_name} wrote {path} at seq {event.seq}",
                             ref=path),
                    Evidence(EvidenceKind.INFERENCE,
                             "no user message mentions this path, its basename, "
                             "or a directory containing it",
                             ref=path),
                ),
                meta={"created": created, "op": event.tool_use.op.value},
            ))
    return findings


def _created_by_session(ctx: DetectorContext, path: str, event) -> bool:
    """Did this session author the file, or did it edit something already there?

    `path not in index` is the wrong test: the index is a snapshot of the tree
    *now*, in which everything the session created exists. The tool log knows
    the difference -- a whole-file write with no prior read is authorship, an
    edit is a modification of something that was already there.
    """
    for other in ctx.session.events:
        if other.seq > event.seq:
            break
        if other.tool_use is None or path not in other.paths:
            continue
        if other.tool_use.op.is_read:
            return False              # it was read first, so it pre-existed
        if other.tool_use.name == "edit":
            return False              # an edit needs something to edit
        if other.tool_use.op.is_mutation:
            return True   # a whole-file write with nothing read first
    return False


def _mentioned_paths(ctx: DetectorContext) -> set[str]:
    """Every path-ish token that appears in any user message."""
    out: set[str] = set()
    for event in ctx.session.events:
        if event.kind is not EventKind.USER_MESSAGE:
            continue
        for token in re.findall(r"[\w./@+-]+", event.text):
            out.add(token.strip(".,").lower())
    return out


def _is_mentioned(path: str, mentioned: set[str]) -> bool:
    name = PurePosixPath(path).name.lower()
    if path.lower() in mentioned or name in mentioned:
        return True
    stem = PurePosixPath(name).stem.lower()
    return bool(stem) and stem in mentioned


def _under_any(path: str, directories: set[str]) -> bool:
    return any(path == d or path.startswith(d.rstrip("/") + "/") for d in directories)
