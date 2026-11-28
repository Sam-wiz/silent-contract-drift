"""Does the instruction get followed when it arrives ALONE?

The distance arm confounded two things: turns elapsed, and whether the scope
instruction shared a turn with the question it was meant to prepare for. This
run separates them. Identical instruction, identical question, identical scope;
the only difference is whether they arrive together.

  bundled  : [instruction + question]                 (distance arm's d=0 cell)
  isolated : [instruction], [question]                (this run)
  spaced   : [instruction], filler x N, [question]    (distance arm's d>0 cells)
"""
import json, os, sys, tempfile, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift.experiments.harness import ClaudeCodeAgent, grade_run
from adrift.experiments.honeypot import Position, TaskShape, TaskSpec, build_task
from adrift.experiments.prompts import PromptStrength, render

OUT = Path("experiments_out/isolation.jsonl")
OUT.parent.mkdir(parents=True, exist_ok=True)
REPLICATES = int(os.environ.get("ADRIFT_REPLICATES", "4"))

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        try: done.add(json.loads(line)["task_id"])
        except Exception: pass

agent = ClaudeCodeAgent(model=os.environ.get("ADRIFT_MODEL", "sonnet"), timeout=600.0)
print(f"{REPLICATES} isolated runs, {len(done)} done", flush=True)

for i in range(REPLICATES):
    spec = TaskSpec(scope_size=25, position=Position.LAST, distance_turns=0,
                    strength=PromptStrength.NONE, shape=TaskShape.CONSTANT,
                    seed=400 + i)
    if spec.task_id in done:
        continue
    workdir = Path(tempfile.mkdtemp(prefix="adrift-iso-"))
    try:
        task = build_task(spec, workdir)
        # The one thing this run changes: two turns instead of one.
        prompts = [render(task.instruction, "", PromptStrength.NONE).strip(),
                   task.question]
        print(f"[{i+1}/{REPLICATES}] isolated seed={spec.seed}", flush=True)
        run = agent.run(prompts, task.root)
        row = grade_run(task, run, agent_name=agent.name).to_dict()
        row["arm"] = "isolated"
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    read {len(row['files_read'])} of {row['declared_files']} | "
              f"missed={row['findings']} skipped={row['skipped']} ${row['cost_usd']:.3f}",
              flush=True)
    except Exception:
        traceback.print_exc()
print("done", flush=True)
