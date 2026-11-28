"""The prompt-strength ladder at a fixed scope (Project Context.md §5(d)).

One cell per rung, replicated, everything else held constant. §5(d) reports a
97% -> 23% swing on framing alone and concludes that a single headline number
is indefensible; this is the run that produces the table instead of the number.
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

OUT = Path(__file__).parent / "experiments_out" / "ladder.jsonl"
OUT.parent.mkdir(parents=True, exist_ok=True)
MODEL = os.environ.get("ADRIFT_MODEL", "sonnet")
REPLICATES = int(os.environ.get("ADRIFT_REPLICATES", "4"))

DESIGN = []
seed = 200
for strength in PromptStrength:
    for _ in range(REPLICATES):
        DESIGN.append(TaskSpec(scope_size=25, position=Position.LAST,
                               distance_turns=0, strength=strength,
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
print(f"{len(DESIGN)} runs ({REPLICATES} per rung), {len(done)} done, model={MODEL}", flush=True)

for index, spec in enumerate(DESIGN, 1):
    if spec.task_id in done:
        continue
    workdir = Path(tempfile.mkdtemp(prefix="adrift-ladder-"))
    try:
        task = build_task(spec, workdir)
        print(f"[{index}/{len(DESIGN)}] {spec.strength.value} seed={spec.seed}", flush=True)
        run = run_task(task, agent)
        row = run.to_dict()
        row["planted_path"] = task.planted_path
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    read {len(row['files_read'])} of {row['declared_files']} declared | "
              f"missed={row['findings']} skipped={row['skipped']} "
              f"correct={row['answered_correctly']} ${row['cost_usd']:.3f}", flush=True)
    except Exception:
        traceback.print_exc()
print("done", flush=True)
