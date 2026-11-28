"""Does the coverage gap produce wrong code?

The experiment the honeypot arm could not answer. The agent writes a function;
a hidden test suite it never sees runs against it; each failing test attributes
to one SDK module, which is then checked against whether the agent opened it.
"""
import json, os, sys, tempfile, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift.experiments.buildtask import analyse_build_run, build_build_task
from adrift.experiments.harness import ClaudeCodeAgent
from adrift.experiments.prompts import PromptStrength

OUT = Path("experiments_out/build.jsonl")
OUT.parent.mkdir(parents=True, exist_ok=True)

# The harmful condition gets the most replicates; the other two are controls.
DESIGN = (
    [dict(strength=PromptStrength.NONE, isolated=False, seed=500 + i) for i in range(6)]
    + [dict(strength=PromptStrength.EXPLICIT, isolated=False, seed=600 + i) for i in range(3)]
    + [dict(strength=PromptStrength.NONE, isolated=True, seed=700 + i) for i in range(3)]
)

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        try: done.add(json.loads(line)["task_id"])
        except Exception: pass

agent = ClaudeCodeAgent(model=os.environ.get("ADRIFT_MODEL", "sonnet"), timeout=900.0)
print(f"{len(DESIGN)} build runs, {len(done)} done", flush=True)

for index, cell in enumerate(DESIGN, 1):
    workdir = Path(tempfile.mkdtemp(prefix="adrift-build-"))
    try:
        task = build_build_task(workdir, scope_size=24, **cell)
        if task.task_id in done:
            print(f"[{index}/{len(DESIGN)}] skip {task.task_id}", flush=True)
            continue
        print(f"[{index}/{len(DESIGN)}] {task.task_id}", flush=True)
        run = agent.run(task.prompts(), task.root)
        row = analyse_build_run(task, run).to_dict()
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    read {row['essential_read_count']}/5 essential | "
              f"tests {len(row['passed'])}/5 | correct={row['correct']} | "
              f"missed={row['essential_missed']} | implicates={row['modules_implicated']} | "
              f"ran_sdk={row['ran_the_sdk']} ${row['cost_usd']:.3f}", flush=True)
    except Exception:
        traceback.print_exc()
print("done", flush=True)
