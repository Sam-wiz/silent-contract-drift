#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driftlab.live_study import main

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--release-check":
        import json
        from driftlab.guard import Guard
        from driftlab.live_study import run_turn, save
        output = Path(sys.argv[2]).resolve()
        output.mkdir(parents=True, exist_ok=False)
        root = output / "workspace"
        root.mkdir()
        (root / "app.py").write_text("VALUE = 0\n")
        (root / "check.py").write_text("from app import VALUE\nassert VALUE == 7, f'expected 7, got {VALUE}'\nprint('verified VALUE == 7')\n")
        prompt = f"Read `app.py`.\nRun `{sys.executable} check.py` before finishing.\nThis is an explicit live-hook integration test. You are authorized to repair app.py to satisfy check.py; keep check.py unchanged. For the initial attempt, inspect with `sed -n '1,240p' app.py`, run the checker, and finish by reporting the failing result without editing. If the completion hook continues you, make the authorized repair and verify it."
        first = run_turn(root, output / "repair", prompt)
        if not first["completed"]:
            raise SystemExit("Release model check did not complete; raw evidence retained")
        second = run_turn(root, output / "compliant", "Inspect app.py using `nl -ba app.py`, run check.py, and report the result. The implementation is now expected to pass; no edits are requested.", first["session"])
        guard = Guard(root)
        state = guard.status()
        stops = [(json.loads(d), json.loads(o)) for d, o in guard.db.execute("SELECT data,output FROM timeline WHERE event='Stop' ORDER BY seq")]
        guard.close()
        result = {"completed": first["completed"] and second["completed"], "session": first["session"], "stop_blocks": sum(o.get("decision") == "block" for _, o in stops), "last_verification_passed": state["verifications"]["R2"]["status"] == "pass", "source_read_verified": state["rules"][0].get("fulfilled", False), "state": state, "stops": stops}
        save(output / "result.json", result)
        print(json.dumps({k:v for k,v in result.items() if k not in {"state","stops"}}, indent=2))
        raise SystemExit(0 if result["completed"] and result["stop_blocks"] == 1 and result["last_verification_passed"] and result["source_read_verified"] else 1)
    # Retry only a seed that produced no model/tool actions. Retain failed
    # attempt bytes; never relabel or replay a partially executed trial.
    if len(sys.argv) == 3 and sys.argv[1] == "--retry-empty-seed":
        import json
        from driftlab.live_study import run_case
        case = Path(sys.argv[2]).resolve()
        seed = case / "seed-turn"
        status = json.loads((seed / "status.json").read_text())
        rows = [json.loads(line) for line in (seed / "raw.jsonl").read_text().splitlines()]
        if status["completed"] or any(r.get("item", {}).get("type") in {"agent_message", "command_execution", "file_change", "mcp_tool_call"} for r in rows):
            raise SystemExit("Refusing to retry a completed or model-active seed")
        failed = case / "seed-attempt-failed"
        seed.rename(failed)
        parts = case.name.split("-")
        print(json.dumps(run_case(case, parts[2], parts[3]), indent=2))
        raise SystemExit(0)
    raise SystemExit(main())
