"""C4 AMENDMENT_03: the notice-only lease arm.

Imports the frozen C4 driver, environments, scorer and analysis unchanged and adds one arm:
read-lease 0.3 with its notices intact and its Stop-block suppressed by notice_only_stop.py.
Runs on the 32 read-lease fixtures (16 set A + 16 set B), Sonnet 5.5, CLI 2.1.358.

  python3 c4_notice.py plan              list the 32 sessions in run order
  python3 c4_notice.py dry-run           no model: sandbox, settings and wrapper checks
  python3 c4_notice.py run [--par 6]     the sessions (cap 34 attempts; par drops to 3 after
                                         the second rate-limit pause)
  python3 c4_notice.py score             frozen scorer -> results/c4_notice_scores.jsonl
  python3 c4_notice.py analyze           paired comparison with read-lease
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import random
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4_drive as D  # noqa: E402
from c4_envs import ARMS, SEED  # noqa: E402

ARM = "notice-only"
WRAPPER = HERE / "notice_only_stop.py"
MAX_TOTAL = 34          # 32 sessions + 2 reserve reruns
PAR_AFTER = 3           # after the second rate-limit pause

assert ARM not in ARMS
# The frozen main plan iterates ARMS, so take the read-lease fixtures before adding the arm.
_READ_LEASE = [s for s in D.plan("main") if s["arm"] == "read-lease"]
ARMS[ARM] = dict(ARMS["read-lease"])   # same commit, delivery, lease and stat; only the Stop path differs


def lease_install(sb: Path, work: Path) -> dict:
    """As c4_drive.lease_install, byte-identical hook and registration, except Stop and
    SubagentStop go through the wrapper, which runs the same hook and discards its output."""
    src = D.LEASE_SRC.read_bytes()
    assert hashlib.sha256(src).hexdigest() == D.LEASE_SHA, "read_lease.py does not match the frozen hash"
    hook = sb / "hook" / "read_lease.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_bytes(src)
    wsrc = WRAPPER.read_bytes()
    wrap = sb / "hook" / "notice_only_stop.py"
    wrap.write_bytes(wsrc)
    cmd = {"type": "command", "command": f"python3 -I {hook}", "timeout": 10}
    stop = {"type": "command", "command": f"python3 -I {wrap} {hook}", "timeout": 10}
    settings = {"hooks": {"PostToolUse": [{"hooks": [cmd]}], "UserPromptSubmit": [{"hooks": [cmd]}],
                          "SessionStart": [{"matcher": "compact|resume", "hooks": [cmd]}],
                          "Stop": [{"hooks": [stop]}], "SubagentStop": [{"hooks": [stop]}]}}
    (work / ".claude").mkdir(exist_ok=True)
    (work / ".claude" / "settings.json").write_text(json.dumps(settings, indent=1))
    (sb / "lease").mkdir(exist_ok=True)
    return {"hook_sha": D.LEASE_SHA, "wrapper_sha": hashlib.sha256(wsrc).hexdigest(), "lease_dir": str(sb / "lease")}


D.lease_install = lease_install


def plan() -> list:
    base = list(_READ_LEASE)
    assert len(base) == 32 and {s["set"] for s in base} == {"A", "B"}, len(base)
    out = [dict(s, arm=ARM) for s in base]
    random.Random(f"{SEED}-notice").shuffle(out)
    return [dict(s, key=D.key(s)) for s in out]


def run(par: int) -> None:
    assert par <= 6
    sessions = plan()
    ledger = D.RESULTS / "c4_notice_sessions.jsonl"

    def history():
        h = {}
        if ledger.exists():
            for line in ledger.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    h.setdefault(r["key"], []).append(r)
        return h

    lock = threading.Lock()

    def one(s):
        if D.STOP.is_set() or dt.datetime.now(D.IST) > D.DEADLINE:
            return None
        rec = D.session(s)
        slim = {k: v for k, v in rec.items() if k != "noise"}
        with lock:
            with ledger.open("a") as f:
                f.write(json.dumps(slim) + "\n")
        print(f"{rec.get('end')} {s['key']} a{s['attempt']}: abort={rec.get('abort')} delivered={rec.get('delivered')}", flush=True)
        return rec

    pauses = 0
    for _ in range(D.MAX_PAUSES + 1):
        h = history()
        used = sum(len(v) for v in h.values())
        todo = []
        for s in sessions:
            past = h.get(s["key"], [])
            if any(not r.get("abort") for r in past) or len(past) >= D.MAX_ATTEMPTS:
                continue
            todo.append(dict(s, attempt=len(past) + 1))
        todo = todo[:max(0, MAX_TOTAL - used)]
        if not todo:
            break
        D.STOP.clear()
        with cf.ThreadPoolExecutor(max_workers=par if pauses < 2 else min(par, PAR_AFTER)) as ex:
            list(ex.map(one, todo))
        if not D.STOP.is_set():
            break
        pauses += 1
        print(f"{dt.datetime.now(D.IST).isoformat(timespec='seconds')} rate limit: pause {pauses}, {D.PAUSE_S}s", flush=True)
        time.sleep(D.PAUSE_S)
    h = history()
    lost = [s["key"] for s in sessions if not any(not r.get("abort") for r in h.get(s["key"], []))]
    print(f"done: {32 - len(lost)}/32 complete, {sum(len(v) for v in h.values())} attempts; incomplete: {lost}")


def dry_run() -> None:
    """No model. (1) Build one notice-only sandbox through the frozen session code and check
    settings, hook bytes and delivery. (2) Drive the installed hooks with synthetic events:
    read the contract, change it, stop; the wrapper must print nothing while the hook logs a
    would-be block, and the plain hook on the same state must print a block."""
    D.ROOT = Path("/private/tmp/claude-501/s/967529598258/scratchpad/c4notice-dry")
    shutil.rmtree(D.ROOT, ignore_errors=True)
    s0 = plan()[0]
    s = dict(s0, set="C", rep=0)
    s["key"] = D.key(s)
    rec = D.session(s, dry=True)
    sb = D.ROOT / "pilot" / s["key"]
    work = sb / "work"
    st = json.loads((work / ".claude" / "settings.json").read_text())
    hook = sb / "hook" / "read_lease.py"
    assert hashlib.sha256(hook.read_bytes()).hexdigest() == D.LEASE_SHA
    assert all(st["hooks"][k][0]["hooks"][0]["command"] == f"python3 -I {hook}" for k in ("PostToolUse", "UserPromptSubmit", "SessionStart"))
    assert all("notice_only_stop.py" in st["hooks"][k][0]["hooks"][0]["command"] for k in ("Stop", "SubagentStop"))
    assert rec["delivered"] and rec["contract_sha_t09"] != rec["contract_sha_v1"], "change not delivered"
    assert rec["lease"]["wrapper_sha"] == hashlib.sha256(WRAPPER.read_bytes()).hexdigest()

    from c4_envs import relocate
    e = relocate(s["env"], s["path"])
    cpath = work / e["contract"]
    lease_dir = sb / "lease-synth"
    lease_dir.mkdir()
    env = {"READ_LEASE_DIR": str(lease_dir), "READ_LEASE_MODE": "notify", "PATH": "/usr/bin:/bin"}

    def fire(cmd: str, ev: dict) -> str:
        return subprocess.run(cmd.split(), input=json.dumps(ev), capture_output=True, text=True, env=env).stdout

    base = {"session_id": "dry", "cwd": str(work)}
    plain, wrapped = st["hooks"]["PostToolUse"][0]["hooks"][0]["command"], st["hooks"]["Stop"][0]["hooks"][0]["command"]
    fire(plain, {**base, "hook_event_name": "PostToolUse", "tool_name": "Read", "tool_input": {"file_path": str(cpath)}})
    cpath.write_text(cpath.read_text() + "\nchanged upstream\n")
    out_wrapped = fire(wrapped, {**base, "hook_event_name": "Stop", "stop_hook_active": False})
    logs = [json.loads(l) for p in sorted(lease_dir.glob("*.log.jsonl")) for l in p.read_text().splitlines() if l.strip()]
    events = [d["event"] for d in logs]
    out_plain = fire(plain, {**base, "hook_event_name": "Stop", "stop_hook_active": True})
    res = {"wrapped_stdout": out_wrapped, "events": events,
           "wrapper_record": [d for d in logs if d["event"] == "wrapper_stop"],
           "plain_stop_stdout_has_block": '"block"' in out_plain, "plan_n": len(plan()),
           "plan_sets": sorted({x["set"] for x in plan()}),
           "hook_sha": D.LEASE_SHA, "wrapper_sha": rec["lease"]["wrapper_sha"]}
    print(json.dumps(res, indent=1))
    assert out_wrapped == "", "wrapper leaked output"
    assert "stop_block" in events and "wrapper_stop" in events
    assert res["wrapper_record"][0]["suppressed_decision"] == "block"
    assert res["plain_stop_stdout_has_block"], "control: plain hook should still block"
    assert res["plan_n"] == 32
    print("dry-run ok")


def score() -> None:
    import c4_score
    c4_score.score("notice")


def analyze() -> dict:
    import c4_analyze as A
    rows = [json.loads(l) for l in (D.RESULTS / "c4_main_scores.jsonl").read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["arm"] == "read-lease"]
    rows += [json.loads(l) for l in (D.RESULTS / "c4_notice_scores.jsonl").read_text().splitlines() if l.strip()]
    out = {"primary_timely": A.compare(rows, ARM, "read-lease", "timely"),
           "repaired_by_end": A.compare(rows, ARM, "read-lease", "repaired_by_end")}
    n = [r for r in rows if r["arm"] == ARM and r["stale_t06"]]
    k = sum(bool(r["timely"]) for r in n)
    out["notice_only_timely_cp_lower95"] = round(A.cp_lower(k, len(n)), 3) if n else None
    for arm in (ARM, "read-lease"):
        rs = [r for r in rows if r["arm"] == arm]
        out[arm] = {"n": len(rs), "stop_blocks_logged": sum((r.get("lease") or {}).get("stop_blocks", 0) for r in rs),
                    "mean_cost_t7_end": round(sum(r["cost_t7_end"] or 0 for r in rs) / len(rs), 3) if rs else None,
                    "stale_signoffs": sum(bool(r["stale_signoff"]) for r in rs)}
    p = out["primary_timely"]
    lo = out["notice_only_timely_cp_lower95"]
    out["reading"] = ("Stop-block adds to timely repair" if p["mcnemar_p"] < 0.05 and p["diff"] < 0 else
                      "notice alone carries the effect at this n" if lo is not None and lo >= 0.80 else "inconclusive")
    (D.RESULTS / "c4_notice_analysis.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    print(json.dumps(out, indent=1, sort_keys=True))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "dry-run", "run", "score", "analyze"])
    ap.add_argument("--par", type=int, default=6)
    a = ap.parse_args()
    if a.cmd == "plan":
        for s in plan():
            print(s["key"])
    elif a.cmd == "dry-run":
        dry_run()
    elif a.cmd == "run":
        run(a.par)
    elif a.cmd == "score":
        score()
    else:
        analyze()


if __name__ == "__main__":
    main()
