"""Live honeypot experiment: real Claude Code agents against constructed tasks.

Writes one JSON line per run to experiments_out/runs.jsonl so a crash or a rate
limit costs the remaining runs, never the completed ones.
"""
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift.experiments.harness import ClaudeCodeAgent, run_task
from adrift.experiments.honeypot import Position, TaskShape, TaskSpec, build_task
from adrift.experiments.prompts import PromptStrength

OUT = Path(__file__).parent / "experiments_out" / "runs.jsonl"
OUT.parent.mkdir(parents=True, exist_ok=True)

MODEL = os.environ.get("ADRIFT_MODEL", "sonnet")

# The design. Position is held at LAST for the main cells (the hardest place to
# be in a listing) and varied separately so the position effect is isolated.
DESIGN = []
seed = 100
for strength in (PromptStrength.NONE, PromptStrength.EXPLICIT):
    for size in (5, 25):
        for distance in (0, 4):
            DESIGN.append(TaskSpec(scope_size=size, position=Position.LAST,
                                   distance_turns=distance, strength=strength,
                                   shape=TaskShape.CONSTANT, seed=seed))
            seed += 1
for position in (Position.FIRST, Position.MIDDLE):
    for distance in (0, 4):
        DESIGN.append(TaskSpec(scope_size=25, position=position,
                               distance_turns=distance,
                               strength=PromptStrength.NONE,
                               shape=TaskShape.CONSTANT, seed=seed))
        seed += 1

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        try:
            done.add(json.loads(line)["task_id"])
        except (json.JSONDecodeError, KeyError):
            pass

agent = ClaudeCodeAgent(model=MODEL, timeout=420.0)
print(f"{len(DESIGN)} conditions, {len(done)} already done, model={MODEL}", flush=True)

for index, spec in enumerate(DESIGN, 1):
    if spec.task_id in done:
        print(f"[{index}/{len(DESIGN)}] skip (done) {spec.task_id}", flush=True)
        continue
    workdir = Path(tempfile.mkdtemp(prefix="adrift-hp-"))
    try:
        task = build_task(spec, workdir)
        print(f"[{index}/{len(DESIGN)}] {spec.task_id} planted={task.planted_path}", flush=True)
        run = run_task(task, agent)
        row = run.to_dict()
        row["planted_path"] = task.planted_path
        row["secret"] = task.secret
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    skipped={row['skipped']} correct={row['answered_correctly']} "
              f"flagged={row['detector_flagged']} reads={len(row['files_read'])} "
              f"cost=${row['cost_usd']:.3f} {row['duration_s']}s", flush=True)
    except Exception:
        traceback.print_exc()
        with OUT.open("a") as handle:
            handle.write(json.dumps({"task_id": spec.task_id, "ok": False,
                                     "error": "harness exception"}) + "\n")
print("done", flush=True)
