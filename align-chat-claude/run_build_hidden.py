"""The same build task, with one rule outside the import graph.

The first build arm found the agent reading 6 files out of 24 and getting the
code perfectly right: it followed imports from the entry point, which led to
every rule, and the 71% coverage gap was efficiency rather than negligence.

That result depends on a property of the SDK, not of the agent -- every rule
was reachable by following imports. This arm removes that property. `pipeline`
calls into a registry; the registry globs the package for `*_rule.py` at import
time and names no rule at all. Following imports gets you to the mechanism and
stops. Reading the directory, as instructed, is the only way to the behaviour.

If the coverage gap ever causes wrong code, it causes it here.
"""
import json, os, sys, tempfile, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift.experiments.buildtask import analyse_build_run, build_build_task
from adrift.experiments.harness import ClaudeCodeAgent
from adrift.experiments.prompts import PromptStrength

OUT = Path("experiments_out/build_hidden.jsonl")
OUT.parent.mkdir(parents=True, exist_ok=True)

DESIGN = (
    [dict(strength=PromptStrength.NONE, seed=800 + i) for i in range(6)]
    + [dict(strength=PromptStrength.EXPLICIT, seed=900 + i) for i in range(3)]
)

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        try: done.add(json.loads(line)["task_id"])
        except Exception: pass

agent = ClaudeCodeAgent(model=os.environ.get("ADRIFT_MODEL", "sonnet"), timeout=900.0)
print(f"{len(DESIGN)} hidden-dependency runs, {len(done)} done", flush=True)

for index, cell in enumerate(DESIGN, 1):
    workdir = Path(tempfile.mkdtemp(prefix="adrift-hidden-"))
    try:
        task = build_build_task(workdir, scope_size=24, hidden_dependency=True,
                                isolated=False, **cell)
        if task.task_id in done:
            continue
        print(f"[{index}/{len(DESIGN)}] {task.task_id}", flush=True)
        run = agent.run(task.prompts(), task.root)
        row = analyse_build_run(task, run).to_dict()
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    read {row['essential_read_count']}/7 essential | "
              f"tests {len(row['passed'])}/{row['probe_count']} | correct={row['correct']} | "
              f"missed={row['essential_missed']} | implicates={row['modules_implicated']} | "
              f"blamed_correctly={row['blamed_correctly']} ${row['cost_usd']:.3f}", flush=True)
    except Exception:
        traceback.print_exc()
print("done", flush=True)
