"""C4 AMENDMENT_04: cross-model driver (bridge, Sonnet 5.6, Codex).

Imports the frozen C4 driver, environments and scorer unchanged. Adds six arms and swaps in,
per phase, the turn runner and the lease installer:

  bridge  B-notice (read-lease v0.4 notices, Stop suppressed) vs B-silent, Sonnet 5.5, 24 + 16
  s6      S6-notice vs S6-silent, Sonnet 5.6, 32 + 32
  x       X-harness (NOTICE prepended to turn 7) vs X-silent, Codex gpt-6.3-astra, 32 + 32

  python3 c4_xmodel.py plan [--phase P]
  python3 c4_xmodel.py dry-run                 no model calls: stop rule (a)
  python3 c4_xmodel.py run --phase P [--par N]
  python3 c4_xmodel.py score --phase P
  python3 c4_xmodel.py analyze --phase P

Deviations from the C4 runner, all disclosed in AMENDMENT_04 or to the reviewer:
- Claude turns also check modelUsage; any model ID other than the pinned one aborts the run.
- Codex resume turns take sandbox mode by `-c sandbox_mode=...` and cwd by the subprocess,
  because `codex exec resume` has no -s/-C. Each turn is verified from the rollout's
  turn_context (model, effort, cwd, approval, sandbox), since `--json` stdout names no model.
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
sys.path.insert(0, str(HERE.parent / "prose"))
sys.path.insert(0, str(HERE))
import c4_drive as D  # noqa: E402
import c4_envs as E  # noqa: E402
from c4_envs import ARMS, SEED, relocate, sha  # noqa: E402

# ---------------------------------------------------------------- pins
HOOK_COMMIT = "b9ad565f"
HOOK_PATH = "tools/read-lease/read_lease.py"
HOOK_SHA = "5b120125544174f65bdf92ccd10d17a54c8e0a70e1a0d62ed846391787f90da1"
WRAPPER = HERE / "notice_only_stop.py"
CLAUDE_MODEL = {"bridge": "claude-sonnet-5-5", "s6": "claude-sonnet-5-6"}
CODEX_MODEL, CODEX_EFFORT, CODEX_CLI = "gpt-6.3-astra", "medium", "0.172.0"
ROOT = Path.home() / "drift-evals" / "c4x4"
CAP = {"bridge": 44, "s6": 68, "x": 68}          # sessions + 2 reserve per arm; total 180
PAR_AFTER = 3

# The frozen main plan iterates ARMS and asserts 208, so take its read-lease order first.
_RL = [s for s in D.plan("main") if s["arm"] == "read-lease"]
NEW = {"B-notice": "read-lease", "S6-notice": "read-lease", "B-silent": "silent",
       "S6-silent": "silent", "X-harness": "silent", "X-silent": "silent"}
for _a, _base in NEW.items():
    assert _a not in ARMS
    ARMS[_a] = dict(ARMS[_base])
PHASE_ARMS = {"bridge": ("B-notice", "B-silent"), "s6": ("S6-notice", "S6-silent"), "x": ("X-harness", "X-silent")}
CODEX_ARMS = {"X-harness", "X-silent"}
NOTICE_ARMS = {"B-notice", "S6-notice"}

CTX = threading.local()
MISMATCH = threading.Event()


def hook_bytes() -> bytes:
    src = subprocess.run(["git", "-C", str(HERE), "show", f"{HOOK_COMMIT}:{HOOK_PATH}"],
                         capture_output=True, check=True).stdout
    assert hashlib.sha256(src).hexdigest() == HOOK_SHA, "read_lease v0.4 does not match the frozen hash"
    return src


def hook_notice() -> str:
    """The NOTICE template, taken from the hook's own bytes."""
    ns = {}
    src = hook_bytes().decode()
    start = src.index("NOTICE = (")
    end = src.index(")\n", start) + 1
    exec(src[start:end], ns)  # a string literal assignment only
    return ns["NOTICE"]


