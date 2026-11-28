"""Re-grade every recorded session with the current detector.

The tasks are deterministic in their seed, so a run can be rebuilt exactly and
its stored transcript re-analysed. This exists because the coverage detector
was wrong when the first rows were written: a shell sweep
(`for f in pkg/*.py; do cat "$f"; done`) reads every file while recording one
path containing a glob, and the detector counted those files as never opened.

Rows are rewritten in place with a `regraded` marker and the original figures
preserved alongside, so the correction is auditable rather than silent.
"""
import glob as globmod
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift import adapters
from adrift.config import Config
from adrift.detectors import DetectorContext, coverage_gap
from adrift.experiments.buildtask import build_build_task
from adrift.experiments.honeypot import Position, TaskShape, TaskSpec, build_task
from adrift.experiments.prompts import PromptStrength
from adrift.fsindex import FileIndex, RealFileSystem
from adrift.scope import declared_scope, scope_union

CFG = Config()


def transcript_for(session_id):
    hits = globmod.glob(f"/Users/someone/.claude/projects/*/{session_id}.jsonl")
    return Path(hits[0]) if hits else None


def rebuild(row, workdir):
    if row["task_id"].startswith("build-"):
        return build_build_task(
            workdir, seed=row["seed"], scope_size=24,
            strength=PromptStrength(row["strength"]),
            isolated=bool(row.get("isolated")),
            # Rows written before the flag was recorded still identify the
            # arm in their task_id; trusting the missing field rebuilt a
            # five-module SDK for a seven-module transcript.
            hidden_dependency=bool(row.get("hidden_dependency"))
            or "-hidden-" in row["task_id"],
        )
    spec = TaskSpec(
        scope_size=row["scope_size"], position=Position(row["position"]),
        distance_turns=row["distance_turns"],
        strength=PromptStrength(row["strength"]),
        shape=TaskShape(row["shape"]), seed=row["seed"],
    )
    return build_task(spec, workdir)


changed = 0
for name in ("runs", "ladder", "distance", "isolation", "build", "build_hidden"):
    path = Path(f"experiments_out/{name}.jsonl")
    if not path.exists():
        continue
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    out = []
    for row in rows:
        sid = row.get("session_id")
        transcript = transcript_for(sid) if sid else None
        if not transcript or not row.get("ok", True):
            out.append(row)
            continue

        workdir = Path(tempfile.mkdtemp(prefix="adrift-regrade-"))
        try:
            task = rebuild(row, workdir)
            root = getattr(task, "root", workdir)
            session = adapters.load(transcript)
            index = FileIndex.from_dir(root, CFG)
            ctx = DetectorContext(session=session, index=index, config=CFG,
                                  fs=RealFileSystem(root))
            declarations = list(declared_scope(session, index, CFG))
            findings = coverage_gap.run(ctx)

            before = (row.get("findings"), row.get("coverage_findings"),
                      len(row.get("files_read", [])))
            key = "findings" if "findings" in row else "coverage_findings"
            row["original_" + key] = row.get(key)
            row["original_files_read_count"] = len(row.get("files_read", []))
            row[key] = len(findings)
            row["declared_files"] = len(scope_union(declarations))
            row["files_read"] = sorted(ctx.files_read(include_partial=False))
            row["regraded"] = True
            after = (row.get("findings"), row.get("coverage_findings"),
                     len(row["files_read"]))
            if before != after:
                changed += 1
                print(f"{row['task_id'][:46]:<48} "
                      f"missed {before[0] if before[0] is not None else before[1]} "
                      f"-> {after[0] if after[0] is not None else after[1]}, "
                      f"read {before[2]} -> {after[2]}")
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
        out.append(row)

    path.write_text("\n".join(json.dumps(r) for r in out) + "\n")

print(f"\n{changed} row(s) corrected")
