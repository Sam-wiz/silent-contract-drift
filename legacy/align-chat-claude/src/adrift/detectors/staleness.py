"""Staleness -- the agent's picture of a file is older than the file.

Two independent ways this happens, and both are provable:

* **Self-inflicted.** The session wrote the file after it last read it, and
  never re-read it. The agent is now reasoning about content it composed rather
  than content it verified. Provable from the tool log alone.

* **External.** The file's mtime is newer than the moment the agent read it --
  a rebase, a formatter, a teammate, another agent. Provable from the
  filesystem.

Both are injectable: the correction is "re-read this file", and whether it is
warranted is settled by a stat call.
"""

from __future__ import annotations

from adrift.detectors.base import DetectorContext
from adrift.events import FileOp
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict

NAME = "staleness"


class StalenessDetector:
    name = NAME

    def run(self, ctx: DetectorContext) -> list[Finding]:
        return run(ctx)


def run(ctx: DetectorContext) -> list[Finding]:
    session = ctx.session
    findings: list[Finding] = []

    read_paths = sorted(session.files_read(include_partial=True))
    for path in read_paths:
        last_read = session.last_read(path)
        if last_read is None:
            continue

        # --- self-inflicted: written after the last read -------------------
        last_write = session.last_op(path, FileOp.WRITE)
        if last_write is not None and last_write.seq > last_read.seq:
            findings.append(Finding(
                detector=NAME,
                verdict=Verdict.FAIL,
                subject=path,
                message=(
                    f"{path} was modified at turn {last_write.turn} after it was "
                    f"last read at turn {last_read.turn}, and never re-read. "
                    f"The agent is working from the pre-edit version."
                ),
                turn=last_write.turn,
                seq=last_write.seq,
                injectable=True,
                evidence=(
                    Evidence(EvidenceKind.TOOL_LOG,
                             f"last read at seq {last_read.seq}, "
                             f"last write at seq {last_write.seq}, no read after",
                             ref=path),
                ),
                meta={"kind": "self_write", "last_read_seq": last_read.seq,
                      "last_write_seq": last_write.seq},
            ))
            continue

        # --- external: mtime moved past the read ---------------------------
        mtime = _mtime(ctx, path)
        if mtime is None or last_read.ts is None:
            continue
        if mtime > last_read.ts:
            findings.append(Finding(
                detector=NAME,
                verdict=Verdict.FAIL,
                subject=path,
                message=(
                    f"{path} changed on disk after the agent read it at turn "
                    f"{last_read.turn}. Whatever it concluded from that read is "
                    f"about a version that no longer exists."
                ),
                turn=last_read.turn,
                seq=last_read.seq,
                injectable=True,
                evidence=(
                    Evidence(EvidenceKind.TOOL_LOG,
                             f"read at ts {last_read.ts:.0f}", ref=path),
                    Evidence(EvidenceKind.FILE,
                             f"mtime {mtime:.0f} is {mtime - last_read.ts:.0f}s newer",
                             ref=path),
                ),
                meta={"kind": "external_change", "read_ts": last_read.ts, "mtime": mtime},
            ))

    return findings


def _mtime(ctx: DetectorContext, path: str) -> float | None:
    if ctx.fs is not None:
        stat = ctx.fs.stat(path)
        if stat is not None:
            return stat.mtime
    stat = ctx.index.stats.get(path)
    return stat.mtime if stat and stat.mtime else None
