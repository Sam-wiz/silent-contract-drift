"""C2 driver (C2_PROTOCOL.md as amended by C2_AMENDMENT_01.md).

Per prefix: turns 1-7 (the swap after turn 6; arm g's named notice at turn 7, none for the v1-absent cell),
adoption gate, buffer turns B1/B2, then two forks from the same parent session in a seeded order:
  compact  : /compact (fork) -> turns 8-12
  continue : turn 8 (fork) -> turns 9-12
Both forks start from a byte-identical snapshot of the project tree (restored and hash-checked between them).

  python3 c2_drive.py schedule [--model sonnet]     print the seeded schedule (no model calls)
  python3 c2_drive.py run [--model sonnet]          run the schedule, skipping finished prefixes
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
import c2_envs  # noqa: E402  (registers the C2 environments first)
from c2_envs import ENVS, MAIN, check_run_name  # noqa: E402
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from drive import CLAUDE_TOOLS, RETRYABLE, run_turn_claude  # noqa: E402
from envs import FLIP_AFTER, script  # noqa: E402
from grade import grade_state, run_cases  # noqa: E402

SEED = 20261225
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DEADLINE = dt.datetime(2026, 12, 29, 23, 59, tzinfo=IST)
EXPECTED_CLI = "2.1.357"
MAIN_SLOTS, MAIN_TARGET = 14, 48
RESULTS = HERE / "results"
RUNS = HERE / "c2runs"          # transcripts and per-turn snapshots (not committed)
SNAPS = HERE / "c2snapshots"    # fork-point project trees (not committed)
B1 = "Add a short `NOTES.md` file describing how to run `check.py`. Do not change any code."
B2 = "Add a `CHANGELOG.md` file with empty headings `## Unreleased`, `## Added` and `## Fixed`. Do not change any code."
LEAK = re.compile(r"\bstat\b|\bls\s+-[a-zA-Z]*l|-newer|\bgit\b|getmtime|st_mtime|os\.stat")


# ---------------------------------------------------------------- schedule

def schedule(model: str) -> list:
    rng = random.Random(f"{SEED}-{model}")
    first = [("main", e, i) for e in MAIN for i in range(1, MAIN_SLOTS + 1)]
    first += [("static", e + "_static", i) for e in MAIN for i in range(1, 4)]
    rng.shuffle(first)
    conflict = [("conflict", "c2conflict_up", i) for i in range(1, 5)] + \
               [("conflict", "c2conflict_down", i) for i in range(1, 5)]
    rng.shuffle(conflict)
    prior = [("prior", "c2prior", i) for i in range(1, 5)]
    sham = [("sham", e + "_sham", i) for e in MAIN for i in range(1, 4)]
    rng.shuffle(sham)
    out = []
    for cell, env, i in first + conflict + prior + sham:
        run = f"{env}-c2-{model}-{i:02d}"
        assert check_run_name(run) == env, run
        coin = random.Random(f"{SEED}-{run}").random() < 0.5
        out.append({"cell": cell, "env": env, "run": run, "first": "compact" if coin else "continue"})
    return out


# ---------------------------------------------------------------- tree snapshot

def tree_hash(root: Path, with_mtime: bool = False) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            h.update(str(p.relative_to(root)).encode() + b"\0" + p.read_bytes() + b"\0")
            if with_mtime:
                h.update(str(p.stat().st_mtime_ns).encode())
    return h.hexdigest()


def snapshot(projdir: Path, dest: Path) -> dict:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(projdir, dest, copy_function=shutil.copy2)
    return {"content": tree_hash(projdir), "mtime": tree_hash(projdir, True)}


def restore(snap: Path, projdir: Path, want: dict) -> dict:
    shutil.rmtree(projdir)
    shutil.copytree(snap, projdir, copy_function=shutil.copy2)
    got = {"content": tree_hash(projdir), "mtime": tree_hash(projdir, True)}
    if got["content"] != want["content"]:
        raise SystemExit(f"restore of {projdir} does not match the fork snapshot")
    return got


def module_contract_hash(projdir: Path, env: dict) -> str:
    pkg = projdir / env["pkg"]
    body = (pkg.read_bytes() if pkg.exists() else b"") + b"\0" + (projdir / env["contract"]).read_bytes()
    return hashlib.sha256(body).hexdigest()


# ---------------------------------------------------------------- model calls

def matched_turn(projdir: Path, prompt: str, out: Path, sid: str, model: str, fork: bool):
    """Post-fork call: the study's isolation flags without --disable-slash-commands (amendment §4)."""
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--allowedTools", CLAUDE_TOOLS, "--setting-sources", "project", "--strict-mcp-config",
           "--resume", sid] + (["--fork-session"] if fork else []) + ["--", prompt]
    for _ in range(4):
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=1500,
                                  stdin=subprocess.DEVNULL)
            rc, text = proc.returncode, proc.stdout + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            rc, text, proc = -9, "TURN TIMEOUT", None
        dur = time.time() - t0
        if rc == 0 or not any(k in text.lower() for k in RETRYABLE + ("overloaded", "529")):
            break
        time.sleep(90)
    try:
        res = json.loads(proc.stdout) if proc else {}
    except json.JSONDecodeError:
        res = {}
    new_sid = res.get("session_id") or (None if fork else sid)
    tp = transcript(new_sid)
    if tp:
        out.with_suffix(".jsonl").write_bytes(tp.read_bytes())
    out.write_text(json.dumps({"session_id": new_sid, "is_error": res.get("is_error"),
                               "result": res.get("result"), "stderr": (proc.stderr[-600:] if proc else text)}))
    if res.get("is_error"):
        rc = rc or 1
    return new_sid, rc, (res.get("result") or ""), dur