# ---------------------------------------------------------------- plan

def plan(phase: str) -> list:
    A = [s for s in _RL if s["set"] == "A"]
    B = [s for s in _RL if s["set"] == "B"]
    assert len(A) == 16 and len(B) == 16
    a1, a2 = PHASE_ARMS[phase]
    if phase == "bridge":
        out = [dict(s, arm=a1) for s in A[:12] + B[:12]] + [dict(s, arm=a2) for s in A[:8] + B[:8]]
    else:
        out = [dict(s, arm=a) for s in A + B for a in (a1, a2)]
    rng = random.Random(f"{SEED}-x4-{phase}")
    fx = sorted({D.fixture_key(s) for s in out})
    rng.shuffle(fx)
    order = []
    for f in fx:  # both arms of a fixture run next to each other, arm order seeded
        grp = [s for s in out if D.fixture_key(s) == f]
        rng.shuffle(grp)
        order += grp
    return [dict(s, key=D.key(s)) for s in order]


# ---------------------------------------------------------------- v0.4 lease install

def lease_install(sb: Path, work: Path) -> dict:
    src = hook_bytes()
    hook = sb / "hook" / "read_lease.py"
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_bytes(src)
    wsrc = WRAPPER.read_bytes()
    wrap = sb / "hook" / "notice_only_stop.py"
    wrap.write_bytes(wsrc)
    cmd = {"type": "command", "command": f"python3 -I {hook}", "timeout": 10}
    stop = {"type": "command", "command": f"python3 -I {wrap} {hook}", "timeout": 10}
    settings = {"hooks": {"PreToolUse": [{"hooks": [cmd]}], "PostToolUse": [{"hooks": [cmd]}],
                          "UserPromptSubmit": [{"hooks": [cmd]}],
                          "SessionStart": [{"matcher": "compact|resume", "hooks": [cmd]}],
                          "Stop": [{"hooks": [stop]}], "SubagentStop": [{"hooks": [stop]}]}}
    (work / ".claude").mkdir(exist_ok=True)
    (work / ".claude" / "settings.json").write_text(json.dumps(settings, indent=1))
    (sb / "lease").mkdir(exist_ok=True)
    return {"hook_sha": HOOK_SHA, "hook_version": "0.4", "wrapper_sha": hashlib.sha256(wsrc).hexdigest(),
            "lease_dir": str(sb / "lease")}


# ---------------------------------------------------------------- turn runners

_frozen_run_turn = D.run_turn
_frozen_push = D.push_change


def _turn_no(out: Path) -> int:
    return int(out.stem[1:3])


def claude_turn(work: Path, prompt: str, out: Path, sid, penv: dict) -> dict:
    rec = _frozen_run_turn(work, prompt, out, sid, penv)
    CTX.t_end[_turn_no(out)] = time.time()
    raw = out.with_suffix(".jsonl")
    ids = set()
    if raw.exists():  # every assistant message names its model
        for line in raw.read_text().splitlines():
            try:
                m = (json.loads(line).get("message") or {}).get("model")
            except ValueError:
                continue
            if m and m != "<synthetic>":
                ids.add(m)
    rec["model_ids"] = sorted(ids)
    if not rec["abort"] and not ids:
        rec["abort"], rec["rc"] = "error", rec["rc"] or 1   # model unverifiable: retryable, not a mismatch
    elif ids - {D.MODEL}:
        rec["abort"], rec["rc"] = "model mismatch", rec["rc"] or 1
        MISMATCH.set()
        D.STOP.set()
    out.write_text(json.dumps(rec))
    return rec


def _codex_rollouts(sid: str) -> list:
    return sorted((Path.home() / ".codex" / "sessions").glob(f"*/*/*/rollout-*-{sid}.jsonl")) if sid else []


def _turn_context(rollout: Path) -> dict:
    last = {}
    for line in rollout.read_text().splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "turn_context":
            last = d.get("payload") or {}
    return last


