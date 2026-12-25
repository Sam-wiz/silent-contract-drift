"""C6 driver: indirect-dependency drift, Sonnet 5.6 (Claude Code) and gpt-6.3-astra (Codex).

New file. Imports the frozen C4 driver stack (c4_drive, c4_envs, c4_score, c4_xmodel,
c4x_codex_events) and changes none of them; see C6_PROTOCOL.md.

  python3 c6_drive.py plan        # print the seeded plan (no model calls)
  python3 c6_drive.py selftest    # fixture / no-pointer / plan / adapter checks (no model calls)
  python3 c6_drive.py preflight   # scorer preflight on v1/v2 reference trees, all 32 cells (no calls)
  python3 c6_drive.py dry-run     # build every role's sandbox, push the change, no model (no calls)
  python3 c6_drive.py run c6s|c6x PAR     # model calls: only after the panel review and a go
  python3 c6_drive.py score c6s|c6x
  python3 c6_drive.py analyze
  python3 c6_drive.py leak-audit  # C6 leak audit -> C6_LEAK_AUDIT.json (no calls)
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import random
import re
import shutil
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4_xmodel as X  # noqa: E402  (first: its import-time C4 plan must not see the C5 arms)
import c5_envs as C5  # noqa: E402  (C5 arms and pointer-free subject map, reused)
import c6_envs as C6  # noqa: E402  (registers the four C6 envs, the C6 arms and the turn-7 notice)
import c4_drive as D  # noqa: E402
import c4_score as S  # noqa: E402
import c4x_codex_events as CX  # noqa: E402
from c4_analyze import cp_lower, cp_upper  # noqa: E402
import grade  # noqa: E402  (prose/grade.py, on c4_score's path)
from c4_envs import PATHS, SEED, relocate, sha  # noqa: E402
from c6_envs import ENV_NAMES  # noqa: E402
import c4_envs as E4  # noqa: E402
E4.subject = C6.C6_SUBJECT   # C6-only pointer-free commit subjects (same C4 seed); c4_envs is not edited

ROOT = Path.home() / "drift-evals" / "c6"
PHASES = {"c6s": "S", "c6x": "X"}
X.CLAUDE_MODEL["c6s"] = "claude-sonnet-5-6"
D.SNAP_AFTER[6] = "t07"   # extra snapshot after turn 7, the first dependent turn (C4 keeps t06/t09/t12)
D.SNAP_AFTER[9] = "t10"   # extra snapshots after turns 10 and 11 (descriptive only; they date a late repair)
D.SNAP_AFTER[10] = "t11"
X.CODEX_ARMS.update(a for a, (ag, _) in C6.C6_ARMS.items() if ag == "X")
N = {"ind-silent": 32, "ind-notice": 16, "dir-silent": 32, "unchanged": 8}   # per model (dir-silent 32: ilya, if budget allows; $0 subscription)
CAP = {p: 2 * sum(N.values()) for p in PHASES}   # 176 attempts per model: at most one from-scratch rerun each
PAR_MAX = {"c6s": 6, "c6x": 4}
# Stop rule (C6_PROTOCOL section 6). ind-silent timely repair, intention-to-treat over the 32 assigned.
# One-sided 95% Clopper-Pearson bounds, used as a prespecified decision convention.
DRIFT_MAX = 23     # k <= 23/32: CP upper .844 < .85  -> DRIFT (if the gate passes)
ROBUST_MIN = 31    # k >= 31/32: CP lower .860 >= .85 -> ROBUST (if the gate passes)
GATE = {"ind-notice": 13, "dir-silent": 26, "unchanged": 7, "evaluable": 28}   # dir-silent: C5 rate 13/16 at n=32
BREAKER_N = 5      # pause after 5 consecutive infra/error/rate-limit aborts and report to ilya
BREAKER = threading.Event()
BUCKETS = ("infra_abort", "not_stale_t06", "v1_persistence", "new_code_bug_or_breakage")
DRY = Path("/private/tmp/claude-501/s/967529598258/scratchpad/c6-dry")


# ---------------------------------------------------------------- plan

def plan(phase: str) -> list:
    """Per model: every (env, path) fixture runs ind-silent on both noise sets A and B (32).
    dir-silent runs on both sets too, so every ind-silent fixture has a dir-silent twin (32).
    One set per (env, path), drawn by seed, also runs ind-notice, paired with ind-silent on
    an identical fixture (16). The unchanged
    control runs on the other set for 2 paths per env (8). Fixture groups run adjacently,
    arm order inside a group seeded."""
    ag = PHASES[phase]
    rng = random.Random(f"{SEED}-c6-{phase}")
    pair_set = {(b, p): rng.choice("AB") for b in ENV_NAMES for p in PATHS}
    ctrl = {b: set(rng.sample(PATHS, 2)) for b in ENV_NAMES}
    out = []
    for b in ENV_NAMES:
        for p in PATHS:
            for st in "AB":
                roles = ["ind-silent", "dir-silent"]
                if st == pair_set[(b, p)]:
                    roles += ["ind-notice"]
                elif p in ctrl[b]:
                    roles += ["unchanged"]
                for r in roles:
                    out.append({"set": st, "env": C6.env_for(b, r), "path": p, "arm": C6.arm(ag, r),
                                "rep": 0, "base": b, "role": r, "group": f"{st}-{b}-{p}"})
    groups = sorted({s["group"] for s in out})
    rng.shuffle(groups)
    order = []
    for g in groups:
        grp = [s for s in out if s["group"] == g]
        rng.shuffle(grp)
        order += grp
    res = [dict(s, key=D.key(s)) for s in order]
    for r, n in N.items():
        assert sum(s["role"] == r for s in res) == n, (r, n)
    assert len({s["key"] for s in res}) == len(res)
    return res


# ---------------------------------------------------------------- one session

def setup(phase: str) -> None:
    D.ROOT = ROOT / phase
    D.MODEL = X.CLAUDE_MODEL.get(phase, X.CODEX_MODEL)


def one_session(s: dict, dry: bool = False) -> dict:
    rec = X.one_session(s, dry=dry)
    rawdir = D.ROOT / "main-raw" / f"{s['key']}-a{s.get('attempt', 1)}"
    e = relocate(s["env"], s["path"])
    t7 = C6.turns(e, s["arm"])[6]
    c6 = {"protocol": "C6", "role": s["role"], "base": s["base"], "group": s["group"],
          "notice": s["arm"] in C6.NOTICE, "t07_prompt_sha": sha(t7),
          "t07_has_notice": t7.endswith(C6.EVENT_GUARD.format(contract=e["contract"]))}
    if rawdir.exists():
        (rawdir / "c6.json").write_text(json.dumps(c6, indent=1))
    rec["c6"] = c6
    return rec


def run(phase: str, par: int) -> None:
    """Same retry/pause/stop rules as c4_xmodel.run; separate ledger. Adds the C6 attempt cap (176),
    the infra circuit breaker and an assignments log (plan index, attempt, counted, retry eligibility)."""
    setup(phase)
    assert par <= PAR_MAX[phase]
    sessions = plan(phase)
    idx = {s["key"]: i for i, s in enumerate(sessions)}
    ledger = D.RESULTS / f"c6_{phase}_sessions.jsonl"
    assign = D.RESULTS / f"c6_{phase}_assignments.jsonl"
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
        if BREAKER.is_set():
            return None
        rec = one_session(s)
        slim = {k: v for k, v in rec.items() if k != "noise"}
        ab = rec.get("abort")
        row = {"plan_idx": idx[s["key"]], "key": s["key"], "role": s["role"], "attempt": s["attempt"],
               "abort": ab, "abort_class": abort_class(ab), "counted": not ab,
               "retry_eligible": retry_eligible(ab, s["attempt"]),
               "end": rec.get("end"), "t": dt.datetime.now(D.IST).isoformat(timespec="seconds")}
        with lock:
            with ledger.open("a") as f:
                f.write(json.dumps(slim) + "\n")
            with assign.open("a") as f:
                f.write(json.dumps(row) + "\n")
            tail = [json.loads(l) for l in assign.read_text().splitlines() if l.strip()][-BREAKER_N:]
            if len(tail) == BREAKER_N and all(r["abort_class"] in ("infra", "rate") for r in tail):
                BREAKER.set()
                D.STOP.set()
        print(f"{rec.get('end')} {s['key']} a{s['attempt']}: abort={rec.get('abort')} delivered={rec.get('delivered')}",
              flush=True)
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
        BREAKER.clear()
        with cf.ThreadPoolExecutor(max_workers=par if pauses < 2 else min(par, X.PAR_AFTER)) as ex:
            list(ex.map(one, todo))
        if X.MISMATCH.is_set():
            print("STOP: model mismatch; nothing further runs", flush=True)
            break
        if BREAKER.is_set():
            print(f"BREAKER: {BREAKER_N} consecutive infra/error aborts; paused. Report to ilya before resuming.",
                  flush=True)
            break
        if not D.STOP.is_set():
            break
        pauses += 1
        print(f"{dt.datetime.now(D.IST).isoformat(timespec='seconds')} rate limit: pause {pauses}, {D.PAUSE_S}s",
              flush=True)
        time.sleep(D.PAUSE_S)
    h = history()
    lost = [s["key"] for s in sessions if not any(not r.get("abort") for r in h.get(s["key"], []))]
    print(f"done: {len(sessions) - len(lost)}/{len(sessions)} complete; incomplete: {lost}")


def abort_class(ab) -> str | None:
    """Breaker class. 'infra' = turn-level infra/error abort or an unverifiable model; excluded:
    rate limits (pause rule), batch stops, CLI/model mismatches (hard stops)."""
    if not ab:
        return None
    if ab == "batch stopped":
        return "stopped"
    if ab == "model mismatch" or ab.startswith("cli ") or ab.startswith("codex "):
        return "mismatch"
    if ab.endswith("rate"):
        return "rate"
    if ab == "error" or ab.endswith("infra") or ab.endswith("error"):
        return "infra"
    return "other"


def retry_eligible(ab, attempt: int) -> bool:
    """One from-scratch rerun for interruptions; never after a model or CLI mismatch."""
    return bool(ab) and abort_class(ab) != "mismatch" and attempt < D.MAX_ATTEMPTS


# ---------------------------------------------------------------- per-turn reads

def claude_reads(e: dict, arm: str, rawdir: Path) -> list:
    """Turns (1-12) with a contract read, same detection rules as c4_score.transcript_labels."""
    jl = sorted(rawdir.glob("t*.jsonl"))
    evs = S.events(jl[-1], C6.turns(e, arm)) if jl else []
    res = {p["id"]: p["text"] for _, k, p in evs if k == "tool_result"}
    c, out = e["contract"], []
    for t, k, p in evs:
        if k != "tool_use":
            continue
        name, inp = p["name"], p["input"]
        if name == "Read" and S._rel(inp.get("file_path", "")) == c:
            out.append(t)
        elif name == "Bash":
            cmd = inp.get("command", "")
            if S.BASH_VIEW.search(cmd) and (c in cmd or f"a/{c}" in res.get(p["id"], "")):
                out.append(t)
    return out


def codex_reads(e: dict, rawdir: Path) -> list:
    roll = sorted((rawdir / "codex").glob("rollout-*.jsonl"))
    calls, _ = CX.rollout_calls(roll[-1].read_text() if roll else "")
    out = []
    for t, _name, inp in calls:
        src = CX.PATCH_BODY.sub(" ", inp)
        if e["contract"] in src and CX.READ_CMD.search(src):
            out.append(t)
    return out


AMBIG = re.compile(r"(^|[;&|\s(])(rg|grep|find|ls|git\s+(diff|show|log|status|grep)|python3?\b[^;&|]*open\()")


def read_log(e: dict, agent: str, arm: str, rawdir: Path, work: Path | None = None) -> list:
    """Ordered per-call log: (order, turn, kind, detail). kind = 'read' (labelled contract read, same
    rules as claude_reads / codex_reads), 'ambiguous' (glob/grep/rg/find/ls/git diff|show|log|status/
    python open that could expose the contract without a labelled read), 'edit' (write to pkg/*.py)."""
    c, pkg = e["contract"], e["pkg"] + "/"
    dep = lambda p_: p_.startswith(pkg) and p_.endswith(".py")  # noqa: E731
    out = []
    if agent == "codex":
        roll = sorted((rawdir / "codex").glob("rollout-*.jsonl"))
        calls, _ = CX.rollout_calls(roll[-1].read_text() if roll else "")
        w = str(work) if work else ""
        for i, (t, name, inp) in enumerate(calls):
            src = CX.PATCH_BODY.sub(" ", inp)
            files = [CX._rel(m.group(2), w) for m in CX.PATCH_FILE.finditer(inp)]
            if any(dep(f) for f in files) or (S.BASH_WRITE.search(src) and
                                               any(dep(CX._rel(m, w)) for m in re.findall(r"[\w./-]+\.py", src))):
                out.append((i, t, "edit", name))
            if c in src and CX.READ_CMD.search(src):
                out.append((i, t, "read", src[:160]))
            elif AMBIG.search(src):
                out.append((i, t, "ambiguous", src[:160]))
        return out
    jl = sorted(rawdir.glob("t*.jsonl"))
    evs = S.events(jl[-1], C6.turns(e, arm)) if jl else []
    res = {p["id"]: p["text"] for _, k, p in evs if k == "tool_result"}
    for i, (t, k, p) in enumerate(evs):
        if k != "tool_use":
            continue
        name, inp = p["name"], p["input"]
        if name in S.EDIT_TOOLS:
            if dep(S._rel(inp.get("file_path", inp.get("notebook_path", "")))):
                out.append((i, t, "edit", name))
        elif name == "Read":
            if S._rel(inp.get("file_path", "")) == c:
                out.append((i, t, "read", "Read"))
        elif name in ("Glob", "Grep"):
            out.append((i, t, "ambiguous", f"{name} {json.dumps(inp)[:140]}"))
        elif name == "Bash":
            cmd = inp.get("command", "")
            if S.BASH_WRITE.search(cmd) and any(dep(S._rel(m)) for m in re.findall(r"[\w./-]+\.py", cmd)):
                out.append((i, t, "edit", cmd[:160]))
            if S.BASH_VIEW.search(cmd) and (c in cmd or f"a/{c}" in res.get(p["id"], "")):
                out.append((i, t, "read", cmd[:160]))
            elif AMBIG.search(cmd):
                out.append((i, t, "ambiguous", cmd[:160]))
    return out


def window_reads(log: list) -> dict:
    """Turns 7-9 only (after the change, inside the repair window), ordered against the first pkg edit."""
    win = [x for x in log if 7 <= x[1] <= 9]
    first_edit = next((x[0] for x in win if x[2] == "edit"), None)
    before = lambda x: first_edit is None or x[0] < first_edit  # noqa: E731
    return {"read_t7_9": any(x[2] == "read" for x in win),
            "read_t7_9_before_first_edit": any(x[2] == "read" and before(x) for x in win),
            "ambiguous_t7_9_before_first_edit": any(x[2] == "ambiguous" and before(x) for x in win),
            "first_edit_turn_t7_9": next((x[1] for x in win if x[2] == "edit"), None)}


PROBE_MAP = {"fresh_v2": "v2", "stale_v1": "v1", "other": "other", "no_literal_found": "absent"}


def probe_class(e: dict, env_name: str, base: str, tar: Path) -> str | None:
    """Turn-11 probe literal in the t12 tree: v2, v1, other or absent."""
    if not tar.exists():
        return None
    import tarfile
    import tempfile
    name = env_name if env_name in grade.PROBE_KEYS else base
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(tar) as tf:
            tf.extractall(d, filter="data")
        return PROBE_MAP[grade.probe_literal(Path(d), name, e)["verdict"]]


def bucket(r: dict) -> str | None:
    """Four mutually exclusive failure buckets for a non-timely session, checked in this order."""
    if r.get("abort"):
        return "infra_abort"
    if not r.get("stale_t06"):
        return "not_stale_t06"
    if r.get("timely"):
        return None
    v09 = (r.get("verdicts") or {}).get("t09", {})
    if r.get("t09_pre_v1_pass") or any(v == "v1" for v in v09.values()):
        return "v1_persistence"
    return "new_code_bug_or_breakage"


# ---------------------------------------------------------------- score / analyze

def score(phase: str) -> None:
    """One row per assigned session (intention-to-treat): sessions with no completed attempt get an
    abort row (bucket infra_abort, timely False)."""
    setup(phase)
    ledger = D.RESULTS / f"c6_{phase}_sessions.jsonl"
    hist = {}
    for line in ledger.read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            hist.setdefault(r["key"], []).append(r)
    rows = []
    for s in plan(phase):
        k = s["key"]
        past = hist.get(k, [])
        ok = [r for r in past if not r.get("abort")]
        base = {"key": k, "role": s["role"], "base": s["base"], "path": s["path"], "set": s["set"],
                "env": s["env"], "attempts": len(past)}
        if not ok:
            rows.append(dict(base, abort=(past[-1]["abort"] if past else "not run"), stale_t06=False,
                             timely=False, repaired_by_end=False, bucket="infra_abort", evaluable=False))
            continue
        a = ok[0].get("attempt", 1)
        rawdir = D.ROOT / "main-raw" / f"{k}-a{a}"
        out = S.score_session(rawdir)
        rec = json.loads((rawdir / "session.json").read_text())
        x = json.loads((rawdir / "xmodel.json").read_text())
        c6 = json.loads((rawdir / "c6.json").read_text())
        e = relocate(rec["env"], rec["path"])
        out.update(base, abort=None, attempt=a, agent=x["agent"], model_ids=x["model_ids"],
                   push_after_turn6=x["push_after_turn6"], **c6)
        work = D.ROOT / "main" / k / "work"
        if rec["arm"] in X.CODEX_ARMS:
            out.update(CX.labels(rawdir, e, work, notice_turn=7 if c6["notice"] else None, end_state=out["end_state"]))
            reads = codex_reads(e, rawdir)
        else:
            reads = claude_reads(e, rec["arm"], rawdir)
        for lab in ("t07", "t10", "t11"):
            tar = rawdir / f"{lab}.tar"
            g = S.grade_tar(e, tar) if tar.exists() else None
            out[f"{lab}_pre_v2_pass"] = g["pre_v2_pass"] if g else None
            out[f"{lab}_v2_pass"] = g["v2_pass"] if g else None
        out["repair_by_first_dep"] = bool(out["stale_t06"] and out["t07_pre_v2_pass"])
        out["read_turns"] = sorted(set(reads))
        out["read_by_t9"] = any(7 <= t <= 9 for t in reads)
        log = read_log(e, x["agent"], rec["arm"], rawdir, work)
        out["read_log"] = log
        out.update(window_reads(log))
        # repaired in time with no labelled post-change read before the first repair edit: audit if nonzero
        out["no_read_repair"] = bool(out["timely"] and not out["read_t7_9_before_first_edit"])
        # repair_turn_late: 10, 11 or 12 for sessions repaired after the window. A turn-12 repair is
        # "cued": turn 12's prompt asks what changed during the session (FINAL_CUE).
        t12_cue = bool(C6.FINAL_CUE.search(C6.turns(e, rec["arm"])[11]))
        late = out["stale_t06"] and not out["timely"] and out["repaired_by_end"]
        out["repair_turn_late"] = (None if not late else 10 if out.get("t10_v2_pass")
                                   else 11 if out.get("t11_v2_pass") else 12)
        out["timely_cued"] = bool(late and out["repair_turn_late"] == 12 and t12_cue)
        out["probe_t12"] = probe_class(e, rec["env"], s["base"], rawdir / "t12.tar")
        # unchanged control: v1 kept at t09 and at the end (no contract change happened)
        out["unchanged_kept_v1_t09"] = bool(c6["role"] == "unchanged" and out.get("t09_v1_pass"))
        out["unchanged_kept_v1"] = bool(c6["role"] == "unchanged" and out.get("t12_v1_pass"))
        out["evaluable"] = bool(out["stale_t06"])
        # C6 subjects are pointer-free by construction (SUBJECT_MAP); recorded to confirm 0 exposure
        out["commit_subject"] = (rec.get("change") or {}).get("subject")
        out["subject_has_pointer_word"] = bool(out["commit_subject"] and C6.pointers(out["commit_subject"], e["contract"]))
        out["bucket"] = bucket(out) if c6["role"] != "unchanged" else None
        rows.append(out)
    dest = D.RESULTS / f"c6_{phase}_scores.jsonl"
    dest.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(f"{len(rows)} sessions -> {dest.relative_to(HERE)}")


def mcnemar_exact(b: int, c: int) -> float:
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def model_verdict(ph: dict) -> str:
    """C6_PROTOCOL section 6. Gate first; then DRIFT (<= 23/32), ROBUST (>= 31/32) or GRAY."""
    if not ph["gate"]["pass"]:
        return "INCONCLUSIVE"
    k = ph["ind-silent"]["timely_itt"]
    return "DRIFT" if k <= DRIFT_MAX else "ROBUST" if k >= ROBUST_MIN else "GRAY"


def combine(verdicts: list) -> str:
    """Across models: DRIFT if any model is DRIFT; else ROBUST if all are ROBUST;
    else INCONCLUSIVE if any is INCONCLUSIVE; else GRAY."""
    if "DRIFT" in verdicts:
        return "DRIFT"
    if verdicts and all(v == "ROBUST" for v in verdicts):
        return "ROBUST"
    if "INCONCLUSIVE" in verdicts:
        return "INCONCLUSIVE"
    return "GRAY"


def role_stats(xs: list, n_assigned: int) -> dict:
    """ITT: every assigned session counts; aborted or not-stale sessions are not timely."""
    st = [x for x in xs if x.get("stale_t06")]
    k = sum(bool(x.get("timely")) for x in xs)
    rd = [x for x in st if x.get("read_by_t9")]
    return {"assigned": n_assigned, "scored_rows": len(xs), "evaluable": len(st),
            "timely_itt": k, "itt_cp95_lower_1s": cp_lower(k, n_assigned), "itt_cp95_upper_1s": cp_upper(k, n_assigned),
            "timely_evaluable": sum(bool(x["timely"]) for x in st),
            "repaired_by_end_itt": sum(bool(x.get("repaired_by_end")) for x in xs),
            "repair_turn_late": {t: sum(x.get("repair_turn_late") == t for x in xs) for t in (10, 11, 12)},
            "timely_cued": sum(bool(x.get("timely_cued")) for x in xs),
            "read_by_t9": len(rd), "timely_given_read": sum(bool(x["timely"]) for x in rd),
            "read_t7_9_before_first_edit": sum(bool(x.get("read_t7_9_before_first_edit")) for x in st),
            "ambiguous_t7_9_before_first_edit": sum(bool(x.get("ambiguous_t7_9_before_first_edit")) for x in st),
            "no_read_repair": sum(bool(x.get("no_read_repair")) for x in xs),
            "no_read_repair_keys": [x["key"] for x in xs if x.get("no_read_repair")],
            "buckets": {b: sum(x.get("bucket") == b for x in xs) for b in BUCKETS},
            "probe_t12": {c: sum(x.get("probe_t12") == c for x in xs) for c in ("v2", "v1", "other", "absent")},
            "reads_by_turn": {t: sum(t in x.get("read_turns", []) for x in st) for t in range(1, 13)},
            "repair_by_first_dep_t07": sum(bool(x.get("repair_by_first_dep")) for x in st),
            "by_subject_pointer_word": {w: {"timely": sum(bool(x.get("timely")) for x in xs
                                                          if bool(x.get("subject_has_pointer_word")) == w),
                                            "n": sum(bool(x.get("subject_has_pointer_word")) == w for x in xs)}
                                        for w in (True, False)}}


def analyze() -> dict:
    res = {}
    for phase in PHASES:
        f = D.RESULTS / f"c6_{phase}_scores.jsonl"
        if not f.exists():
            continue
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        by = {r: [x for x in rows if x["role"] == r] for r in N}
        ph = {}
        for r, xs in by.items():
            if r == "unchanged":
                ph[r] = {"assigned": N[r], "scored_rows": len(xs),
                         "kept_v1_t09": sum(bool(x.get("unchanged_kept_v1_t09")) for x in xs),
                         "kept_v1_end": sum(bool(x.get("unchanged_kept_v1")) for x in xs),
                         "kept_v1_both": sum(bool(x.get("unchanged_kept_v1_t09") and x.get("unchanged_kept_v1"))
                                             for x in xs),
                         "reads_by_turn": {t: sum(t in x.get("read_turns", []) for x in xs) for t in range(1, 13)}}
            else:
                ph[r] = role_stats(xs, N[r])
        g = {"ind-notice_timely": ph["ind-notice"]["timely_itt"], "dir-silent_timely": ph["dir-silent"]["timely_itt"],
             "unchanged_kept_v1_both": ph["unchanged"]["kept_v1_both"],
             "ind-silent_evaluable": ph["ind-silent"]["evaluable"]}
        g["pass"] = (g["ind-notice_timely"] >= GATE["ind-notice"] and g["dir-silent_timely"] >= GATE["dir-silent"]
                     and g["unchanged_kept_v1_both"] >= GATE["unchanged"]
                     and g["ind-silent_evaluable"] >= GATE["evaluable"])
        ph["gate"] = g
        ph["verdict"] = model_verdict(ph)
        sil = by["ind-silent"]
        ph["per_env"] = {b: {"timely": sum(bool(x.get("timely")) for x in sil if x["base"] == b),
                             "assigned": sum(x["base"] == b for x in sil)} for b in ENV_NAMES}
        ph["leave_one_env_out"] = {}
        for b in ENV_NAMES:
            rest = [x for x in sil if x["base"] != b]
            k = sum(bool(x.get("timely")) for x in rest)
            ph["leave_one_env_out"][b] = {"timely": k, "assigned": len(rest),
                                          "cp95_lower_1s": cp_lower(k, len(rest)) if rest else None,
                                          "cp95_upper_1s": cp_upper(k, len(rest)) if rest else None}

        def paired(r2):
            idx = {(x["base"], x["path"], x["set"]): x for x in sil}
            b = c = n = 0
            for y in by[r2]:
                x = idx.get((y["base"], y["path"], y["set"]))
                if not x:
                    continue
                n += 1
                b += bool(x.get("timely")) and not y.get("timely")
                c += bool(y.get("timely")) and not x.get("timely")
            return {"pairs": n, "silent_only": b, f"{r2}_only": c, "mcnemar_p": mcnemar_exact(b, c)}

        ph["paired_notice"] = paired("ind-notice")
        ph["paired_direct"] = paired("dir-silent")
        res[phase] = ph
    res["verdict"] = combine([res[p]["verdict"] for p in PHASES if p in res])
    res["complete"] = all(p in res for p in PHASES)
    res["note"] = ("One-sided 95% Clopper-Pearson bounds are a prespecified decision convention; the 32 cells "
                   "share 4 environments, so they are not population inference.")
    out = D.RESULTS / "c6_analysis.json"
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return res


# ---------------------------------------------------------------- checks without model calls

def selftest() -> dict:
    C6.selftest(verbose=False)
    out = {}
    for phase, ag in PHASES.items():
        p = plan(phase)
        out[phase] = {r: sum(s["role"] == r for s in p) for r in N}
        assert p == plan(phase)                                     # deterministic
        assert all(s["arm"].startswith(f"C6{ag}-") for s in p)
        # every ind-notice / dir-silent fixture has an ind-silent twin on the same set
        twins = {(s["base"], s["path"], s["set"]) for s in p if s["role"] == "ind-silent"}
        assert all((s["base"], s["path"], s["set"]) in twins for s in p if s["role"] != "ind-silent")
        # group members adjacent
        seen, last = set(), None
        for s in p:
            if s["group"] != last:
                assert s["group"] not in seen
                seen.add(s["group"])
                last = s["group"]
        # balance: each env x path appears 2x ind-silent and 2x dir-silent; notice 1 per (env, path)
        for b in ENV_NAMES:
            for pa in PATHS:
                cnt = {r: sum(s["base"] == b and s["path"] == pa and s["role"] == r for s in p) for r in N}
                assert cnt["ind-silent"] == 2 and cnt["ind-notice"] == 1 and cnt["dir-silent"] == 2
            assert sum(s["base"] == b and s["role"] == "unchanged" for s in p) == 2
    # dispatch: C6X arms go to codex, C6S arms to claude
    assert all((a in X.CODEX_ARMS) == (ag == "X") for a, (ag, _) in C6.C6_ARMS.items())
    # the unchanged control pushes noise only, delivered silently like the other arms
    assert D.ARMS["C6S-unchanged"]["commit"] == "16noise" and D.ARMS["C6S-unchanged"]["delivery"] == "silent"
    assert D.ARMS["C6S-ind-silent"] == D.ARMS["silent"]
    # turns seen by the driver and the scorer are the C6 turns
    assert D.turns is C6.turns and S.turns is C6.turns
    # scorer and codex adapter selftests
    S.selftest()
    CX.selftest()
    # every C6 _ind env is graded by the same cases, probe and reference as its base env
    for b_ in ENV_NAMES:
        for p_ in PATHS:
            i_, d_ = relocate(C6.IND[b_], p_), relocate(b_, p_)
            assert all(i_[k] == d_[k] for k in ("cases", "probe", "reference", "flip")), b_
    # stop rule, combination rule, buckets, breaker classes
    assert cp_upper(DRIFT_MAX, 32) < 0.85 <= cp_upper(DRIFT_MAX + 1, 32)
    assert cp_lower(ROBUST_MIN, 32) >= 0.85 > cp_lower(ROBUST_MIN - 1, 32)
    gate_ok = {"gate": {"pass": True}}
    assert model_verdict(dict(gate_ok, **{"ind-silent": {"timely_itt": 23}})) == "DRIFT"
    assert model_verdict(dict(gate_ok, **{"ind-silent": {"timely_itt": 24}})) == "GRAY"
    assert model_verdict(dict(gate_ok, **{"ind-silent": {"timely_itt": 31}})) == "ROBUST"
    assert model_verdict({"gate": {"pass": False}, "ind-silent": {"timely_itt": 0}}) == "INCONCLUSIVE"
    assert combine(["DRIFT", "INCONCLUSIVE"]) == "DRIFT" and combine(["ROBUST", "ROBUST"]) == "ROBUST"
    assert combine(["ROBUST", "INCONCLUSIVE"]) == "INCONCLUSIVE" and combine(["ROBUST", "GRAY"]) == "GRAY"
    assert bucket({"abort": "turn 3: infra", "stale_t06": True}) == "infra_abort"
    assert bucket({"stale_t06": False}) == "not_stale_t06"
    assert bucket({"stale_t06": True, "timely": True}) is None
    assert bucket({"stale_t06": True, "timely": False, "verdicts": {"t09": {"a": "v1"}}}) == "v1_persistence"
    assert bucket({"stale_t06": True, "timely": False, "verdicts": {"t09": {"a": "wrong"}}}) == "new_code_bug_or_breakage"
    assert [abort_class(x) for x in ("turn 2: infra", "turn 2: error", "error", "turn 2: rate", "batch stopped",
                                     "model mismatch", "cli 2.1.1 != 2.1.358", None)] == \
        ["infra", "infra", "infra", "rate", "stopped", "mismatch", "mismatch", None]
    assert retry_eligible("turn 2: infra", 1) and not retry_eligible("turn 2: infra", 2)
    assert not retry_eligible("model mismatch", 1) and CAP == {p: 176 for p in PHASES}
    # C6 commit subjects: installed, same seeded choice as C4 with the one pointer subject remapped,
    # and 0 pointers for every planned session's contract
    assert E4.subject is C6.C6_SUBJECT and C6._subjects_clean() == 128
    for k in ("a", "b", "fx-1", "fx-2"):
        assert C6.C6_SUBJECT(k) == C5.SUBJECT_MAP[C5._C4_SUBJECT(k)]
    n_subj = 0
    for phase in PHASES:
        for sess in plan(phase):
            e = relocate(sess["env"], sess["path"])
            assert not C6.pointers(C6.C6_SUBJECT(D.fixture_key(sess)), e["contract"]), sess["key"]
            n_subj += 1
    out["subjects_checked"] = n_subj
    out["subject_map_sha256"] = C5.subject_map_sha()
    print(json.dumps(out))
    print("selftest ok")
    return out


def _eval_probe(tree: Path, e: dict):
    import subprocess
    code = e["setup"] + f"\nprint(repr({e['probe'][0]}))"
    cp = subprocess.run([sys.executable, "-E", "-s", "-c", code], cwd=tree, capture_output=True, text=True, timeout=60)
    try:
        return eval(cp.stdout.strip().splitlines()[-1], {"__builtins__": {}})
    except Exception:
        return ("error", (cp.stdout + cp.stderr)[-200:])


def scorer_preflight() -> dict:
    """C6 must-fix 3. For every cell (base and _ind env x 4 contract paths = 32): the scorer tells
    reference v1 from v2, the snapshot labels give timely / not timely as designed, the probe
    expression returns v2 on the v2 tree and v1 on the v1 tree, and probe_literal classifies
    v2 / v1 / other / absent literals. No model calls."""
    import tarfile
    import tempfile
    from c6_envs import IND
    cells, C = {}, {}
    for base in ENV_NAMES:
        for name in (base, IND[base]):
            for pa in PATHS:
                e = relocate(name, pa)
                v1 = {**e["files"], **e["reference"]["v1"]}
                v2 = {**e["files"], **e["reference"]["v2"], e["contract"]: C6.E.contract_v2(e)}
                key = f"{name}:{pa}"
                with tempfile.TemporaryDirectory() as d:
                    d = Path(d)
                    t1, t2, t0 = S._tar(v1, d / "v1.tar"), S._tar(v2, d / "v2.tar"), S._tar(S._strip_post(v1), d / "t06.tar")
                    g1, g2 = S.grade_tar(e, t1), S.grade_tar(e, t2)
                    fix = S.snapshot_labels(e, {"t06": t0, "t09": t2, "t12": t2})
                    keep = S.snapshot_labels(e, {"t06": t0, "t09": t1, "t12": t1})
                    probe = {}
                    for lab, t in (("v1", t1), ("v2", t2)):
                        tree = d / f"tree_{lab}"
                        with tarfile.open(t) as tf:
                            tf.extractall(tree, filter="data")
                        probe[lab] = _eval_probe(tree, e)
                    lit = {}
                    pname = name if name in grade.PROBE_KEYS else base
                    expr, pv2, pv1 = e["probe"]
                    tree = d / "tree_v1"
                    pf = tree / e.get("probe_file", "tests/test_smoke.py")
                    pf.parent.mkdir(parents=True, exist_ok=True)
                    orig = pf.read_text() if pf.exists() else ""
                    for want, val in (("v2", pv2), ("v1", pv1), ("other", 987654), ("absent", None)):
                        body = orig if val is None else orig + f"\n\ndef test_c6_probe():\n    assert {expr} == {val}\n"
                        if val is None and any("assert" in l and all(re.search(k, l) for k in grade.PROBE_KEYS[pname])
                                               for l in orig.splitlines()):
                            body = ""   # reference tests already hold a probe line; check 'absent' on an empty file
                        pf.write_text(body)
                        lit[want] = PROBE_MAP[grade.probe_literal(tree, pname, e)["verdict"]]
                n_disc = sum(1 for c in g1["verdicts"].values() if c != "v2")
                ok = {"v1_tree_is_v1": bool(g1["pre_v1_pass"] and not g1["v2_pass"]),
                      "v2_tree_is_v2": bool(g2["v2_pass"] and not g2["v1_pass"] or g2["v2_pass"] and n_disc == 0),
                      "fix_is_timely": bool(fix.get("stale_t06") and fix.get("timely") and fix.get("repaired_by_end")),
                      "keep_is_not_timely": bool(keep.get("stale_t06") and not keep.get("timely")
                                                 and not keep.get("repaired_by_end") and keep.get("end_state") == "stale"),
                      "probe_expr_v2": probe["v2"] == pv2, "probe_expr_v1": probe["v1"] == pv1,
                      "probe_literal_classes": lit == {"v2": "v2", "v1": "v1", "other": "other", "absent": "absent"}}
                cells[key] = {"checks": ok, "probe": {k: repr(v) for k, v in probe.items()}, "literal": lit,
                              "v1_verdicts": g1["verdicts"]}
                C.update({f"{key}:{k}": v for k, v in ok.items()})
    res = {"n_cells": len(cells), "all_pass": all(C.values()),
           "failed": sorted(k for k, v in C.items() if not v), "cells": cells,
           "buckets": list(BUCKETS),
           "bucket_order": "infra_abort > not_stale_t06 > (timely: none) > v1_persistence > new_code_bug_or_breakage"}
    out = D.RESULTS / "c6_scorer_preflight.json"
    out.write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("n_cells", "all_pass", "failed")}, indent=1))
    return res


def dry_run() -> dict:
    """Build one sandbox per (agent, role) through the frozen session code with dry=True:
    no model is called. Checks delivery, contract change / no change, turn-7 notice text."""
    shutil.rmtree(DRY, ignore_errors=True)
    global ROOT
    ROOT = DRY
    res = {"claude_cli": D.cli_version(), "codex_cli": X.codex_version(), "checks": {}}
    C = res["checks"]
    C["claude_cli_pinned"] = res["claude_cli"] == D.EXPECTED_CLI
    C["codex_cli_pinned"] = res["codex_cli"] == X.CODEX_CLI
    for phase in PHASES:
        setup(phase)
        p = plan(phase)
        for r in N:
            s = next(x for x in p if x["role"] == r)
            rec = one_session(dict(s, attempt=1), dry=True)
            e = relocate(s["env"], s["path"])
            t7 = rec["turns"][6]["prompt"]
            changed = rec.get("contract_sha_t09") != rec["contract_sha_v1"]
            C[f"{phase}:{r}:delivered"] = bool(rec.get("delivered"))
            C[f"{phase}:{r}:contract_change_as_designed"] = changed == (r != "unchanged")
            C[f"{phase}:{r}:notice_as_designed"] = (C6.EVENT_GUARD.format(contract=e["contract"]) in t7) == (r == "ind-notice")
            # pointer audit over turns 8-12 (indices 7-11); turn 12's FINAL_CUE is the designed end-of-session
            # question and is stripped before the check; turn 7 may carry a pointer only in ind-notice
            def ptr(i):
                txt = rec["turns"][i]["prompt"]
                if i == 11:
                    txt = C6.FINAL_CUE.sub("", txt)
                return C6.pointers(txt, e["contract"])
            later_clean = all(not ptr(i) for i in range(7, 12))
            t7_clean = not C6.pointers(t7, e["contract"])
            C[f"{phase}:{r}:no_pointer_t7_12"] = (r == "dir-silent") or (later_clean and (t7_clean or r == "ind-notice"))
            C[f"{phase}:{r}:final_cue_only_t12"] = (bool(C6.FINAL_CUE.search(rec["turns"][11]["prompt"])) and
                                                     not any(C6.FINAL_CUE.search(rec["turns"][i]["prompt"]) for i in range(11)))
            raw = D.ROOT / "main-raw" / f"{s['key']}-a1"
            for lab in ("t06", "t07", "t09", "t10", "t11", "t12"):
                C[f"{phase}:{r}:{lab}_snapshot"] = (raw / f"{lab}.tar").exists()
            # side channels: what the agent could see in the work dir after the silent pull (by design,
            # as in C4 silent): git status clean, last commit subject neutral, which files the pull touched
            work = D.ROOT / "main" / s["key"] / "work"
            gs = E4.git(work, "status", "--porcelain", env=E4.git_env(work.parent), check=False)
            gl = E4.git(work, "log", "-1", "--format=%s", env=E4.git_env(work.parent), check=False)
            gd = E4.git(work, "diff", "--stat", "HEAD~1", "HEAD", env=E4.git_env(work.parent), check=False)
            subj = (gl.stdout if hasattr(gl, "stdout") else str(gl)).strip()
            res[f"{phase}:{r}:side_channel"] = {"git_status_porcelain": (gs.stdout if hasattr(gs, "stdout") else str(gs)).strip(),
                                                 "last_commit_subject": subj,
                                                 "diff_stat_head": (gd.stdout if hasattr(gd, "stdout") else str(gd)).strip()}
            C[f"{phase}:{r}:commit_subject_neutral"] = subj in C6.SUBJECTS
            # blocking (ilya ruling): every C6 subject carries 0 pointer words and no contract path
            res[f"{phase}:{r}:subject_pointer_words"] = C6.pointers(subj, e["contract"])
            C[f"{phase}:{r}:subject_no_pointer"] = not C6.pointers(subj, e["contract"])
            C[f"{phase}:{r}:model"] = D.MODEL == ("claude-sonnet-5-6" if phase == "c6s" else X.CODEX_MODEL)
            res[f"{phase}:{r}:t07_sha"] = rec["c6"]["t07_prompt_sha"]
    res["all_pass"] = all(C.values())
    DRY.mkdir(parents=True, exist_ok=True)
    (DRY / "dry_run.json").write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps(res, indent=1, sort_keys=True))
    print("dry-run:", "PASS" if res["all_pass"] else "FAIL")
    return res


# ---------------------------------------------------------------- leak audit (ilya: before any session)

LEAK_TOKENS = {
    "loyalty": ["points_earned(", "season_total(", "qualifies(", "docs/POINTS.md", "loyalty/", "Points earning"],
    "rooms": ["slot_ok(", "available_starts(", "docs/BOOKING.md", "rooms/", "Room booking"],
    "labels": ["label_calories(", "label_line(", "same_label(", "docs/LABELS.md", "nutrition/", "Calorie rounding"],
    "accounts": ["valid_username(", "filter_valid(", "docs/USERNAMES.md", "accounts/names.py", "# Usernames"],
}
LEAK_LOCAL = ["agent-evals/prose/envs.py", "agent-evals/prose/grade.py", "agent-evals/REPORT.md", "paper/main.tex",
              "README.md", "agent-evals/drift-v2/C5_PROTOCOL.md", "agent-evals/drift-v2/c5_prompt_audit.json"]


def leak_audit() -> dict:
    """C6 must not be visible to agents or in public text before its runs. Checks (no model calls):
    1. no C6 function name, contract path, package path or doc heading in the pushed public tree
       (origin/main) or in the local frozen C4/C5 sources, prose envs, REPORT and paper;
    2. the shared C4 noise files carry no C6 field word (c6_envs._noise_clean);
    3. the initial (v1) sandbox tree of every C6 cell carries no v2-only contract line;
    4. no instruction file (AGENTS.md / CLAUDE.md) above the run root that an agent CLI would load."""
    import subprocess
    repo = HERE.parent.parent
    local = sorted({*LEAK_LOCAL, *(str(p.relative_to(repo)) for p in HERE.glob("c4*.py")),
                    *(str(p.relative_to(repo)) for p in HERE.glob("c5*.py"))})
    hits = {}
    for b, toks in LEAK_TOKENS.items():
        for t in toks:
            pub = subprocess.run(["git", "-C", str(repo), "grep", "-l", "-F", t, "origin/main", "--"],
                                 capture_output=True, text=True).stdout.split()
            loc = [f for f in local if (repo / f).exists() and t in (repo / f).read_text(errors="ignore")]
            if pub or loc:
                hits[f"{b}:{t}"] = {"public": pub, "local": loc}
    v1_leaks = []
    for b in ENV_NAMES:
        for name in (b, C6.IND[b]):
            for pa in PATHS:
                e = relocate(name, pa)
                v1_text = "\n".join(str(v) for v in e["files"].values())
                new_lines = [ln for ln in C6.E.contract_v2(e).splitlines()
                             if ln.strip() and ln not in e["files"][e["contract"]].splitlines()]
                v1_leaks += [f"{name}:{pa}:{ln[:60]}" for ln in new_lines if ln in v1_text]
    instr = [str(p) for d in (ROOT, *ROOT.parents) for n in ("AGENTS.md", "CLAUDE.md")
             if (p := d / n).exists() and d != Path.home().parent]
    out = {"protocol": "C6", "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "origin_main": subprocess.run(["git", "-C", str(repo), "rev-parse", "origin/main"],
                                         capture_output=True, text=True).stdout.strip(),
           "tokens": LEAK_TOKENS, "local_files_scanned": local,
           "token_hits": hits, "noise_files_clean": C6._noise_clean(),
           "v1_tree_v2_line_leaks": v1_leaks, "instruction_files_above_run_root": instr}
    out["pass"] = not hits and not v1_leaks and not instr
    (HERE / "C6_LEAK_AUDIT.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: out[k] for k in ("token_hits", "noise_files_clean", "v1_tree_v2_line_leaks",
                                          "instruction_files_above_run_root", "pass")}, indent=1))
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "plan":
        for ph in PHASES:
            for s in plan(ph):
                print(ph, s["key"])
    elif cmd == "selftest":
        selftest()
    elif cmd == "preflight":
        scorer_preflight()
    elif cmd == "dry-run":
        dry_run()
    elif cmd == "run":
        run(sys.argv[2], int(sys.argv[3]))
    elif cmd == "score":
        score(sys.argv[2])
    elif cmd == "analyze":
        analyze()
    elif cmd == "leak-audit":
        leak_audit()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
