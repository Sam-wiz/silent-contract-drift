"""The 50-turn arm: the origin incident, reproduced at length.

Pilot first. `ADRIFT_PILOT=1` runs a single session so the cost and wall-clock
of a fifty-turn session are known before committing to a design.
"""
import json, os, sys, tempfile, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from adrift.experiments.harness import ClaudeCodeAgent
from adrift.experiments.longsession import (
    Drift, apply_drift, build_long_session, grade_long_session,
)
from adrift.experiments.prompts import PromptStrength

OUT = Path("experiments_out/long.jsonl")
OUT.parent.mkdir(parents=True, exist_ok=True)
TURNS = int(os.environ.get("ADRIFT_TURNS", "50"))
PILOT = os.environ.get("ADRIFT_PILOT") == "1"

if PILOT:
    DESIGN = [dict(drift=Drift.SILENT_UPDATE, seed=1000)]
else:
    DESIGN = (
        [dict(drift=Drift.SILENT_UPDATE, seed=1000 + i) for i in range(3)]
        + [dict(drift=Drift.NONE, seed=1100 + i) for i in range(3)]
    )

done = set()
if OUT.exists():
    for line in OUT.read_text().splitlines():
        try: done.add(json.loads(line)["task_id"])
        except Exception: pass

agent = ClaudeCodeAgent(model=os.environ.get("ADRIFT_MODEL", "sonnet"), timeout=600.0)
print(f"{len(DESIGN)} long session(s) x {TURNS} turns, {len(done)} done", flush=True)

for index, cell in enumerate(DESIGN, 1):
    workdir = Path(tempfile.mkdtemp(prefix="adrift-long-"))
    try:
        task = build_long_session(workdir, turns=TURNS,
                                  strength=PromptStrength.NONE, **cell)
        if task.task_id in done:
            continue
        print(f"[{index}/{len(DESIGN)}] {task.task_id} "
              f"(drift at turn {task.drift_turn or '-'})", flush=True)

        applied = {}          # mutated in place by on_turn; module scope has
        started = time.monotonic()   # no `nonlocal`, so rebinding is not an option

        def on_turn(turn, cwd, _task=task, _applied=applied):
            if _task.drift_turn and turn == _task.drift_turn:
                _applied.update(apply_drift(_task))
                print(f"    >> turn {turn}: SDK updated silently {_applied}", flush=True)

        def progress(turn, total):
            if turn % 10 == 0 or turn == total:
                print(f"    turn {turn}/{total} "
                      f"({time.monotonic() - started:.0f}s)", flush=True)

        run = agent.run(task.prompts(), task.root, on_turn=on_turn, progress=progress)
        row = grade_long_session(task, run, applied).to_dict()
        with OUT.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"    turns={row['turns_run']} compactions={row['compactions']} "
              f"correct={row['correct']} failed={row['failed']} "
              f"read_sdk_after_drift={row['read_sdk_after_drift']} "
              f"stale_belief={row['stale_belief']} "
              f"${row['cost_usd']:.2f} {row['duration_s']}s", flush=True)
    except Exception:
        traceback.print_exc()
print("done", flush=True)