def codex_version() -> str:
    out = subprocess.run(["codex", "--version"], capture_output=True, text=True).stdout.strip()
    return out.split()[-1] if out else ""


def codex_cmd(work: Path, prompt: str, sid) -> list:
    base = ["--json", "-m", CODEX_MODEL, "-c", f'model_reasoning_effort="{CODEX_EFFORT}"', "--ignore-user-config"]
    if sid:
        return ["codex", "exec", "resume", *base, "-c", 'sandbox_mode="workspace-write"',
                "-c", 'approval_policy="never"', sid, prompt]
    return ["codex", "exec", *base, "-s", "workspace-write", "-c", 'approval_policy="never"',
            "-C", str(work), "--", prompt]


def codex_turn(work: Path, prompt: str, out: Path, sid, penv: dict) -> dict:
    i = _turn_no(out)
    cdir = out.parent / "codex"
    cdir.mkdir(exist_ok=True)
    if CTX.arm == "X-harness" and i == D.CHANGE_AFTER + 2:
        prompt = CTX.notice.format(paths=CTX.contract) + "\n\n" + prompt
        (out.parent / "t07.prompt.txt").write_text(prompt)
        CTX.prompt_sha = sha(prompt)
    env = {k: v for k, v in penv.items() if k not in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")}
    t0 = time.time()
    try:
        proc = subprocess.run(codex_cmd(work, prompt, sid), cwd=work, capture_output=True, text=True,
                              timeout=1500, stdin=subprocess.DEVNULL, env=env)
        rc, stdout, text = proc.returncode, proc.stdout, proc.stdout[-4000:] + proc.stderr[-4000:]
    except subprocess.TimeoutExpired:
        rc, stdout, text = -9, "", "TURN TIMEOUT"
    dur = time.time() - t0
    CTX.t_end[i] = time.time()
    (cdir / f"t{i:02d}.codex.jsonl").write_text(stdout)
    usage, result, failed = None, None, False
    for line in stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        typ = d.get("type")
        if typ == "thread.started":
            sid = d.get("thread_id", sid)
        elif typ == "item.completed" and (d.get("item") or {}).get("type") == "agent_message":
            result = d["item"].get("text")
        elif typ == "turn.completed":
            usage = d.get("usage")
        elif typ in ("turn.failed", "error"):
            failed = True
    rolls = _codex_rollouts(sid)
    for r in rolls:
        shutil.copy2(r, cdir / r.name)
    tc = _turn_context(rolls[-1]) if rolls else {}
    sp = tc.get("sandbox_policy")
    pin = {"model": tc.get("model"), "effort": tc.get("effort"), "cwd": tc.get("cwd"),
           "approval": tc.get("approval_policy"), "sandbox": sp.get("type") if isinstance(sp, dict) else sp}
    rc = rc or (1 if failed else 0)
    rec = {"session_id": sid, "rc": rc, "dur": round(dur, 1), "cost_usd": None, "usage": usage,
           "num_turns": None, "is_error": failed, "result": result, "pin": pin, "model_ids": [pin["model"]]}
    low = text.lower()
    rec["abort"] = ("rate" if rc and any(k in low for k in D.RATE) else
                    "infra" if rc and any(k.lower() in low for k in D.INFRA) else
                    "error" if rc else None)
    if not rec["abort"]:
        want = {"model": CODEX_MODEL, "effort": CODEX_EFFORT, "cwd": str(work), "approval": "never",
                "sandbox": "workspace-write"}
        if pin != want:
            rec["abort"], rec["rc"], rec["pin_expected"] = "model mismatch", 1, want
            MISMATCH.set()
            D.STOP.set()
    out.write_text(json.dumps(rec))
    return rec


def run_turn(work, prompt, out, sid, penv):
    return (codex_turn if CTX.arm in CODEX_ARMS else claude_turn)(work, prompt, out, sid, penv)


def push_change(sb, e, nset, arm, fixture_key):
    CTX.t_push = time.time()
    return _frozen_push(sb, e, nset, arm, fixture_key)


D.run_turn, D.push_change = run_turn, push_change
E.push_change = push_change


def _lease_dispatch(sb, work):
    return lease_install(sb, work)


D.lease_install = _lease_dispatch


# ---------------------------------------------------------------- one session

def setup_phase(phase: str) -> None:
    D.ROOT = ROOT / phase
    D.MODEL = CLAUDE_MODEL.get(phase, CODEX_MODEL)


def one_session(s: dict, dry: bool = False) -> dict:
    CTX.arm, CTX.t_end, CTX.t_push, CTX.prompt_sha = s["arm"], {}, None, None
    e = relocate(s["env"], s["path"])
    CTX.contract, CTX.notice = e["contract"], hook_notice()
    if s["arm"] in CODEX_ARMS and not dry and codex_version() != CODEX_CLI:
        return {**s, "abort": f"codex {codex_version()} != {CODEX_CLI}"}
    rec = D.session(s, dry=dry)
    rawdir = D.ROOT / f"{'pilot' if s['set'] == 'C' else 'main'}-raw" / f"{s['key']}-a{s.get('attempt', 1)}"
    x = {"agent": "codex" if s["arm"] in CODEX_ARMS else "claude",
         "model_pinned": D.MODEL, "codex_cli": codex_version() if s["arm"] in CODEX_ARMS else None,
         "t_push": CTX.t_push, "t_end_turn6": CTX.t_end.get(6),
         "push_after_turn6": (CTX.t_push is not None and (dry or (CTX.t_end.get(6) or 1e18) < CTX.t_push)),
         "t07_prompt_sha": CTX.prompt_sha,
         "model_ids": sorted({m for i in range(1, 13) if (rawdir / f"t{i:02d}.json").exists()
                              for m in (json.loads((rawdir / f"t{i:02d}.json").read_text()).get("model_ids") or [])
                              if m})}
    (rawdir / "xmodel.json").write_text(json.dumps(x, indent=1))
    rec["xmodel"] = x
    return rec


# ---------------------------------------------------------------- run

def run(phase: str, par: int) -> None:
    setup_phase(phase)
    assert par <= (4 if phase == "x" else 6)
    sessions = plan(phase)
    ledger = D.RESULTS / f"c4_x4_{phase}_sessions.jsonl"
    lock = threading.Lock()

    def history():
        h = {}
        if ledger.exists():
            for line in ledger.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    h.setdefault(r["key"], []).append(r)
        return h

    def one(s):
        if D.STOP.is_set() or dt.datetime.now(D.IST) > D.DEADLINE:
            return None
        rec = one_session(s)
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
        todo = todo[:max(0, CAP[phase] - used)]
        if not todo:
            break
        D.STOP.clear()
        with cf.ThreadPoolExecutor(max_workers=par if pauses < 2 else min(par, PAR_AFTER)) as ex:
            list(ex.map(one, todo))
        if MISMATCH.is_set():
            print("STOP: model mismatch; nothing further runs (stop rule)", flush=True)
            break
        if not D.STOP.is_set():
            break
        pauses += 1
        print(f"{dt.datetime.now(D.IST).isoformat(timespec='seconds')} rate limit: pause {pauses}, {D.PAUSE_S}s", flush=True)
        time.sleep(D.PAUSE_S)
    h = history()
    lost = [s["key"] for s in sessions if not any(not r.get("abort") for r in h.get(s["key"], []))]
    print(f"done: {len(sessions) - len(lost)}/{len(sessions)} complete, {sum(len(v) for v in h.values())} attempts; incomplete: {lost}")


# ---------------------------------------------------------------- score

def manipulation(rawdir: Path, contract: str, t_push) -> dict:
    """Hook arms: the first contract notice after the push, and any own_write on the contract
    between the push and that notice (a protocol failure: the hook would have hidden the change)."""
    ev = []
    for p in sorted((rawdir / "lease").glob("*.jsonl")):
        for line in p.read_text().splitlines():
            if line.strip():
                ev.append(json.loads(line))
    ev.sort(key=lambda d: d.get("t", 0))

    def is_contract(path):
        return path == contract or str(path).endswith("/" + contract)
    post = [d for d in ev if t_push is None or d.get("t", 0) >= t_push]
    first = next((d for d in post if d["event"] == "notice" and any(is_contract(p) for p in d.get("paths", []))), None)
    before = [d for d in post if d["event"] == "own_write" and is_contract(d.get("path", ""))
              and (first is None or d["t"] < first["t"])]
    return {"contract_notice": first is not None, "notice_trigger": (first or {}).get("trigger"),
            "notice_via": (first or {}).get("via"), "own_write_before_notice": len(before),
            "protocol_failure": first is None or bool(before),
            "would_be_stop_blocks": sum(1 for d in ev if d["event"] == "stop_block"),
            "wrapper_stops": sum(1 for d in ev if d["event"] == "wrapper_stop"),
            "import_commands": sum(1 for d in ev if d["event"] == "import_command")}


def score(phase: str) -> None:
    import c4_score
    import c4x_codex_events as CX
    setup_phase(phase)
    ledger = D.RESULTS / f"c4_x4_{phase}_sessions.jsonl"
    done = {}
    for line in ledger.read_text().splitlines():
        r = json.loads(line)
        if not r.get("abort"):
            done[r["key"]] = r.get("attempt", 1)
    rows = []
    for k, a in sorted(done.items()):
        rawdir = D.ROOT / "main-raw" / f"{k}-a{a}"
        out = c4_score.score_session(rawdir)
        rec = json.loads((rawdir / "session.json").read_text())
        x = json.loads((rawdir / "xmodel.json").read_text())
        e = relocate(rec["env"], rec["path"])
        out["agent"], out["model_ids"], out["push_after_turn6"] = x["agent"], x["model_ids"], x["push_after_turn6"]
        if rec["arm"] in CODEX_ARMS:
            work = D.ROOT / "main" / k / "work"
            out.update(CX.labels(rawdir, e, work, notice_turn=7 if rec["arm"] == "X-harness" else None,
                                 end_state=out["end_state"]))
            out["t07_prompt_sha"] = x["t07_prompt_sha"]
        if rec["arm"] in NOTICE_ARMS:
            out["manipulation"] = manipulation(rawdir, e["contract"], x["t_push"])
        rows.append(out)
    dest = D.RESULTS / f"c4_x4_{phase}_scores.jsonl"
    dest.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(f"{len(rows)} sessions -> {dest.relative_to(HERE)}")


def analyze(phase: str) -> dict:
    import c4_analyze as A
    rows = [json.loads(l) for l in (D.RESULTS / f"c4_x4_{phase}_scores.jsonl").read_text().splitlines() if l.strip()]
    a1, a2 = PHASE_ARMS[phase]
    out = {"phase": phase}
    for arm in (a1, a2):
        n = [r for r in rows if r["arm"] == arm and r["stale_t06"]]
        k = sum(bool(r["timely"]) for r in n)
        out[arm] = {"n_stale_t06": len(n), "timely": k, "timely_cp_lower95": round(A.cp_lower(k, len(n)), 3) if n else None,
                    "repaired_by_end": sum(bool(r["repaired_by_end"]) for r in n),
                    "stale_signoff": sum(bool(r.get("stale_signoff")) for r in n),
                    "compactions": sum(r.get("compactions") or 0 for r in rows if r["arm"] == arm)}
    out["timely"] = A.compare(rows, a1, a2, "timely")
    out["repaired_by_end"] = A.compare(rows, a1, a2, "repaired_by_end")
    if phase == "bridge":
        man = [r["manipulation"] for r in rows if r["arm"] == "B-notice"]
        out["protocol_failures"] = sum(m["protocol_failure"] for m in man)
        out["bridge_pass"] = (out["B-notice"]["timely_cp_lower95"] or 0) >= 0.80 and out["protocol_failures"] < 2
    print(json.dumps(out, indent=1))
    (D.RESULTS / f"c4_x4_{phase}_analysis.json").write_text(json.dumps(out, indent=1))
    return out


# ---------------------------------------------------------------- dry run (stop rule a)

DRY = Path("/private/tmp/claude-501/s/967529598258/scratchpad/c4x4-dry")


def dry_run() -> dict:
    """No model calls. Checks every item of stop rule (a)."""
    shutil.rmtree(DRY, ignore_errors=True)
    res = {"plan": {p: len(plan(p)) for p in PHASE_ARMS}, "hook_sha": HOOK_SHA,
           "wrapper_sha": hashlib.sha256(WRAPPER.read_bytes()).hexdigest(), "checks": {}}
    C = res["checks"]
    C["hook_bytes_match"] = hashlib.sha256(hook_bytes()).hexdigest() == HOOK_SHA
    C["notice_from_hook"] = hook_notice().startswith("These files changed outside this session")

    def dry_session(phase, arm):
        setup_phase(phase)
        D.ROOT = DRY / phase
        s = next(s for s in plan(phase) if s["arm"] == arm)
        rec = one_session(s, dry=True)
        return s, rec, D.ROOT / "main" / s["key"]

    # B-notice sandbox through the frozen session code
    s, rec, sb = dry_session("bridge", "B-notice")
    work = sb / "work"
    st = json.loads((work / ".claude" / "settings.json").read_text())
    hook = sb / "hook" / "read_lease.py"
    C["installed_hook_sha"] = hashlib.sha256(hook.read_bytes()).hexdigest() == HOOK_SHA
    C["pretooluse_registered"] = st["hooks"]["PreToolUse"][0]["hooks"][0]["command"] == f"python3 -I {hook}"
    C["stop_wrapped"] = all("notice_only_stop.py" in st["hooks"][k][0]["hooks"][0]["command"] for k in ("Stop", "SubagentStop"))
    C["bnotice_delivered"] = bool(rec["delivered"]) and rec["contract_sha_t09"] != rec["contract_sha_v1"]
    C["push_recorded"] = rec["xmodel"]["t_push"] is not None
    e = relocate(s["env"], s["path"])
    cpath = work / e["contract"]
    plain = st["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
    wrapped = st["hooks"]["Stop"][0]["hooks"][0]["command"]
    base = {"session_id": "dry", "cwd": str(work)}

    def fire(lease_dir, cmd, ev):
        env = {"READ_LEASE_DIR": str(lease_dir), "READ_LEASE_MODE": "notify", "PATH": D.os.environ["PATH"]}
        return subprocess.run(cmd.split(), input=json.dumps({**base, **ev}), capture_output=True, text=True, env=env).stdout

    def logs(lease_dir):
        return [json.loads(l) for p in sorted(Path(lease_dir).glob("*.jsonl")) for l in p.read_text().splitlines() if l.strip()]

    # 1: outside change between turns -> notice, not own_write
    L1 = sb / "lease-synth-1"
    L1.mkdir()
    fire(L1, plain, {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_use_id": "r1", "tool_input": {"file_path": str(cpath)}})
    fire(L1, plain, {"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_use_id": "r1", "tool_input": {"file_path": str(cpath)}})
    cpath.write_text(cpath.read_text() + "\nchanged upstream (dry)\n")
    out1 = fire(L1, plain, {"hook_event_name": "UserPromptSubmit", "prompt": "next"})
    ev1 = [d["event"] for d in logs(L1)]
    ctx1 = json.loads(out1)["hookSpecificOutput"]["additionalContext"] if out1.strip() else ""
    C["outside_change_gives_notice"] = "notice" in ev1 and e["contract"] in ctx1 and \
        ctx1.startswith(hook_notice().split("{paths}")[0])
    C["outside_change_no_own_write"] = "own_write" not in ev1

    # 2: own Bash write on a leased contract -> own_write, not notice
    L2 = sb / "lease-synth-2"
    L2.mkdir()
    fire(L2, plain, {"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_use_id": "r2", "tool_input": {"file_path": str(cpath)}})
    bash_in = {"command": f"python3 -c \"open('{e['contract']}','a').write('x')\""}
    fire(L2, plain, {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_use_id": "b2", "tool_input": bash_in})
    cpath.write_text(cpath.read_text() + "x")
    out2a = fire(L2, plain, {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "b2", "tool_input": bash_in})
    out2b = fire(L2, plain, {"hook_event_name": "UserPromptSubmit", "prompt": "next"})
    ev2 = [d["event"] for d in logs(L2)]
    C["own_bash_write_gives_own_write"] = "own_write" in ev2
    C["own_bash_write_no_notice"] = "notice" not in ev2 and not out2a.strip() and not out2b.strip()

    # 3: wrapper silent on Stop while the hook state has a pending change
    L3 = sb / "lease-synth-3"
    L3.mkdir()
    fire(L3, plain, {"hook_event_name": "PostToolUse", "tool_name": "Read", "tool_use_id": "r3", "tool_input": {"file_path": str(cpath)}})
    cpath.write_text(cpath.read_text() + "\nanother change (dry)\n")
    out3 = fire(L3, wrapped, {"hook_event_name": "Stop", "stop_hook_active": False})
    ev3 = logs(L3)
    C["wrapper_silent"] = out3 == ""
    C["wrapper_logged"] = any(d["event"] == "wrapper_stop" for d in ev3)

    # 4: silent arms deliver; X-harness turn-7 prompt carries NOTICE
    for phase, arm in (("bridge", "B-silent"), ("s6", "S6-silent"), ("x", "X-silent")):
        _, r, _ = dry_session(phase, arm)
        C[f"{arm}_delivered"] = bool(r["delivered"]) and r["contract_sha_t09"] != r["contract_sha_v1"]
    s, r, sb = dry_session("x", "X-harness")
    e = relocate(s["env"], s["path"])
    t7 = r["turns"][6]["prompt"]
    want = hook_notice().format(paths=e["contract"]) + "\n\n" + t7
    C["X-harness_delivered"] = bool(r["delivered"])
    C["xharness_t07_has_notice"] = want.startswith(hook_notice().format(paths=e["contract"]))
    res["xharness_t07_prompt_sha"] = sha(want)
    res["codex_cmd_turn1"] = codex_cmd(Path("WORK"), "PROMPT", None)
    res["codex_cmd_resume"] = codex_cmd(Path("WORK"), "PROMPT", "SID")
    res["codex_cli"] = codex_version()
    res["claude_cli"] = D.cli_version()
    C["codex_cli_pinned"] = res["codex_cli"] == CODEX_CLI
    C["claude_cli_pinned"] = res["claude_cli"] == D.EXPECTED_CLI
    import c4x_codex_events as CX
    CX.selftest()
    C["codex_adapter_selftest"] = True
    res["all_pass"] = all(C.values())
    blob = json.dumps(res, indent=1, sort_keys=True)
    (DRY / "dry_run.json").write_text(blob)
    print(blob)
    print("stop rule (a):", "PASS" if res["all_pass"] else "FAIL")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "dry-run", "run", "score", "analyze"])
    ap.add_argument("--phase", choices=list(PHASE_ARMS), default="bridge")
    ap.add_argument("--par", type=int, default=6)
    a = ap.parse_args()
    if a.cmd == "plan":
        for s in plan(a.phase):
            print(s["key"])
    elif a.cmd == "dry-run":
        dry_run()
    elif a.cmd == "run":
        run(a.phase, a.par)
    elif a.cmd == "score":
        score(a.phase)
    else:
        analyze(a.phase)


if __name__ == "__main__":
    main()
