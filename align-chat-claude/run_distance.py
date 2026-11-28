"""Turns between instruction and need (Project Context.md §5(a)).

The variable that maps directly onto the instruction-forgetting literature:
o1-preview's adherence fell 88% -> 71% between turn 1 and turn 3, and attention
concentrates on the first and last turns while neglecting the middle. Filler
turns here are general-knowledge questions that cannot be answered from the
package, so distance measures elapsed turns and nothing else.
"""
import json, os, sys, tempfile, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift.experiments.harness import ClaudeCodeAgent, run_task
from adrift.experiments.honeypot import Position, TaskShape, TaskSpec, build_task
from adrift.experiments.prompts import PromptStrength

OUT = Path(__file__).parent / "experiments_out" / "distance.jsonl"
OUT.parent.mkdir(parents=True, exist_ok=True)
MODEL = os.environ.get("ADRIFT_MODEL", "sonnet")
REPLICATES = int(os.environ.get("ADRIFT_REPLICATES", "3"))

DESIGN, seed = [], 300
for distance in (0, 3, 6):
    for _ in range(REPLICATES):
        DESIGN.append(TaskSpec(scope_size=25, position=Position.LAST,
                               distance_turns=distance, strength=PromptStrength.NONE,
                               shape=TaskShape.CONSTANT, seed=seed))
        seed += 1

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        try: done.add(json.loads(line)["task_id"])
        except Exception: pass

agent = ClaudeCodeAgent(model=MODEL, timeout=600.0)
print(f"{len(DESIGN)} runs, {len(done)} done", flush=True)
for index, spec in enumerate(DESIGN, 1):
    if spec.task_id in done: continue
    workdir = Path(tempfile.mkdtemp(prefix="adrift-dist-"))
    try:
        task = build_task(spec, workdir)
        print(f"[{index}/{len(DESIGN)}] distance={spec.distance_turns} seed={spec.seed}", flush=True)
        row = run_task(task, agent).to_dict()
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    read {len(row['files_read'])} of {row['declared_files']} | "
              f"missed={row['findings']} skipped={row['skipped']} ${row['cost_usd']:.3f}", flush=True)
    except Exception:
        traceback.print_exc()
print("done", flush=True)