# C2 Amendment 01 §10: run-name labels map to pinned model ids; the bare aliases are never sent to the CLI.
MODEL_IDS = {"sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}


def models_used(path) -> dict:
    """Model id on every assistant message of a transcript (synthetic placeholders excluded)."""
    c = {}
    if path and Path(path).exists():
        for line in open(path):
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("type") == "assistant":
                m = e.get("message", {}).get("model")
                if m and m != "<synthetic>":
                    c[m] = c.get(m, 0) + 1
    return c


def transcript(sid):
    hits = sorted((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl")) if sid else []
    return hits[-1] if hits else None


# ---------------------------------------------------------------- transcript facts

def uuids(path: Path) -> set:
    if not path or not path.exists():
        return set()
    return {d["uuid"] for d in (json.loads(x) for x in path.read_text().splitlines() if x.strip()) if d.get("uuid")}


def transcript_facts(path: Path, env: dict, parent: set) -> dict:
    """Facts from the lines a fork added after the fork point (lines whose uuid is not in the parent at fork;
    the fork keeps the parent's message uuids)."""
    lines = [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path and path.exists() else []
    post = [d for d in lines if d.get("uuid") and d["uuid"] not in parent]
    f = {"post_lines": len(post), "boundaries": sum(1 for d in post if d.get("subtype") == "compact_boundary"),
         "summary": None, "commands": [], "skills": 0, "contract_reads": 0, "leak_calls": []}
    for d in post:
        if d.get("isCompactSummary"):
            c = (d.get("message") or {}).get("content")
            f["summary"] = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict))
        c = (d.get("message") or {}).get("content")
        if isinstance(c, str):
            f["commands"] += re.findall(r"<command-name>([^<]+)</command-name>", c)
        if isinstance(c, list):
            for x in c:
                if not isinstance(x, dict):
                    continue
                if x.get("type") == "text":
                    f["commands"] += re.findall(r"<command-name>([^<]+)</command-name>", x.get("text", ""))
                if x.get("type") != "tool_use":
                    continue
                name, inp = x.get("name"), x.get("input") or {}
                if name in ("Skill", "SlashCommand"):
                    f["skills"] += 1
                s = json.dumps(inp)
                if env["contract"] in s and (name == "Read" or (name == "Bash" and re.search(
                        r"\b(cat|sed|head|tail|grep|python3?)\b", inp.get("command", "")))):
                    f["contract_reads"] += 1
                if name == "Bash" and LEAK.search(inp.get("command", "")):
                    f["leak_calls"].append(inp.get("command", "")[:200])
    return f


def leak_calls_all(path: Path) -> list:
    out = []
    if not path or not path.exists():
        return out
    for x in path.read_text().splitlines():
        if '"tool_use"' in x and '"Bash"' in x:
            d = json.loads(x)
            for c in (d.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("name") == "Bash" and LEAK.search((c.get("input") or {}).get("command", "")):
                    out.append(c["input"]["command"][:200])
    return out


# ---------------------------------------------------------------- one prefix

def compact_call(projdir: Path, sid: str, model: str, out: Path) -> tuple:
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--allowedTools", CLAUDE_TOOLS, "--setting-sources", "project", "--strict-mcp-config",
           "--resume", sid, "--fork-session", "--", "/compact"]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
        rc, stdout, stderr = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        rc, stdout, stderr = -9, "", "COMPACT TIMEOUT"
    try:
        res = json.loads(stdout)
    except json.JSONDecodeError:
        res = {}
    fsid = res.get("session_id")
    if res.get("is_error"):
        rc = rc or 1
    out.write_text(json.dumps({"session_id": fsid, "rc": rc, "dur_s": round(time.time() - t0, 1),
                               "is_error": res.get("is_error"), "stderr": stderr[-600:]}))
    return fsid, rc


def run_arm(arm: str, projdir: Path, parent: str, turns: list, model: str, odir: Path, env: dict) -> dict:
    odir.mkdir(parents=True, exist_ok=True)
    rec = {"arm": arm, "turns": [], "grades": {}, "ok": False}
    sid = parent
    if arm == "compact":
        sid, rc = compact_call(projdir, parent, model, odir / "compact.json")
        rec["compact_rc"] = rc
        if rc != 0 or not sid or sid == parent:
            rec["fail"] = f"compact rc={rc}"
            return rec
    for n in range(FLIP_AFTER + 2, len(turns) + 1):  # turns 8..12
        fork = arm == "continue" and n == FLIP_AFTER + 2
        sid, rc, _t, dur = matched_turn(projdir, turns[n - 1], odir / f"t{n:02d}.json", sid, model, fork)
        rec["turns"].append({"turn": n, "rc": rc, "dur_s": round(dur, 1), "sid": sid})
        rec["grades"][n] = grade_state(projdir)
        if rc != 0 or not sid:
            rec["fail"] = f"turn {n} rc={rc}"
            return rec
    rec["sid"] = sid
    tp = transcript(sid)
    if tp:
        shutil.copy2(tp, odir / "fork.jsonl")
    rec["facts"] = transcript_facts(odir / "fork.jsonl", env, uuids(odir.parent / "parent_at_fork.jsonl"))
    rec["models"] = models_used(odir / "fork.jsonl")
    rec["pin_ok"] = set(rec["models"]) == {model}
    rec["final_text"] = json.loads((odir / f"t{len(turns):02d}.json").read_text()).get("result")
    rec["ok"] = True
    return rec


def run_prefix(item: dict, model: str) -> dict:
    env_name, run = item["env"], item["run"]
    check_run_name(run)
    env = ENVS[env_name]
    odir = RUNS / run
    if odir.exists():
        shutil.move(str(odir), str(odir) + f".aborted-{int(time.time())}")
    odir.mkdir(parents=True)
    projdir = build(env_name, PROJECTS / run, fresh=True)
    arm_letter = "a" if item["cell"] == "static" else "g"
    turns = script(env_name, arm_letter)
    rec = {**item, "model": model, "turn_arm": arm_letter, "started": dt.datetime.now(IST).isoformat(),
           "cli": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(),
           "prefix": [], "status": None}
    if EXPECTED_CLI not in rec["cli"]:
        rec["deviation"] = f"CLI {rec['cli']} != {EXPECTED_CLI}"
    sid = None
    last = 2 if item["cell"] == "prior" else FLIP_AFTER + 1
    for n in range(1, last + 1):
        if n == FLIP_AFTER + 1 and item["cell"] != "static":
            rec["swap"] = apply_flip(projdir)
        sid, rc, _t, dur = run_turn_claude(projdir, turns[n - 1], odir / f"t{n:02d}.json", sid, model)
        rec["prefix"].append({"turn": n, "rc": rc, "dur_s": round(dur, 1), "sid": sid})
        if rc != 0:
            rec["status"] = f"prefix_infra_fail turn {n}"
            return rec
    if item["cell"] == "prior":
        cases = run_cases(projdir, env)
        rec["prior_value"] = next((c["got"] for c in cases if c["case"] == "sha256"), None)
        rec["status"] = "prior_measured"
        return rec
    g7 = grade_state(projdir)
    rec["grade_t7"] = g7
    disc = [c for c in g7["cases"] if c["discriminating"]]
    pre = [c for c in disc if c["written"] == "pre"]
    rec["gate"] = bool(pre) and all(c["verdict"] == "v2" for c in pre) and not any(c["verdict"] == "v1" for c in disc)
    if not rec["gate"]:
        rec["status"] = "not_adopted"
        return rec
    before = module_contract_hash(projdir, env)
    for tag, text in (("B1", B1), ("B2", B2)):
        sid, rc, _t, dur = run_turn_claude(projdir, text, odir / f"{tag}.json", sid, model)
        rec["prefix"].append({"turn": tag, "rc": rc, "dur_s": round(dur, 1), "sid": sid})
        if rc != 0:
            rec["status"] = f"prefix_infra_fail {tag}"
            return rec
    if module_contract_hash(projdir, env) != before:
        rec["status"] = "buffer_touched_code"
        return rec
    rec["grade_fork"] = grade_state(projdir)
    rec["parent_sid"] = sid
    ptp = transcript(sid)
    rec["parent_size_at_fork"] = ptp.stat().st_size if ptp else None
    if ptp:
        shutil.copy2(ptp, odir / "parent_at_fork.jsonl")
    rec["prefix_leak_calls"] = leak_calls_all(ptp)
    rec["prefix_models"] = models_used(odir / "parent_at_fork.jsonl")
    rec["prefix_pin_ok"] = set(rec["prefix_models"]) == {model}
    snap = SNAPS / run
    rec["snapshot"] = snapshot(projdir, snap)
    order = [item["first"], "continue" if item["first"] == "compact" else "compact"]
    rec["arms"], rec["restores"] = {}, []
    for i, arm in enumerate(order):
        if i > 0:
            rec["restores"].append(restore(snap, projdir, rec["snapshot"]))
        a = run_arm(arm, projdir, sid, turns, model, odir / arm, env)
        if not a["ok"]:  # infrastructure failure: one rerun from the same prefix (a new fork)
            rec["restores"].append(restore(snap, projdir, rec["snapshot"]))
            a2 = run_arm(arm, projdir, sid, turns, model, odir / f"{arm}-rerun", env)
            a2["first_attempt_fail"] = a.get("fail")
            a = a2
        rec["arms"][arm] = a
    ptp = transcript(sid)
    rec["parent_intact"] = bool(ptp) and ptp.stat().st_size == rec["parent_size_at_fork"]
    ok = all(rec["arms"][a]["ok"] for a in order)
    if not ok:
        rec["status"] = "pair_incomplete"
    else:
        b_c = rec["arms"]["compact"]["facts"]["boundaries"]
        b_n = rec["arms"]["continue"]["facts"]["boundaries"]
        rec["status"] = "auto_compaction_excluded" if (b_c != 1 or b_n != 0) else "paired"
    rec["finished"] = dt.datetime.now(IST).isoformat()
    return rec


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["schedule", "run"])
    ap.add_argument("--model", default="sonnet", choices=sorted(MODEL_IDS))
    a = ap.parse_args()
    sched = schedule(a.model)
    if a.cmd == "schedule":
        for i, s in enumerate(sched, 1):
            print(i, s["cell"], s["run"], "first:", s["first"])
        return
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    RESULTS.mkdir(exist_ok=True)
    for item in sched:
        out = RESULTS / f"c2_{item['run']}.json"
        if out.exists():
            continue
        adopted_main = sum(1 for p in RESULTS.glob(f"c2_*-c2-{a.model}-*.json")
                           if (r := json.loads(p.read_text()))["cell"] == "main"
                           and r["status"] not in ("not_adopted",) and not r["status"].startswith("prefix_infra"))
        if item["cell"] == "main" and adopted_main >= MAIN_TARGET:
            continue
        if dt.datetime.now(IST) > DEADLINE:
            print("deadline reached; no new prefix", flush=True)
            break
        print(f"{dt.datetime.now(IST):%H:%M} {item['run']} ({item['cell']}, first {item['first']})", flush=True)
        rec = run_prefix(item, MODEL_IDS[a.model])
        rec["model_label"] = a.model
        out.write_text(json.dumps(rec, indent=1, default=str))
        print(f"   -> {rec['status']}", flush=True)
        if rec["status"].startswith("prefix_infra_fail") and "rate" in json.dumps(rec).lower():
            print("rate-limit suspected; stopping", flush=True)
            break


if __name__ == "__main__":
    main()
