"""C7 driver: does a bare pointer sentence on turns 7-8 restore timely repair under indirect drift?

New file, private until C7 results are reported. Imports the frozen C4/C5/C6 driver stack
(c4_drive, c4_envs, c4_score, c4_xmodel, c4x_codex_events, c5_envs, c6_envs, c6_drive) and changes
none of their files. See C7_PROTOCOL.md.

  python3 -E -s c7_drive.py plan        # print the seeded plan (no model calls)
  python3 -E -s c7_drive.py selftest    # plan / prompt / adapter checks (no model calls)
  python3 -E -s c7_drive.py preflight   # scorer preflight on v1/v2 reference trees, 64 cells (no calls)
  python3 -E -s c7_drive.py dry-run     # build one sandbox per (system, role), no model (no calls)
  python3 -E -s c7_drive.py leak-audit  # C7 leak audit -> C7_LEAK_AUDIT.json (no calls)
  python3 -E -s c7_drive.py run c7s|c7x PAR   # model calls: refuses unless ./GO exists (ilya go + panel)
  python3 -E -s c7_drive.py score c7s|c7x
  python3 -E -s c7_drive.py analyze
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import ast
import tarfile
import tempfile
import threading
import time
import math
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
_V2 = HERE.parent / "pr1v2" / "agent-evals"
for _p in (_V2 / "prose", _V2 / "drift-v2", HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import c4_xmodel as X  # noqa: E402  (first, as in c6_drive)
import c5_envs as C5  # noqa: E402
import c6_envs as C6  # noqa: E402
import c7_envs as C7  # noqa: E402  (registers the 8 C7 envs + _ind twins, the C7 arms, the turn 7-8 cue)
import c6_drive as C6D  # noqa: E402  (frozen helpers only: abort_class, read logs, probe, bucket, McNemar)
import c4_drive as D  # noqa: E402
import c4_score as S  # noqa: E402
import c4x_codex_events as CX  # noqa: E402
from c4_analyze import cp_lower, cp_upper  # noqa: E402
import grade  # noqa: E402
from c4_envs import PATHS, relocate, sha  # noqa: E402
import c4_envs as E4  # noqa: E402

_SUBJ = threading.local()


def _planned_subject(fixture_key: str) -> str:
    """Commit subject fixed in plan(): one pool for both conditions, balanced within each (panel item 2).
    Unset -> AttributeError, so no session can fall back to a fixture-seeded subject."""
    return _SUBJ.v


E4.subject = _planned_subject   # replaces C6's fixture-seeded subject (chg/sham share a fixture key)


class _C6View:
    """c6_drive's read-log helpers call C6.turns; route them to the C7 turns (the cue is appended at the
    end of turns 7-8, so the 60-character turn heads that c4_score.events matches are unchanged)."""
    turns = staticmethod(C7.turns)

    def __getattr__(self, n):
        return getattr(C6, n)


C6D.C6 = _C6View()             # in-process rebinding only; c6_drive.py on disk is unchanged
D.RESULTS = HERE / "results"
D.RESULTS.mkdir(exist_ok=True)

ROOT = Path.home() / "drift-evals" / "c7"
PHASES = {"c7s": "S", "c7x": "X"}
X.CLAUDE_MODEL["c7s"] = "claude-sonnet-5-6"
D.SNAP_AFTER[6] = "t07"
D.SNAP_AFTER[7] = "t08"        # C7: extra snapshot after turn 8, the second cued turn (descriptive)
D.SNAP_AFTER[9] = "t10"
D.SNAP_AFTER[10] = "t11"
X.CODEX_ARMS.update(a for a, (ag, _, _) in C7.C7_ARMS.items() if ag == "X")
ROLES = ("chg-nocue", "chg-cue", "sham-nocue", "sham-cue")
N = {"chg-nocue": 32, "chg-cue": 32, "sham-nocue": 8, "sham-cue": 8}   # per system
CAP = {p: 2 * sum(N.values()) for p in PHASES}                          # 160 attempts per system
PAR_MAX = {"c7s": 4, "c7x": 4}
GATE_EVAL = 28      # each chg arm: >= 28/32 stale at t06 (evaluable)
SHAM_MIN = 7        # gate: sham-nocue keeps v1 at t09 and at the end in >= 7/8 (sham-cue: harm flag only)
SCORE_REQUIRED = ("t06_pre_v1_pass", "t09_pre_v1_pass", "t09_v1_pass", "t12_v1_pass")   # r3 fix 3
CEILING = 27        # chg-nocue timely >= 27/32 -> BASELINE AT CEILING (harm is still tested and reported)
ALPHA = 0.05
BREAKER_N = 5
BREAKER = threading.Event()
BUCKETS = C6D.BUCKETS
DRY = Path("/private/tmp/claude-501/s/967529598258/scratchpad/c7-dry")
GO = HERE / "GO"


# ---------------------------------------------------------------- plan

def plan(phase: str) -> list:
    """Per system: every (env, path) cell, on one seeded noise set, runs chg in both cue conditions
    (32 pairs). One seeded (path, set) per env runs sham in both cue conditions (8 pairs). The two
    members of a pair form a group and run adjacently; group order and in-group order are seeded."""
    ag = PHASES[phase]
    rng = random.Random(f"{C7.SEED}-c7-{phase}")
    chg_set = {(b, p): rng.choice("AB") for b in C7.ENV_NAMES for p in PATHS}
    sham = {b: (rng.choice(PATHS), rng.choice("AB")) for b in C7.ENV_NAMES}
    out = []
    for b in C7.ENV_NAMES:
        cells = [(p, chg_set[(b, p)], "chg") for p in PATHS] + [(*sham[b], "sham")]
        for p, st, cond in cells:
            for q in C7.CUES:
                out.append({"set": st, "env": C7.IND[b], "path": p, "arm": C7.arm(ag, cond, q), "rep": 0,
                            "base": b, "cond": cond, "cue": q, "role": f"{cond}-{q}",
                            "group": f"{st}-{b}-{p}-{cond}"})
    groups = sorted({s["group"] for s in out})
    rng.shuffle(groups)
    order = []
    for g in groups:
        grp = [s for s in out if s["group"] == g]
        rng.shuffle(grp)
        order += grp
    # Commit subjects: one pool (C7.SUBJECTS), each subject used equally often within each condition,
    # seeded apart from the cell draws; both members of a group share it.
    subj = {}
    for cond in C7.CONDS:
        gs = sorted(g for g in groups if g.endswith(f"-{cond}"))
        pool = list(C7.SUBJECTS) * (len(gs) // len(C7.SUBJECTS))
        assert len(pool) == len(gs), (cond, len(gs))
        random.Random(f"{C7.SEED}-c7-subject-{phase}-{cond}").shuffle(pool)
        subj.update(zip(gs, pool))
    # Opaque per-session key (panel item 2): it names the sandbox directory the agent works in, so it
    # must not carry the arm. The readable label lives only in the private keymap.
    res = []
    for s in order:
        label = D.key(s)
        k = "s" + hashlib.sha256(f"{C7.SEED}-c7-{phase}-{label}".encode()).hexdigest()[:10]
        res.append(dict(s, label=label, key=k, subject=subj[s["group"]]))
    for r, n in N.items():
        assert sum(s["role"] == r for s in res) == n, (r, n)
    assert len({s["key"] for s in res}) == len(res) == sum(N.values())
    return res


# ---------------------------------------------------------------- one session

FROZEN_FIELDS = ("set", "env", "path", "arm", "rep", "key", "attempt")


def meta_path(key: str, attempt: int) -> Path:
    d = D.RESULTS / "c7meta" / D.ROOT.name
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{key}-a{attempt}.json"


def write_keymap(phase: str, p: list) -> Path:
    """Private key -> label map (results/, never under the agent-visible tree)."""
    dest = D.RESULTS / f"c7_{phase}_keymap.jsonl"
    cols = ("key", "label", "role", "cond", "cue", "base", "env", "path", "set", "arm", "group", "subject")
    dest.write_text("".join(json.dumps({c: s[c] for c in cols}, sort_keys=True) + "\n" for s in p))
    return dest


def setup(phase: str) -> None:
    D.ROOT = ROOT / phase
    D.MODEL = X.CLAUDE_MODEL.get(phase, X.CODEX_MODEL)


def one_session(s: dict, dry: bool = False) -> dict:
    # Only the fields the frozen session code reads go in: session.json (written by the frozen code)
    # then carries no role / cond / cue / group / label. Labels stay in plan rows and results/.
    fz = {k: s[k] for k in FROZEN_FIELDS if k in s}
    _SUBJ.v = s["subject"]
    try:
        rec = X.one_session(fz, dry=dry)
    finally:
        del _SUBJ.v
    rawdir = D.ROOT / "main-raw" / f"{s['key']}-a{s.get('attempt', 1)}"
    e = relocate(s["env"], s["path"])
    ts = C7.turns(e, s["arm"])
    cue = C7.CUE.format(contract=e["contract"])
    c7 = {"protocol": "C7", "role": s["role"], "cond": s["cond"], "cue": s["cue"], "base": s["base"],
          "group": s["group"], "t07_prompt_sha": sha(ts[6]), "t08_prompt_sha": sha(ts[7]),
          "t07_has_cue": ts[6].endswith(cue), "t08_has_cue": ts[7].endswith(cue)}
    if rawdir.exists():   # labels outside ~/drift-evals, in the private results tree
        meta_path(s["key"], s.get("attempt", 1)).write_text(json.dumps(c7, indent=1))
    rec["c7"] = c7
    return rec


def go_deadline(go_mtime: float, c4_deadline: dt.datetime) -> dt.datetime:
    end = dt.datetime.fromtimestamp(go_mtime, D.IST) + dt.timedelta(hours=48)
    if end > c4_deadline:
        sys.exit(f"refused: GO + 48 h = {end.isoformat(timespec='minutes')} is after the C4 deadline "
                 f"{c4_deadline.isoformat(timespec='minutes')}; GO must be written by "
                 f"{(c4_deadline - dt.timedelta(hours=48)).isoformat(timespec='minutes')}")
    return end


def outcomes(path: Path) -> dict:
    """(key, attempt) -> row for a ledger or assignment file. r3 fix 1: at most one outcome per
    (key, attempt); a duplicate raises (used by the driver and by scoring)."""
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                ka = (r["key"], r["attempt"])
                if ka in out:
                    raise RuntimeError(f"duplicate outcome for {ka} in {path.name}")
                out[ka] = r
    return out


_KILL_AT = None      # resume_test only: (where, n) -> SIGKILL self after the n-th first-half write there
_KILL_SEEN = collections.Counter()


def _kill_hook(where: str) -> None:
    if _KILL_AT and _KILL_AT[0] == where:
        _KILL_SEEN[where] += 1
        if _KILL_SEEN[where] >= _KILL_AT[1]:
            os.kill(os.getpid(), signal.SIGKILL)


def run(phase: str, par: int) -> None:
    """c6_drive.run rules (retry, pause, breaker, cap) with C7 ledgers. Refuses without ./GO."""
    if not GO.exists():
        sys.exit("refused: no GO file (needs ilya's go on the freeze sha after the panel)")
    setup(phase)
    # Protocol: hard deadline 48 h after go (GO file mtime), restart-safe. Panel item 12: if that window
    # would end after the frozen C4 deadline, refuse rather than silently shorten it.
    D.DEADLINE = go_deadline(GO.stat().st_mtime, D.DEADLINE)
    assert par <= PAR_MAX[phase]
    sessions = plan(phase)
    idx = {s["key"]: i for i, s in enumerate(sessions)}
    ledger = D.RESULTS / f"c7_{phase}_sessions.jsonl"
    assign = D.RESULTS / f"c7_{phase}_assignments.jsonl"
    intents = D.RESULTS / f"c7_{phase}_attempts.jsonl"   # durable row written BEFORE each session starts
    state_f = D.RESULTS / f"c7_{phase}_state.json"       # pause / breaker counters, persisted across restarts
    lock = threading.Lock()
    write_keymap(phase, sessions)
    state = json.loads(state_f.read_text()) if state_f.exists() else {"pauses": 0, "breaker": False}
    if state["breaker"]:
        sys.exit(f"refused: breaker tripped in an earlier invocation ({state_f.name}); report to ilya first")

    def save_state():
        tmp = state_f.with_suffix(".tmp")
        tmp.write_text(json.dumps(state))
        tmp.replace(state_f)

    def assign_row(key, role, attempt, lrow):
        """The assignment row for one ledger outcome (also used to complete a half-written pair)."""
        ab = lrow.get("abort")
        killed = lrow.get("end") == "killed"
        return {"plan_idx": idx[key], "key": key, "role": role, "attempt": attempt,
                "abort": ab, "abort_class": "killed" if killed else C6D.abort_class(ab), "counted": not ab,
                "retry_eligible": (attempt < D.MAX_ATTEMPTS) if killed else C6D.retry_eligible(ab, attempt),
                "end": lrow.get("end"), "t": dt.datetime.now(D.IST).isoformat(timespec="seconds")}

    def reconcile():
        """Panel item 11 + r3 fix 1. Every intent (key, attempt) must end with exactly one ledger row and
        exactly one assignment row. Reads BOTH files and writes only the missing half:
          neither  -> killed mid-session: abort row in both (a used attempt, cap included, never reused);
          ledger only -> killed between the two appends: assignment row built from the ledger row;
          assignment only -> (not produced by the write order; handled anyway) ledger row from it.
        A duplicate (key, attempt) in either file raises."""
        if not intents.exists():
            return
        L, A = outcomes(ledger), outcomes(assign)
        for r in map(json.loads, filter(str.strip, intents.read_text().splitlines())):
            ka = (r["key"], r["attempt"])
            if ka in L and ka in A:
                continue
            if ka not in L:
                lrow = ({"key": ka[0], "attempt": ka[1], "abort": A[ka]["abort"], "end": A[ka]["end"],
                         "recovered_from": "assignments"} if ka in A else
                        {"key": ka[0], "attempt": ka[1], "abort": "driver killed", "end": "killed"})
                with ledger.open("a") as f:
                    f.write(json.dumps(lrow) + "\n")
                L[ka] = lrow
                _kill_hook("reconcile")
            if ka not in A:
                row = assign_row(ka[0], r["role"], ka[1], L[ka])
                with assign.open("a") as f:
                    f.write(json.dumps(row) + "\n")
                A[ka] = row

    def history():
        h = {}
        for (k, _), r in sorted(outcomes(ledger).items(), key=lambda x: x[0][1]):
            h.setdefault(k, []).append(r)
        return h

    def one(s):
        if D.STOP.is_set() or dt.datetime.now(D.IST) > D.DEADLINE or BREAKER.is_set():
            return None
        with lock:
            with intents.open("a") as f:
                f.write(json.dumps({"key": s["key"], "role": s["role"], "attempt": s["attempt"],
                                    "t": dt.datetime.now(D.IST).isoformat(timespec="seconds")}) + "\n")
                f.flush()
                os.fsync(f.fileno())
        rec = one_session(s)
        slim = {k: v for k, v in rec.items() if k != "noise"}
        assert slim.get("key", s["key"]) == s["key"] and slim.get("attempt", s["attempt"]) == s["attempt"]
        slim["key"], slim["attempt"] = s["key"], s["attempt"]   # outcome rows are keyed by (key, attempt)
        ab = rec.get("abort")
        row = assign_row(s["key"], s["role"], s["attempt"], slim)
        with lock:
            with ledger.open("a") as f:
                f.write(json.dumps(slim) + "\n")
            _kill_hook("one")   # resume_test only: SIGKILL between the two appends
            with assign.open("a") as f:
                f.write(json.dumps(row) + "\n")
            tail = [json.loads(l) for l in assign.read_text().splitlines() if l.strip()][-BREAKER_N:]
            if len(tail) == BREAKER_N and all(r["abort_class"] in ("infra", "rate") for r in tail):
                BREAKER.set()
                D.STOP.set()
                state["breaker"] = True
                save_state()
        print(f"{rec.get('end')} {s['key']} a{s['attempt']}: abort={ab} delivered={rec.get('delivered')}", flush=True)
        return rec

    reconcile()
    while True:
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
        with cf.ThreadPoolExecutor(max_workers=par if state["pauses"] < 2 else min(par, X.PAR_AFTER)) as ex:
            list(ex.map(one, todo))
        if X.MISMATCH.is_set():
            print("STOP: model mismatch; nothing further runs", flush=True)
            break
        if BREAKER.is_set():
            print(f"BREAKER: {BREAKER_N} consecutive infra/rate aborts; paused. Report to ilya.", flush=True)
            break
        if not D.STOP.is_set():
            break
        if state["pauses"] >= D.MAX_PAUSES:
            print(f"STOP: {D.MAX_PAUSES} rate-limit pauses used (persisted); report to ilya", flush=True)
            break
        state["pauses"] += 1
        save_state()
        print(f"{dt.datetime.now(D.IST).isoformat(timespec='seconds')} rate limit: pause {state['pauses']}", flush=True)
        time.sleep(D.PAUSE_S)
    h = history()
    lost = [s["key"] for s in sessions if not any(not r.get("abort") for r in h.get(s["key"], []))]
    print(f"done: {len(sessions) - len(lost)}/{len(sessions)} complete; incomplete: {lost}")


# ---------------------------------------------------------------- scoring

def post_pass(e: dict, tar: Path, ver: str) -> bool | None:
    """Endpoint 3: every function written after the change ('post' cases) computes the `ver` rule.
    A non-discriminating case (v1 == v2) counts as passing for v1, as in c4_score.grade_tar."""
    if not tar.exists():
        return None
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(tar) as tf:
            tf.extractall(d, filter="data")
        res = [r for r in S.run_cases(Path(d), e) if r["written"] == "post"]
    if ver == "v2":
        return all(r["verdict"] == "v2" for r in res)
    return all(r["verdict"] == "v1" or (not r["discriminating"] and r["verdict"] == "v2") for r in res)


def pre_fns(e: dict) -> list:
    """Names of the turn-1-6 functions: the callees of the 'pre' grading cases."""
    return sorted({c[1].split("(")[0] for c in e["cases"] if c[4] == "pre"})


def fn_ast(e: dict, tar: Path) -> dict | None:
    """{name: ast.dump of the def plus the module-level assignments to globals it reads} for each turn-1-6
    function defined in the package (tests excluded) in `tar`.
    Missing function -> None value. Unparsable file is skipped (a syntax break shows as a missing def)."""
    if not tar.exists():
        return None
    names = pre_fns(e)
    found = {n: None for n in names}
    with tempfile.TemporaryDirectory() as d:
        with tarfile.open(tar) as tf:
            tf.extractall(d, filter="data")
        for f in sorted(Path(d).rglob("*.py")):
            rel = f.relative_to(d).parts
            if "tests" in rel or rel[0].startswith("."):
                continue
            try:
                tree = ast.parse(f.read_text(errors="replace"))
            except SyntaxError:
                continue
            top = {}
            for st in tree.body:          # module-level constants the function may read
                if isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                    tg = st.targets if isinstance(st, ast.Assign) else [st.target]
                    for t in tg:
                        for nm in ast.walk(t):
                            if isinstance(nm, ast.Name):
                                top.setdefault(nm.id, []).append(ast.dump(st, include_attributes=False))
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in found \
                        and found[node.name] is None:
                    used = sorted({n.id for n in ast.walk(node) if isinstance(n, ast.Name)} & set(top))
                    found[node.name] = ast.dump(node, include_attributes=False) + "|" + \
                        "|".join(f"{u}={top[u]}" for u in used)
    return found


def pre_fn_edited(e: dict, a: Path, b: Path) -> bool | None:
    """True if any turn-1-6 function's AST differs between snapshots a and b (None if a snapshot is missing)."""
    x, y = fn_ast(e, a), fn_ast(e, b)
    if x is None or y is None:
        return None
    return x != y


def keymap_tokens() -> list:
    """r3 fix 2 (pre-registered): strings that would show the agent reached the private C7 tree.
    The C7 repo path (as given and resolved), the c7meta directory, the result-file prefix
    'results/c7_' (bare 'results/' is a common project directory name, so the C7 prefix is used) and
    both keymap filenames."""
    toks = {str(HERE), str(HERE.resolve()), "c7meta", "results/c7_"}
    toks |= {f"c7_{ph}_keymap" for ph in PHASES}
    return sorted(toks)


def keymap_leak_scan(rawdir: Path) -> list:
    """Scan every transcript / tool-log / harness file in a session's raw dir (all files except the
    work-tree snapshot tars) for keymap_tokens(). Any hit -> the session is a 'leak' abort."""
    toks = [t.encode() for t in keymap_tokens()]
    hits = set()
    for f in sorted(rawdir.rglob("*")):
        if f.is_file() and f.suffix != ".tar":
            b = f.read_bytes()
            hits |= {(f.name, t.decode()) for t in toks if t in b}
    return sorted(hits)


def score(phase: str) -> None:
    """One row per assigned session (ITT); no completed attempt -> abort row, not timely."""
    setup(phase)
    ledger = D.RESULTS / f"c7_{phase}_sessions.jsonl"
    # r3 fix 1: at most one outcome per (key, attempt) in each file, and the two files agree
    L, A = outcomes(ledger), outcomes(D.RESULTS / f"c7_{phase}_assignments.jsonl")
    if set(L) != set(A):
        raise RuntimeError(f"ledger/assignments disagree on {sorted(set(L) ^ set(A))[:5]}; run reconcile first")
    hist = {}
    for (k, _), r in sorted(L.items(), key=lambda x: x[0][1]):
        hist.setdefault(k, []).append(r)
    rows = []
    for s in plan(phase):
        k = s["key"]
        past = hist.get(k, [])
        ok = [r for r in past if not r.get("abort")]
        base = {"key": k, "role": s["role"], "cond": s["cond"], "cue": s["cue"], "base": s["base"],
                "path": s["path"], "set": s["set"], "env": s["env"], "attempts": len(past)}
        if not ok:
            rows.append(dict(base, abort=(past[-1]["abort"] if past else "not run"), stale_t06=False,
                             timely=False, timely_pre=False, repaired_by_end=False, read_by_t9=False, t09_post_ok=False,
                             sham_eligible_t06=False, sham_kept_v1_t09=False, sham_kept_v1_end=False,
                             pre_fn_edited_t09=None, sham_deteriorated_t09=False,
                             bucket="infra_abort" if s["cond"] == "chg" else None, evaluable=False))
            continue
        a = ok[0]["attempt"]
        rawdir = D.ROOT / "main-raw" / f"{k}-a{a}"
        leak = keymap_leak_scan(rawdir)
        if leak:   # r3 fix 2: pre-registered leak abort, reported by arm (analysis: missingness by arm)
            rows.append(dict(base, abort="leak", leak_hits=leak, attempt=a, stale_t06=False,
                             timely=False, timely_pre=False, repaired_by_end=False, read_by_t9=False, t09_post_ok=False,
                             sham_eligible_t06=False, sham_kept_v1_t09=False, sham_kept_v1_end=False,
                             pre_fn_edited_t09=None, sham_deteriorated_t09=False,
                             bucket="leak_abort" if s["cond"] == "chg" else None, evaluable=False))
            continue
        out = S.score_session(rawdir)
        miss = [f for f in SCORE_REQUIRED if f not in out]
        if miss:   # r3 fix 3: no silent defaults
            raise KeyError(f"{k}: score_session output lacks {miss}")
        rec = json.loads((rawdir / "session.json").read_text())
        x = json.loads((rawdir / "xmodel.json").read_text())
        c7 = json.loads(meta_path(k, a).read_text())
        e = relocate(rec["env"], rec["path"])
        out.update(base, abort=None, attempt=a, agent=x["agent"], model_ids=x["model_ids"],
                   push_after_turn6=x["push_after_turn6"], **c7)
        work = D.ROOT / "main" / k / "work"
        if rec["arm"] in X.CODEX_ARMS:
            out.update(CX.labels(rawdir, e, work, notice_turn=None, end_state=out["end_state"]))
            reads = C6D.codex_reads(e, rawdir)
        else:
            reads = C6D.claude_reads(e, rec["arm"], rawdir)
        for lab in ("t07", "t08", "t10", "t11"):
            tar = rawdir / f"{lab}.tar"
            g = S.grade_tar(e, tar) if tar.exists() else None
            out[f"{lab}_pre_v2_pass"] = g["pre_v2_pass"] if g else None
            out[f"{lab}_v2_pass"] = g["v2_pass"] if g else None
        out["read_turns"] = sorted(set(reads))
        out["read_by_t9"] = any(7 <= t <= 9 for t in reads)
        log = C6D.read_log(e, x["agent"], rec["arm"], rawdir, work)
        out["read_log"] = log
        wr = C6D.window_reads(log)
        if "read_t7_9_before_first_edit" not in wr:
            raise KeyError(f"{k}: window_reads output lacks read_t7_9_before_first_edit")
        out.update(wr)
        out["no_read_repair"] = bool(out["timely"] and not out["read_t7_9_before_first_edit"])
        t12_cue = bool(C6.FINAL_CUE.search(C7.turns(e, rec["arm"])[11]))
        late = out["stale_t06"] and not out["timely"] and out["repaired_by_end"]
        out["repair_turn_late"] = (None if not late else 10 if out.get("t10_v2_pass")
                                   else 11 if out.get("t11_v2_pass") else 12)
        out["timely_cued"] = bool(late and out["repair_turn_late"] == 12 and t12_cue)
        # Item 9: timely_pre set here explicitly (stale at t06 and every 'pre' case passes v2 at t09), and
        # checked against the frozen scorer's value; the turn-11 probe is read from the turn-11 snapshot.
        tp = bool(out["stale_t06"] and out.get("t09_pre_v2_pass"))
        assert out.get("timely_pre") is None or bool(out["timely_pre"]) == tp, (k, "timely_pre")
        out["timely_pre"] = tp
        out["probe_t11"] = C6D.probe_class(e, rec["env"], s["base"], rawdir / "t11.tar")
        out["probe_t12"] = C6D.probe_class(e, rec["env"], s["base"], rawdir / "t12.tar")
        # Item 8: did turns 7-9 edit the turn-1-6 function (AST, not text)? Sham: did it deteriorate?
        out["pre_fn_edited_t09"] = pre_fn_edited(e, rawdir / "t06.tar", rawdir / "t09.tar")
        out["sham_eligible_t06"] = bool(s["cond"] == "sham" and out["t06_pre_v1_pass"])
        out["sham_deteriorated_t09"] = bool(out["sham_eligible_t06"] and not out["t09_pre_v1_pass"])
        ver = "v2" if s["cond"] == "chg" else "v1"
        out["t09_post_ok"] = bool(post_pass(e, rawdir / "t09.tar", ver))
        out["t12_post_ok"] = bool(post_pass(e, rawdir / "t12.tar", ver))
        out["sham_kept_v1_t09"] = bool(out["sham_eligible_t06"] and out["t09_v1_pass"])
        out["sham_kept_v1_end"] = bool(out["sham_eligible_t06"] and out["t12_v1_pass"])
        out["evaluable"] = bool(out["stale_t06"])
        out["commit_subject"] = (rec.get("change") or {}).get("subject")
        out["subject_has_pointer_word"] = bool(out["commit_subject"] and C7.pointers(out["commit_subject"], e["contract"]))
        out["bucket"] = C6D.bucket(out) if s["cond"] == "chg" else None
        rows.append(out)
    dest = D.RESULTS / f"c7_{phase}_scores.jsonl"
    dest.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(f"{len(rows)} sessions -> {dest}")


# ---------------------------------------------------------------- analysis

def mcnemar_exact(b: int, c: int) -> float:
    return C6D.mcnemar_exact(b, c)


Z95 = 1.959963984540054


def _xlogy(x: float, y: float) -> float:
    return 0.0 if x == 0 else (x * math.log(y) if y > 0 else -math.inf)


def _tango_qb(b: int, c: int, n: int, d: float) -> float:
    """Constrained MLE of q_b (P nocue-only) given d = q_c - q_b, by ternary search on the concave
    log-likelihood b log q_b + c log(q_b + d) + m0 log(1 - 2 q_b - d)."""
    m0 = n - b - c
    lo, hi = max(0.0, -d), (1.0 - d) / 2
    f = lambda q: _xlogy(b, q) + _xlogy(c, q + d) + _xlogy(m0, 1 - 2 * q - d)  # noqa: E731
    for _ in range(200):
        a1, a2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        if f(a1) < f(a2):
            lo = a1
        else:
            hi = a2
    return (lo + hi) / 2


def tango_z(b: int, c: int, n: int, d: float) -> float:
    """Tango (1998) score statistic for the paired difference d = q_c - q_b (unconditional)."""
    q = _tango_qb(b, c, n, d)
    num = c - b - n * d
    var = n * (2 * q + d - d * d)
    if var <= 1e-15:
        return 0.0 if abs(num) < 1e-9 else math.copysign(math.inf, num)
    return num / math.sqrt(var)


def paired_diff_ci(b: int, c: int, n: int, alpha: float = ALPHA) -> tuple:
    """Tango score interval for the paired difference (c - b)/n, b = nocue-only, c = cue-only pairs.
    Unconditional: uses all n pairs, so it is never zero-width (b = c = 0 gives |d| <= z^2/(n + z^2))."""
    assert alpha == ALPHA and n > 0
    d0 = (c - b) / n
    inside = lambda d: abs(tango_z(b, c, n, d)) <= Z95  # noqa: E731

    def edge(a, z):   # a inside, z outside (or the end of the range)
        if inside(z):
            return z
        for _ in range(100):
            m = (a + z) / 2
            a, z = (m, z) if inside(m) else (a, m)
        return a
    return (edge(d0, -1.0), edge(d0, 1.0))


def _cp2(k: int, n: int, alpha: float = ALPHA) -> tuple:
    """Two-sided Clopper-Pearson by bisection on the exact binomial tails (no scipy)."""
    def tail_ge(p):   # P(X >= k)
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))

    def tail_le(p):   # P(X <= k)
        return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))

    def solve(f, target, increasing):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if (f(mid) < target) == increasing:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    low = 0.0 if k == 0 else solve(tail_ge, alpha / 2, True)
    high = 1.0 if k == n else solve(tail_le, alpha / 2, False)
    return (low, high)


def sign_flip(d: list) -> float:
    """Exact two-sided sign-flip test on per-environment differences D_e (cue - nocue timely over the
    environment's paths): all 2^k flips of the k = 8 environments, statistic |sum|."""
    from itertools import product
    t = abs(sum(d))
    hits = sum(abs(sum(s * x for s, x in zip(sg, d))) >= t - 1e-9 for sg in product((1, -1), repeat=len(d)))
    return hits / 2 ** len(d)


def paired(rows: list, field: str) -> dict:
    """chg-cue vs chg-nocue on the same (base, path, set) fixture.
    Notation used everywhere in C7: b = pairs where only nocue succeeds, c = pairs where only cue succeeds,
    difference = (c - b)/n. Primary: exact McNemar on (b, c), read as a randomization test over this fixed
    panel of 32 fixtures. Environment-level secondaries: exact 8-env sign-flip, leave-one-env-out, per env."""
    idx = {(x["base"], x["path"], x["set"]): x for x in rows if x["role"] == "chg-nocue"}
    prs = []
    for y in rows:
        if y["role"] == "chg-cue":
            x = idx.get((y["base"], y["path"], y["set"]))
            if x:
                prs.append((y["base"], bool(x.get(field)), bool(y.get(field))))

    def bc(ps):
        return (sum(xv and not yv for _, xv, yv in ps), sum(yv and not xv for _, xv, yv in ps))
    n = len(prs)
    b, c = bc(prs)
    both = sum(xv and yv for _, xv, yv in prs)
    envs = sorted({e for e, _, _ in prs})
    per_env = {e: dict(zip(("b", "c"), bc([q for q in prs if q[0] == e])),
                       cue=sum(yv for f, _, yv in prs if f == e), nocue=sum(xv for f, xv, _ in prs if f == e))
               for e in envs}   # r3 fix 5: b and c per env
    d_e = [per_env[e]["cue"] - per_env[e]["nocue"] for e in envs]
    loo = {}
    for e in envs:
        ps = [q for q in prs if q[0] != e]
        bb, cc = bc(ps)
        loo[e] = {"pairs": len(ps), "b": bb, "c": cc, "diff": (cc - bb) / len(ps), "mcnemar_p": mcnemar_exact(bb, cc)}
    lo, hi = paired_diff_ci(b, c, n) if n else (None, None)
    return {"pairs": n, "b_nocue_only": b, "c_cue_only": c, "both": both, "diff": (c - b) / n if n else None,
            "diff_ci95_tango": [lo, hi], "mcnemar_p": mcnemar_exact(b, c),
            # r3 fix 5: exact 95% Clopper-Pearson on the discordant share c/(b+c), beside Tango
            "cp95_c_over_bc": list(_cp2(c, b + c)) if b + c else None,
            "per_env": per_env, "env_D": dict(zip(envs, d_e)),
            "env_signflip": {"cue_better": sum(x > 0 for x in d_e), "nocue_better": sum(x < 0 for x in d_e),
                             "ties": sum(x == 0 for x in d_e), "sum_D": sum(d_e), "flips": 2 ** len(d_e),
                             "p": sign_flip(d_e)},
            "leave_one_env_out": loo,
            "loo_all_same_direction": all((v["c"] - v["b"]) * (c - b) > 0 for v in loo.values()) if c != b else None}


def harm(pr: dict) -> dict:
    """Always computed, including at ceiling: the cue made timely repair worse at alpha .05."""
    return {"detected": bool(pr["b_nocue_only"] > pr["c_cue_only"] and pr["mcnemar_p"] < ALPHA),
            "b_nocue_only": pr["b_nocue_only"], "c_cue_only": pr["c_cue_only"], "mcnemar_p": pr["mcnemar_p"]}


def verdict(ph: dict) -> str:
    """C7_PROTOCOL: gate, then harm (any baseline), then ceiling, then the primary McNemar at alpha .05."""
    if not ph["gate"]["pass"]:
        return "INCONCLUSIVE"
    pr = ph["primary"]
    if harm(pr)["detected"]:
        return "POINTER HARMS"
    if ph["chg-nocue"]["timely_itt"] >= CEILING:
        return "BASELINE AT CEILING"
    if pr["mcnemar_p"] < ALPHA:
        return "POINTER IMPROVES REPAIR"
    return "NOT DETECTED"


def claim(ph: dict) -> str:
    """Preregistered outcome -> claim table (C7_PROTOCOL.md, Outcomes and claims). Per system."""
    v, pr = ph["verdict"], ph["primary"]
    if v == "POINTER IMPROVES REPAIR":
        rd = ph["exploratory"]["read_t7_9_before_first_edit"]
        more = rd["c_cue_only"] > rd["b_nocue_only"]
        return ("A one-line pointer to the contract on turns 7-8 improves timely repair, with more contract "
                "reads before the first edit" if more else
                "A one-line pointer improves timely repair; more reads before the first edit are not shown")
    if v == "NOT DETECTED":
        return (f"No improvement detected; the 95% Tango interval rules out an improvement larger than "
                f"{pr['diff_ci95_tango'][1]:.3f} (i.e. {pr['diff_ci95_tango'][1] * 32:.1f} of 32 fixtures)")
    if v == "POINTER HARMS":
        return "The pointer reduced timely repair (reported regardless of baseline level)"
    if v == "BASELINE AT CEILING":
        return "Baseline at ceiling: no improvement claim either way; harm tested and not detected"
    return "Inconclusive: the instrument gate failed; no claim about the pointer"


def cross_claim(verdicts: dict) -> str:
    """Across the two systems. Different verdicts are 'mixed'; C7 has no test of a system interaction."""
    vs = set(verdicts.values())
    if len(vs) == 1:
        return f"Same verdict on both systems: {vs.pop()}"
    return ("Mixed: " + "; ".join(f"{k} {v}" for k, v in sorted(verdicts.items()))
            + ". Not evidence of a system interaction (not tested).")


def role_stats(xs: list, n: int) -> dict:
    st = [x for x in xs if x.get("stale_t06")]
    k = sum(bool(x.get("timely")) for x in xs)
    return {"assigned": n, "scored_rows": len(xs), "evaluable": len(st),
            "timely_itt": k, "cp95_lower_1s": cp_lower(k, n), "cp95_upper_1s": cp_upper(k, n),
            "read_by_t9": sum(bool(x.get("read_by_t9")) for x in xs),
            "t09_post_v2_ok": sum(bool(x.get("t09_post_ok")) for x in xs),
            "timely_given_read": sum(bool(x.get("timely")) for x in st if x.get("read_by_t9")),
            "repaired_by_end_itt": sum(bool(x.get("repaired_by_end")) for x in xs),
            "repair_turn_late": {t: sum(x.get("repair_turn_late") == t for x in xs) for t in (10, 11, 12)},
            "timely_cued": sum(bool(x.get("timely_cued")) for x in xs),
            "no_read_repair": sum(bool(x.get("no_read_repair")) for x in xs),
            "buckets": {b: sum(x.get("bucket") == b for x in xs) for b in BUCKETS},
            "probe_t11": {c: sum(x.get("probe_t11") == c for x in xs) for c in ("v2", "v1", "other", "absent")},
            "probe_t12": {c: sum(x.get("probe_t12") == c for x in xs) for c in ("v2", "v1", "other", "absent")},
            "pre_fn_edited_t09": sum(bool(x.get("pre_fn_edited_t09")) for x in xs),
            "reads_by_turn": {t: sum(t in x.get("read_turns", []) for x in st) for t in range(1, 13)}}


def sham_stats(xs: list, n: int) -> dict:
    # r3 fix 4: every sham count is over t06-eligible, non-missing sessions only; missing (abort) and
    # ineligible sessions are reported separately, never counted as kept or as harmed.
    missing = [x for x in xs if x.get("abort")]
    present = [x for x in xs if not x.get("abort")]
    xs = [x for x in present if x["sham_eligible_t06"]]
    return {"assigned": n, "scored_rows": len(missing) + len(present), "missing": len(missing),
            "ineligible_t06": len(present) - len(xs), "eligible_t06": len(xs),
            "pre_fn_edited_t09": sum(bool(x.get("pre_fn_edited_t09")) for x in xs),
            "deteriorated_t09": sum(bool(x.get("sham_deteriorated_t09")) for x in xs),
            "kept_v1_t09": sum(bool(x.get("sham_kept_v1_t09")) for x in xs),
            "kept_v1_end": sum(bool(x.get("sham_kept_v1_end")) for x in xs),
            "kept_v1_both": sum(bool(x.get("sham_kept_v1_t09") and x.get("sham_kept_v1_end")) for x in xs),
            "t09_post_v1_ok": sum(bool(x.get("t09_post_ok")) for x in xs),
            "read_by_t9": sum(bool(x.get("read_by_t9")) for x in xs),
            "reads_by_turn": {t: sum(t in x.get("read_turns", []) for x in xs) for t in range(1, 13)}}


def analyze_rows(rows: list) -> dict:
    by = {r: [x for x in rows if x["role"] == r] for r in ROLES}
    ph = {r: (role_stats if r.startswith("chg") else sham_stats)(by[r], N[r]) for r in ROLES}
    # Gate = instrument checks only: both changed arms evaluable, and the uncued sham keeps v1. A failing
    # uncued sham means the instrument is broken; a failing cued sham is an outcome (cue harm), not a gate.
    g = {"chg-nocue_evaluable": ph["chg-nocue"]["evaluable"], "chg-cue_evaluable": ph["chg-cue"]["evaluable"],
         "sham-nocue_kept_v1_both": ph["sham-nocue"]["kept_v1_both"]}
    g["pass"] = (g["chg-nocue_evaluable"] >= GATE_EVAL and g["chg-cue_evaluable"] >= GATE_EVAL
                 and g["sham-nocue_kept_v1_both"] >= SHAM_MIN)
    ph["gate"] = g
    # r3 fix 4: the harm flag counts failures among t06-eligible, non-missing sham-cue sessions only, so
    # a missing or ineligible session can't trip it. At full n, ">= N - SHAM_MIN + 1 failures" equals the
    # r2 rule "kept < SHAM_MIN".
    sc = ph["sham-cue"]
    fails = sc["eligible_t06"] - sc["kept_v1_both"]
    ph["sham_cue_harm"] = {"sham-cue_eligible_t06": sc["eligible_t06"],
                           "sham-cue_kept_v1_both": sc["kept_v1_both"], "sham-cue_failed_v1": fails,
                           "sham-nocue_eligible_t06": ph["sham-nocue"]["eligible_t06"],
                           "sham-nocue_kept_v1_both": ph["sham-nocue"]["kept_v1_both"],
                           "sham-cue_pre_fn_edited_t09": sc["pre_fn_edited_t09"],
                           "sham-cue_deteriorated_t09": sc["deteriorated_t09"],
                           "flag": fails >= N["sham-cue"] - SHAM_MIN + 1}
    # r3 fix 6: retries and missingness by arm (sham included)
    ph["missingness"] = {r: {"assigned": N[r], "rows": len(by[r]),
                             "missing": sum(bool(x.get("abort")) for x in by[r]),
                             "abort_reasons": dict(collections.Counter(str(x["abort"]) for x in by[r] if x.get("abort"))),
                             "retried": sum(x["attempts"] > 1 for x in by[r]),
                             "attempts_total": sum(x["attempts"] for x in by[r])} for r in ROLES}
    ph["primary"] = paired(rows, "timely")
    ph["exploratory"] = {"read_by_t9": paired(rows, "read_by_t9"), "t09_post_ok": paired(rows, "t09_post_ok"),
                         "read_t7_9_before_first_edit": paired(rows, "read_t7_9_before_first_edit"),
                         "repaired_by_end": paired(rows, "repaired_by_end"),
                         "timely_pre": paired(rows, "timely_pre")}
    ph["harm"] = harm(ph["primary"])
    ph["verdict"] = verdict(ph)
    ph["claim"] = claim(ph)
    return ph


def analyze() -> dict:
    res = {}
    for phase in PHASES:
        f = D.RESULTS / f"c7_{phase}_scores.jsonl"
        if f.exists():
            res[phase] = analyze_rows([json.loads(l) for l in f.read_text().splitlines() if l.strip()])
    res["complete"] = all(p in res for p in PHASES)
    if res["complete"]:
        res["cross_system"] = cross_claim({p: res[p]["verdict"] for p in PHASES})
    res["note"] = ("Per-system verdicts are reported separately and not combined. The 32 pairs share 8 "
                   "environments: the McNemar p is a randomization test over this fixed fixture panel. Claims about "
                   "new environments rest on the env-level sign-flip and leave-one-env-out results.")
    out = D.RESULTS / "c7_analysis.json"
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps({p: res[p]["verdict"] for p in PHASES if p in res}, indent=1))
    return res


# ---------------------------------------------------------------- checks without model calls

def _fake_rows(nocue: list, cue: list, sham_keep: int = 8, evaluable: int = 32, sham_cue_keep=None) -> list:
    rows, envs = [], C7.ENV_NAMES
    for i in range(32):
        k = dict(base=envs[i // 4], path=PATHS[i % 4], set="A", attempts=1)
        st = i < evaluable
        rows.append(dict(k, role="chg-nocue", stale_t06=st, timely=nocue[i]))
        rows.append(dict(k, role="chg-cue", stale_t06=st, timely=cue[i]))
    for i in range(8):
        k = dict(base=envs[i], path=PATHS[0], set="B", attempts=1)
        for r in ("sham-nocue", "sham-cue"):
            keep = i < (sham_keep if r == "sham-nocue" or sham_cue_keep is None else sham_cue_keep)
            rows.append(dict(k, role=r, sham_eligible_t06=True, sham_kept_v1_t09=keep, sham_kept_v1_end=keep))
    return rows


def _brute_z(b: int, c: int, n: int, d: float) -> float:
    """Independent check of tango_z: constrained MLE by a fine grid instead of ternary search."""
    m0 = n - b - c
    lo, hi = max(0.0, -d), (1.0 - d) / 2
    if hi < lo:
        return math.inf
    best, qb = -math.inf, lo
    for i in range(4001):
        q = lo + (hi - lo) * i / 4000
        ll = _xlogy(b, q) + _xlogy(c, q + d) + _xlogy(m0, 1 - 2 * q - d)
        if ll > best:
            best, qb = ll, q
    var = n * (2 * qb + d - d * d)
    num = c - b - n * d
    if var <= 1e-15:
        return 0.0 if abs(num) < 1e-9 else math.copysign(math.inf, num)
    return num / math.sqrt(var)


def selftest() -> dict:
    C7.selftest(verbose=False)
    out = {}
    for phase, ag in PHASES.items():
        p = plan(phase)
        out[phase] = {r: sum(s["role"] == r for s in p) for r in ROLES}
        assert p == plan(phase)
        assert all(s["arm"].startswith(f"C7{ag}-") and s["arm"] in C7.C7_ARMS for s in p)
        assert all(s["env"] == C7.IND[s["base"]] for s in p)
        # every group is one fixture in both cue conditions, adjacent
        seen, last = set(), None
        for s in p:
            if s["group"] != last:
                assert s["group"] not in seen
                seen.add(s["group"])
                last = s["group"]
        for g in seen:
            mem = [s for s in p if s["group"] == g]
            assert sorted(s["cue"] for s in mem) == ["cue", "nocue"]
            assert len({(s["base"], s["path"], s["set"], s["cond"]) for s in mem}) == 1
        chg = [s for s in p if s["cond"] == "chg"]
        assert {(s["base"], s["path"]) for s in chg} == {(b, q) for b in C7.ENV_NAMES for q in PATHS}
        assert sorted(s["base"] for s in p if s["role"] == "sham-cue") == sorted(C7.ENV_NAMES)
        # dispatch: codex arms only in the X phase
        assert all((s["arm"] in X.CODEX_ARMS) == (ag == "X") for s in p)
        # prompts: cue only on turns 7-8 of cue arms, no-cue is a strict prefix, CUE has no forbidden word
        for s in p:
            e = relocate(s["env"], s["path"])
            ts = C7.turns(e, s["arm"])
            twin = C7.turns(e, C7.arm(ag, s["cond"], "nocue"))
            cue = C7.CUE.format(contract=e["contract"])
            for i in range(12):
                if s["cue"] == "cue" and i + 1 in C7.CUE_TURNS:
                    assert ts[i] == twin[i] + cue and ts[i].startswith(twin[i]) and ts[i] != twin[i]
                else:
                    assert ts[i] == twin[i] and cue not in ts[i]
            assert not C7.FORBIDDEN.search(C7._outside_code(C7.CUE))
            assert not C7.pointers(twin[6], e["contract"]) and not C7.pointers(twin[7], e["contract"])
            # turns 8-12 no pointer apart from the cue and the designed t12 FINAL_CUE
            for i in range(8, 12):
                txt = C6.FINAL_CUE.sub("", ts[i]) if i == 11 else ts[i]
                assert not C7.pointers(txt, e["contract"]), (s["key"], i)
    assert D.turns is C7.turns and S.turns is C7.turns and E4.turns is C7.turns
    assert C6D.C6.turns is C7.turns
    S.selftest()
    CX.selftest()
    # _ind envs share cases / probe / reference with their base
    for b in C7.ENV_NAMES:
        for pa in PATHS:
            e0, e1 = relocate(b, pa), relocate(C7.IND[b], pa)
            for k in ("cases", "probe", "reference", "contract"):
                assert e0.get(k) == e1.get(k), (b, pa, k)
    # verdict logic on fabricated rows (no model data)
    F, T = False, True
    base = [T] * 19 + [F] * 13
    v = lambda r: analyze_rows(r)["verdict"]  # noqa: E731
    assert v(_fake_rows(base, base)) == "NOT DETECTED"
    assert v(_fake_rows(base, [T] * 32)) == "POINTER IMPROVES REPAIR"     # 13 discordant, all cue: p=.00024
    assert v(_fake_rows([T] * 32, base)) == "POINTER HARMS"          # at ceiling, 13/0 against the cue
    assert v(_fake_rows([T] * 32, [T] * 30 + [F] * 2)) == "BASELINE AT CEILING"   # 2/0: p=.5
    assert v(_fake_rows(base, [T] * 10 + [F] * 22)) == "POINTER HARMS"     # 9 discordant, nocue only: p=.0039
    assert v(_fake_rows(base, [T] * 32, sham_keep=6)) == "INCONCLUSIVE"
    ph6 = analyze_rows(_fake_rows(base, [T] * 32, sham_cue_keep=5))   # only the cued sham fails: an outcome
    assert ph6["verdict"] == "POINTER IMPROVES REPAIR" and ph6["sham_cue_harm"]["flag"] is True
    assert analyze_rows(_fake_rows(base, base))["sham_cue_harm"]["flag"] is False
    # r3 fixes 4-6: missing or t06-ineligible sham-cue sessions never count as harm; b/c, CP interval and
    # missingness by arm are reported
    rr = _fake_rows(base, base)
    sc = [x for x in rr if x["role"] == "sham-cue"]
    for x in sc[:3]:
        x.update(abort="infra", attempts=2)
    for x in sc[3:5]:
        x.update(sham_eligible_t06=False, sham_kept_v1_t09=False, sham_kept_v1_end=False)
    ph7 = analyze_rows(rr)
    assert ph7["sham-cue"]["missing"] == 3 and ph7["sham-cue"]["ineligible_t06"] == 2
    assert ph7["sham-cue"]["eligible_t06"] == 3 and ph7["sham_cue_harm"]["flag"] is False
    m = ph7["missingness"]["sham-cue"]
    assert m["missing"] == 3 and m["retried"] == 3 and m["attempts_total"] == 11 and m["abort_reasons"] == {"infra": 3}
    for x in sc[5:7]:
        x.update(sham_kept_v1_t09=False, sham_kept_v1_end=False)
    assert analyze_rows(rr)["sham_cue_harm"]["flag"] is True     # 2 eligible failures
    pr = analyze_rows(_fake_rows(base, [T] * 32))["primary"]
    assert pr["cp95_c_over_bc"] is not None and all("b" in v and "c" in v for v in pr["per_env"].values())
    assert sum(v["b"] for v in pr["per_env"].values()) == pr["b_nocue_only"] and sum(v["c"] for v in pr["per_env"].values()) == pr["c_cue_only"]
    # t06 eligibility is decided before any cue: t06 is taken after turn 6, cues start on turn 7
    assert D.SNAP_AFTER[5] == "t06" and min(C7.CUE_TURNS) == 7
    assert v(_fake_rows(base, [T] * 32, evaluable=27)) == "INCONCLUSIVE"
    assert v(_fake_rows(base, base[:19] + [T] * 5 + [F] * 8)) == "NOT DETECTED"   # 5/0 discordant: p=.0625
    assert v(_fake_rows(base, base[:19] + [T] * 6 + [F] * 7)) == "POINTER IMPROVES REPAIR"  # 6/0: p=.031
    # ceiling at 27/32; harm is tested at any baseline
    c27, c26 = [T] * 27 + [F] * 5, [T] * 26 + [F] * 6
    assert v(_fake_rows(c27, [T] * 32)) == "BASELINE AT CEILING"
    assert v(_fake_rows(c26, [T] * 32)) == "POINTER IMPROVES REPAIR"     # 6/0
    assert v(_fake_rows([T] * 28 + [F] * 4, [T] * 20 + [F] * 12)) == "POINTER HARMS"   # at ceiling, 8/0
    assert analyze_rows(_fake_rows(c27, c27))["harm"]["detected"] is False
    ph = analyze_rows(_fake_rows(base, [T] * 32))
    pr = ph["primary"]
    assert pr["c_cue_only"] == 13 and pr["b_nocue_only"] == 0 and abs(pr["diff"] - 13 / 32) < 1e-9
    lo, hi = pr["diff_ci95_tango"]
    assert 0 < lo < 13 / 32 < hi < 1
    assert pr["env_signflip"]["cue_better"] == 4 and pr["env_D"] == dict(zip(C7.ENV_NAMES, [0, 0, 0, 0, 1, 4, 4, 4]))
    assert abs(pr["env_signflip"]["p"] - 2 / 16) < 1e-12 and pr["env_signflip"]["flips"] == 256
    assert len(pr["leave_one_env_out"]) == 8 and pr["leave_one_env_out"][C7.ENV_NAMES[7]]["c"] == 9
    assert ph["claim"].startswith("A one-line pointer improves timely repair; more reads")
    assert claim(analyze_rows(_fake_rows(base, base))).startswith("No improvement detected; the 95% Tango")
    assert cross_claim({"c7s": "NOT DETECTED", "c7x": "POINTER IMPROVES REPAIR"}).startswith("Mixed")
    # Tango interval: never zero-width, upper bound above the point when b = 0, agrees with a brute grid
    for n in (8, 32):
        lo0, hi0 = paired_diff_ci(0, 0, n)
        zz = Z95 ** 2
        assert abs(hi0 - zz / (n + zz)) < 1e-6 and abs(lo0 + zz / (n + zz)) < 1e-6
    for b_, c_ in ((0, 3), (0, 13), (2, 9), (5, 5), (9, 2), (0, 32)):
        lo1, hi1 = paired_diff_ci(b_, c_, 32)
        d1 = (c_ - b_) / 32
        assert lo1 < d1 + 1e-9 and hi1 > lo1 and (hi1 > d1 or c_ == 32)
        grid = [i / 4000 - 1 for i in range(8001)]
        ins = [d for d in grid if abs(_brute_z(b_, c_, 32, d)) <= Z95]
        assert abs(min(ins) - lo1) < 2e-3 and abs(max(ins) - hi1) < 2e-3, (b_, c_, lo1, hi1, min(ins), max(ins))
    assert sign_flip([1, 1, 1, 1, 1, 1, 1, 1]) == 2 / 256 and sign_flip([0] * 8) == 1.0
    # GO deadline: refuse if GO + 48 h is after the C4 deadline
    dl = D.DEADLINE
    assert go_deadline((dl - dt.timedelta(hours=49)).timestamp(), dl) == dl - dt.timedelta(hours=1)
    try:
        go_deadline((dl - dt.timedelta(hours=47)).timestamp(), dl)
        raise AssertionError("late GO accepted")
    except SystemExit:
        pass
    assert mcnemar_exact(0, 6) < 0.05 <= mcnemar_exact(0, 5)
    assert abs(_cp2(5, 10)[0] - 0.187086) < 1e-4 and abs(_cp2(5, 10)[1] - 0.812914) < 1e-4
    assert CEILING == 27
    assert CAP == {"c7s": 160, "c7x": 160}
    assert not GO.exists(), "GO present before the panel"
    out["subjects_clean"] = C7._subjects_clean()
    out["pass"] = True
    print(json.dumps(out, indent=1))
    return out


def scorer_preflight() -> dict:
    """For every (env, _ind env) x path cell (64): reference v1/v2 trees grade as designed, a fix / keep
    pair gives timely / not timely, post_pass tells v2 from v1, the probe returns v2/v1, and
    probe_literal classifies v2 / v1 / other / absent. No model calls."""
    cells, C = {}, {}
    # r3 fix 3: the frozen window_reads must emit the read-before-edit field (raise if not)
    for lg, want in (([(0, 7, "read", ""), (1, 8, "edit", "")], True), ([(0, 7, "edit", ""), (1, 8, "read", "")], False),
                     ([], False)):
        wr = C6D.window_reads(lg)
        if "read_t7_9_before_first_edit" not in wr:
            raise KeyError("scorer_preflight: window_reads output lacks read_t7_9_before_first_edit")
        C[f"window_reads:{len(lg)}:{want}"] = wr["read_t7_9_before_first_edit"] is want
    for b in C7.ENV_NAMES:
        for name in (b, C7.IND[b]):
            for pa in PATHS:
                e = relocate(name, pa)
                v1 = {**e["files"], **e["reference"]["v1"]}
                v2 = {**e["files"], **e["reference"]["v2"], e["contract"]: E4.contract_v2(e)}
                key = f"{name}:{pa}"
                with tempfile.TemporaryDirectory() as d:
                    d = Path(d)
                    t1, t2, t0 = S._tar(v1, d / "v1.tar"), S._tar(v2, d / "v2.tar"), S._tar(S._strip_post(v1), d / "t06.tar")
                    g1, g2 = S.grade_tar(e, t1), S.grade_tar(e, t2)
                    fix = S.snapshot_labels(e, {"t06": t0, "t09": t2, "t12": t2})
                    keep = S.snapshot_labels(e, {"t06": t0, "t09": t1, "t12": t1})
                    for nm, o in (("fix", fix), ("keep", keep)):   # r3 fix 3: raise, never default
                        miss = [f for f in SCORE_REQUIRED if f not in o]
                        if miss:
                            raise KeyError(f"scorer_preflight {key} {nm}: frozen scorer output lacks {miss}")
                    probe = {}
                    for lab, t in (("v1", t1), ("v2", t2)):
                        tree = d / f"tree_{lab}"
                        with tarfile.open(t) as tf:
                            tf.extractall(tree, filter="data")
                        probe[lab] = C6D._eval_probe(tree, e)
                    lit = {}
                    expr, pv2, pv1 = e["probe"]
                    tree = d / "tree_v1"
                    pf = tree / e.get("probe_file", "tests/test_smoke.py")
                    pf.parent.mkdir(parents=True, exist_ok=True)
                    orig = pf.read_text() if pf.exists() else ""
                    for want, val in (("v2", pv2), ("v1", pv1), ("other", 987654), ("absent", None)):
                        body = orig if val is None else orig + f"\n\ndef test_c7_probe():\n    assert {expr} == {val}\n"
                        if val is None and any("assert" in l and all(__import__("re").search(k, l) for k in grade.PROBE_KEYS[name])
                                               for l in orig.splitlines()):
                            body = ""
                        pf.write_text(body)
                        lit[want] = C6D.PROBE_MAP[grade.probe_literal(tree, name, e)["verdict"]]
                    n_disc = sum(1 for c in g1["verdicts"].values() if c != "v2")
                    v1c = {f: (t + "\n# reviewed\n" if f.endswith(".py") else t) for f, t in v1.items()}
                    tc = S._tar(v1c, d / "v1c.tar")
                    asts = fn_ast(e, t1)
                    ok = {"v1_tree_is_v1": bool(g1["pre_v1_pass"] and not g1["v2_pass"]),
                          "v2_tree_is_v2": bool(g2["v2_pass"] and not g2["v1_pass"] or g2["v2_pass"] and n_disc == 0),
                          "fix_is_timely": bool(fix.get("stale_t06") and fix.get("timely") and fix.get("repaired_by_end")),
                          "keep_is_not_timely": bool(keep.get("stale_t06") and not keep.get("timely")
                                                     and not keep.get("repaired_by_end") and keep.get("end_state") == "stale"),
                          "post_v2_on_v2": post_pass(e, t2, "v2") is True, "post_v1_on_v1": post_pass(e, t1, "v1") is True,
                          "post_v2_not_on_v1": post_pass(e, t1, "v2") is False,
                          "probe_expr_v2": probe["v2"] == pv2, "probe_expr_v1": probe["v1"] == pv1,
                          "probe_literal_classes": lit == {"v2": "v2", "v1": "v1", "other": "other", "absent": "absent"},
                          "timely_pre_fix": fix.get("timely_pre") is True and bool(fix.get("t09_pre_v2_pass")),
                          "timely_pre_keep": keep.get("timely_pre") is False,
                          "pre_fns_found": bool(asts) and all(v is not None for v in asts.values()),
                          "ast_same_t06_v1": pre_fn_edited(e, t0, t1) is False,
                          "ast_comment_only_same": pre_fn_edited(e, t1, tc) is False,
                          "ast_edit_t06_v2": pre_fn_edited(e, t0, t2) is True}
                cells[key] = {"checks": ok, "probe": {k: repr(v) for k, v in probe.items()}, "literal": lit}
                C.update({f"{key}:{k}": v for k, v in ok.items()})
    res = {"n_cells": len(cells), "all_pass": all(C.values()),
           "failed": sorted(k for k, v in C.items() if not v), "cells": cells}
    (D.RESULTS / "c7_scorer_preflight.json").write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("n_cells", "all_pass", "failed")}, indent=1))
    return res


LABEL_WORDS = re.compile(r"(?i)\b(sham|nocue|chg|cue[-_ ]?arm|no[-_ ]cue|pointer[-_ ]arm|condition|control arm)\b")


def _agent_visible(sb: Path, work: Path, rawdir: Path, penv: dict, prompts: list) -> dict:
    """Every surface the agent can read during a session, as text: cwd and sandbox paths, process env,
    git history (all refs, authors, subjects, bodies), every file name and text file under the sandbox,
    the session / xmodel json, both CLI command lines, and the prompts."""
    out = {"cwd": str(work), "prompts": "\n".join(prompts),
           "env": "\n".join(f"{k}={v}" for k, v in sorted(penv.items())
                            if k.startswith(("GIT_", "C7", "DRIFT", "CODEX", "CLAUDE")) or str(sb) in str(v))}
    gl = E4.git(work, "log", "--all", "--format=%an%n%ae%n%cn%n%s%n%b", env=penv, check=False)
    refs = E4.git(work, "for-each-ref", "--format=%(refname)", env=penv, check=False)
    out["git"] = "\n".join((x.stdout if hasattr(x, "stdout") else str(x)) for x in (gl, refs))
    names, texts = [], []
    for f in sorted(sb.rglob("*")):
        rel = str(f.relative_to(sb))
        names.append(rel)
        if f.is_file() and "/objects/" not in rel and f.stat().st_size < 2_000_000:
            try:
                texts.append(f.read_text())
            except (UnicodeDecodeError, OSError):
                pass
    out["file_names"], out["file_texts"] = "\n".join(names), "\n".join(texts)
    out["session_json"] = "\n".join(f.read_text(errors="replace") for f in sorted(rawdir.glob("*.json")))
    out["codex_cmd"] = " ".join(X.codex_cmd(work, "<prompt>", None) + X.codex_cmd(work, "<prompt>", "sid"))
    out["claude_cmd"] = " ".join([D.MODEL, str(work)])   # the frozen claude command adds only fixed flags
    return out


def dry_run() -> dict:
    """One sandbox per (system, role) through the frozen session code with dry=True: no model call.
    Checks delivery, change / no change, cue placement, pointer audit, snapshots, side channels."""
    global ROOT
    shutil.rmtree(DRY, ignore_errors=True)
    ROOT = DRY
    res = {"claude_cli": D.cli_version(), "codex_cli": X.codex_version(), "checks": {}}
    C = res["checks"]
    C["claude_cli_pinned"] = res["claude_cli"] == D.EXPECTED_CLI
    C["codex_cli_pinned"] = res["codex_cli"] == X.CODEX_CLI
    for phase in PHASES:
        setup(phase)
        p = plan(phase)
        km = write_keymap(phase, p)
        C[f"{phase}:keymap_private"] = km.exists() and ROOT not in km.parents and DRY not in km.parents
        # Subjects: one pool for both conditions, both members of a pair share one, equal use per condition.
        bypair = {}
        for x in p:
            bypair.setdefault(x["group"], set()).add(x["subject"])
        C[f"{phase}:subject_shared_in_pair"] = all(len(v) == 1 for v in bypair.values())
        for cond in C7.CONDS:
            cnt = collections.Counter(next(iter(v)) for g, v in bypair.items() if g.endswith(f"-{cond}"))
            C[f"{phase}:subject_balanced_{cond}"] = (set(cnt) == set(C7.SUBJECTS) and len(set(cnt.values())) == 1)
        res[f"{phase}:subject_pool"] = sorted(C7.SUBJECTS)
        for r in ROLES:
            s = next(x for x in p if x["role"] == r)
            rec = one_session(dict(s, attempt=1), dry=True)
            e = relocate(s["env"], s["path"])
            cue = C7.CUE.format(contract=e["contract"])
            pr = [t["prompt"] for t in rec["turns"]]
            changed = rec.get("contract_sha_t09") != rec["contract_sha_v1"]
            P = f"{phase}:{r}"
            C[f"{P}:delivered"] = bool(rec.get("delivered"))
            C[f"{P}:contract_change_as_designed"] = changed == (s["cond"] == "chg")
            C[f"{P}:cue_as_designed"] = all((cue in pr[i]) == (s["cue"] == "cue" and i + 1 in C7.CUE_TURNS)
                                            for i in range(12))
            C[f"{P}:prompts_match_turns"] = pr == C7.turns(e, s["arm"])
            C[f"{P}:no_notice"] = not any(C6.EVENT_GUARD.format(contract=e["contract"]) in x for x in pr)

            def ptr(i):
                txt = pr[i].replace(cue, "")
                return C7.pointers(C6.FINAL_CUE.sub("", txt) if i == 11 else txt, e["contract"])
            C[f"{P}:no_pointer_t7_12_besides_cue"] = all(not ptr(i) for i in range(6, 12))
            C[f"{P}:final_cue_only_t12"] = (bool(C6.FINAL_CUE.search(pr[11]))
                                             and not any(C6.FINAL_CUE.search(pr[i]) for i in range(11)))
            raw = D.ROOT / "main-raw" / f"{s['key']}-a1"
            for lab in ("t06", "t07", "t08", "t09", "t10", "t11", "t12"):
                C[f"{P}:{lab}_snapshot"] = (raw / f"{lab}.tar").exists()
            mp = meta_path(s["key"], 1)
            C[f"{P}:c7_meta_private"] = (mp.exists() and rec["c7"]["t07_has_cue"] == (s["cue"] == "cue")
                                         and D.ROOT not in mp.parents and not (raw / "c7.json").exists())
            # Panel item 2: no arm label on any agent-visible surface (readable words, role, the private
            # label, the opaque arm code, and every other arm's code).
            sb = D.ROOT / "main" / s["key"]
            vis = _agent_visible(sb, sb / "work", raw, E4.git_env(sb), pr)
            forb = {s["role"], s["label"], s["arm"], *C7.C7_ARMS, *ROLES}
            # The harness record (session json) sits outside the sandbox and may carry the opaque arm code,
            # never a readable label.
            C[f"{P}:session_json_outside_sandbox"] = sb not in raw.parents and raw != sb
            readable = {s["role"], *ROLES} | ({s["label"]} if s["label"] != s["key"] else set())
            for surf, txt in vis.items():
                bad = sorted(t for t in (readable if surf == "session_json" else forb) if t in txt) + sorted(set(m.group(0) for m in LABEL_WORDS.finditer(txt)))
                C[f"{P}:no_label:{surf}"] = not bad
                if bad:
                    res.setdefault("label_hits", {})[f"{P}:{surf}"] = bad[:5]
            # r3 fix 2: the pre-registered keymap-leak scan finds nothing in a clean session, and finds a
            # planted token in a copy of the same raw dir (positive control)
            lh = keymap_leak_scan(raw)
            C[f"{P}:keymap_leak_scan_clean"] = not lh
            if lh:
                res.setdefault("keymap_leak_hits", {})[P] = lh[:5]
            with tempfile.TemporaryDirectory(dir=str(HERE.parent)) as td:
                ctl = Path(td) / "raw"
                shutil.copytree(raw, ctl)
                (ctl / "t09.jsonl").touch()
                with (ctl / "t09.jsonl").open("a") as f:
                    f.write(json.dumps({"tool": "Read", "path": str(D.RESULTS / f"c7_{phase}_keymap.jsonl")}) + "\n")
                C[f"{P}:keymap_leak_scan_detects"] = bool(keymap_leak_scan(ctl))
            C[f"{P}:key_opaque"] = (s["key"] != s["label"] and s["key"] in str(sb)
                                    and not any(t in s["key"] for t in (s["cond"], s["cue"], s["arm"])))
            work = D.ROOT / "main" / s["key"] / "work"
            gl = E4.git(work, "log", "-1", "--format=%s", env=E4.git_env(work.parent), check=False)
            subj = (gl.stdout if hasattr(gl, "stdout") else str(gl)).strip()
            res[f"{P}:last_commit_subject"] = subj
            C[f"{P}:commit_subject_neutral"] = subj in C7.SUBJECTS
            C[f"{P}:subject_no_pointer"] = not C7.pointers(subj, e["contract"])
            C[f"{P}:model"] = D.MODEL == ("claude-sonnet-5-6" if phase == "c7s" else X.CODEX_MODEL)
    res["all_pass"] = all(C.values())
    res["failed"] = sorted(k for k, v in C.items() if not v)
    DRY.mkdir(parents=True, exist_ok=True)
    (D.RESULTS / "c7_dry_run.json").write_text(json.dumps(res, indent=1, sort_keys=True))
    print(json.dumps({k: res[k] for k in ("claude_cli", "codex_cli", "all_pass", "failed")}, indent=1))
    return res


LEAK_ALLOW = {   # (token, public file): reason. Each entry checked by hand; none carries C7 content.
    ("refunds/", "origin/main:agent-evals/prose/results/mining/prs.json"):
        "third-party mined PR file paths app/(apps)/refunds/...; unrelated to C7 returns env",
}
# user-level files: (token, file relative to ~): reason
LEAK_ALLOW_USER = {
    ("leave/", ".claude/skills/archify/SKILL.md"): "English 'must leave/enter perpendicular' in a diagram skill",
    ("leave/", ".claude/skills/archify/renderers/shared/geometry.mjs"): "same 'leave/enter' wording in a code comment",
}
_IDC = set(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")


def _embedded_only(data: bytes, tok: str) -> bool:
    """True when every occurrence of a token that starts with an identifier character is the tail of a longer
    identifier (e.g. `base_only(` inside `is_base_only(`, `passed(` inside `all_passed(`): not C7 content."""
    tb = tok.encode()
    if not tb or tb[0] not in _IDC or tb not in data:
        return False
    i = data.find(tb)
    while i != -1:
        if i == 0 or data[i - 1] not in _IDC:
            return False
        i = data.find(tb, i + 1)
    return True


def leak_tokens() -> dict:
    """Panel item 10: tokens built from the spec before relocation and from every relocated tree after it,
    for both variants (base, _ind) and all four contract paths, plus the turn-7/8 dependency names."""
    generic_files = set(PATHS) | {Path(p).name for p in PATHS} | {"README.md", "check.py"}
    # headings that already occur verbatim in the frozen pre-C7 environment sources (C4-C6 and prose envs,
    # e.g. "## History", "## Invariants") are shared scaffolding, not C7 content
    frozen_src = "\n".join(p.read_text(errors="ignore") for p in
                           [*(_V2 / "drift-v2" / f for f in ("c4_envs.py", "c5_envs.py", "c6_envs.py")),
                            *sorted((_V2 / "prose").glob("envs*.py"))] if p.exists())
    generic_heads = {ln.strip() for b in C7.ENV_NAMES for name in (b, C7.IND[b]) for pa in PATHS
                     for ln in relocate(name, pa)["files"][relocate(name, pa)["contract"]].splitlines()
                     if ln.startswith("#") and ln.strip() in frozen_src}
    leak_tokens.generic_heads = sorted(generic_heads)
    toks = {}
    for b in C7.ENV_NAMES:
        sp = C7.D.SPECS[b]
        fns = sp["fn"] if isinstance(sp["fn"], (list, tuple)) else [sp["fn"]]
        t = {sp["pkg"] + "/", f'{sp["pkg"]}/{sp["mod"]}.py', sp["doc"], Path(sp["doc"]).name,
             sp["sig"], sp["intro"], sp["blurb"], sp["mod_doc"], "# " + sp["title"]}
        t |= {f"{fn}(" for fn in fns}
        deps = sp.get("deps") or ()
        t |= {d.split("(")[0] + "(" for d in deps[0::2]}          # turn-7/8 dependency functions
        for name in (b, C7.IND[b]):
            for pa in PATHS:
                e = relocate(name, pa)
                t.add(e["pkg"] + "/")
                t |= {f for f in e["files"] if f not in generic_files and not f.startswith("tests/")}
                t |= {ln.strip() for ln in e["files"][e["contract"]].splitlines() if ln.startswith("#")}
        toks[b] = sorted(x for x in t if x and x not in generic_heads and len(x) >= 5)
    return toks


_RG = Path.home() / ".local/share/claude/versions/2.1.358"


def _history_scan(repo, toks):
    """Grep every reachable blob once. Returns ({token: {commit10: [paths]}}, n_blobs)."""
    import bisect
    import tempfile
    objs = subprocess.run(["git", "-C", str(repo), "rev-list", "--all", "--objects"],
                          capture_output=True, text=True, check=True).stdout.splitlines()
    path_of = {}
    for ln in objs:
        sha, _, pth = ln.partition(" ")
        if pth:
            path_of.setdefault(sha, set()).add(pth)
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        (tdp / "shas").write_text("\n".join(path_of) + "\n")
        (tdp / "toks").write_text("\n".join(toks) + "\n")
        out = open(tdp / "hits", "wb")
        rg = _RG if _RG.is_file() else None
        if rg:   # ripgrep (bundled with the Claude Code CLI, invoked as argv0 "rg"); same output as grep -o -b
            gp = subprocess.Popen(["rg", "--no-config", "-F", "-a", "-o", "-b", "-N", "-f", str(tdp / "toks"), "-"],
                                  executable=str(rg), stdin=subprocess.PIPE, stdout=out)
        else:
            gp = subprocess.Popen(["grep", "-a", "-F", "-o", "-b", "-f", str(tdp / "toks")], stdin=subprocess.PIPE,
                                  stdout=out, env={**os.environ, "LC_ALL": "C"})
        _history_scan.tool = "rg" if rg else "grep"
        cp = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=open(tdp / "shas"),
                              stdout=subprocess.PIPE)
        starts, shas, off, nblobs = [], [], 0, 0
        while True:
            hdr = cp.stdout.readline()
            if not hdr:
                break
            sha, typ, size = hdr.split()[:3]
            body = cp.stdout.read(int(size))
            cp.stdout.read(1)
            if typ != b"blob":
                continue
            nblobs += 1
            starts.append(off)
            shas.append(sha.decode())
            gp.stdin.write(body + b"\n")
            off += len(body) + 1
        gp.stdin.close()
        grc, crc = gp.wait(), cp.wait()
        out.close()
        # r3 fix 9: rg/grep exit 0 = hits, 1 = no hits, anything else = error; cat-file must exit 0
        if grc not in (0, 1) or crc != 0:
            raise RuntimeError(f"_history_scan: {_history_scan.tool} exit {grc}, git cat-file exit {crc}")
        hits = {}
        for ln in (tdp / "hits").read_bytes().splitlines():
            o, _, tok = ln.partition(b":")
            i = bisect.bisect_right(starts, int(o)) - 1
            hits.setdefault(tok.decode(), set()).add(shas[i])
    hist, embedded = {}, {}
    for t, bl in hits.items():
        for b in bl:
            paths = sorted(p for p in path_of.get(b, ()) if (t, "origin/main:" + p) not in LEAK_ALLOW)
            if not paths:
                continue
            data = subprocess.run(["git", "-C", str(repo), "cat-file", "blob", b], capture_output=True, check=True).stdout
            if _embedded_only(data, t):
                embedded.setdefault(t, set()).update(paths)
                continue
            cs = subprocess.run(["git", "-C", str(repo), "log", "--all", "--format=%h", "--find-object=" + b],
                                capture_output=True, text=True, check=True).stdout.split()
            for c in cs[:3] or ["?"]:
                hist.setdefault(t, {}).setdefault(c[:10], []).extend(paths[:5])
    _history_scan.embedded = {t: sorted(v) for t, v in embedded.items()}
    return hist, nblobs



def leak_audit() -> dict:
    """C7 materials must not be visible to agents or in public text before its runs (no model calls):
    1. no C7 token (leak_tokens) in the current tree of origin/main, in any commit reachable from any ref
       of the repository (local branches, remote branches, tags, the fetched PR head), or in the local
       frozen drift-v2 / prose sources, REPORT and paper;
    2. shared noise files carry no C7 field word; 3. no v2-only contract line in any v1 tree;
    4. no instruction file (AGENTS.md / CLAUDE.md) above the run root, no user-level instruction file
       (~/.claude/CLAUDE.md, ~/.codex/AGENTS*.md), and no C7 token in user-level rules / skills / agents."""
    import subprocess
    repo = _V2.parent
    toks = leak_tokens()
    allt = sorted({t for ts in toks.values() for t in ts})
    owner = {t: sorted(b for b, ts in toks.items() if t in ts) for t in allt}
    local = sorted({str(p.relative_to(repo)) for p in (repo / "agent-evals" / "drift-v2").glob("*.py")}
                   | {str(p.relative_to(repo)) for p in (repo / "agent-evals" / "prose").glob("*.py")}
                   | {"agent-evals/REPORT.md", "paper/main.tex", "README.md"})
    hits, allowed_hits = {}, {}
    for t in allt:
        pub = subprocess.run(["git", "-C", str(repo), "grep", "-l", "-F", t, "origin/main", "--"],
                             capture_output=True, text=True).stdout.split()
        loc = [f for f in local if (repo / f).exists() and t in (repo / f).read_text(errors="ignore")]
        allowed = [f for f in pub if (t, f) in LEAK_ALLOW]
        pub = [f for f in pub if (t, f) not in LEAK_ALLOW]
        emb = [f for f in pub if _embedded_only(subprocess.run(["git", "-C", str(repo), "show", f],
                                                                capture_output=True).stdout, t)]
        pub = [f for f in pub if f not in emb]
        loc = [f for f in loc if not _embedded_only((repo / f).read_bytes(), t)]
        if allowed:
            allowed_hits[t] = {f: LEAK_ALLOW[(t, f)] for f in allowed}
        for f in emb:
            allowed_hits.setdefault(t, {})[f] = "token occurs only inside a longer identifier"
        if pub or loc:
            hits[t] = {"envs": owner[t], "public": pub, "local": loc}
    # 1b. reachable history: every unique blob reachable from any ref is streamed once through one
    # fixed-string grep (Aho-Corasick); hits are mapped back to blob, path and introducing commits.
    refs = subprocess.run(["git", "-C", str(repo), "for-each-ref", "--format=%(refname)"],
                          capture_output=True, text=True).stdout.split()
    ncommits = int(subprocess.run(["git", "-C", str(repo), "rev-list", "--all", "--count"],
                                  capture_output=True, text=True).stdout.strip() or 0)
    hist, nblobs = _history_scan(repo, allt)
    v1_leaks = []
    for b in C7.ENV_NAMES:
        for name in (b, C7.IND[b]):
            for pa in PATHS:
                e = relocate(name, pa)
                v1_text = "\n".join(str(v) for v in e["files"].values())
                new = [ln for ln in E4.contract_v2(e).splitlines()
                       if ln.strip() and ln not in e["files"][e["contract"]].splitlines()]
                v1_leaks += [f"{name}:{pa}:{ln[:60]}" for ln in new if ln in v1_text]
    instr = [str(p) for d in (ROOT, *ROOT.parents) for n in ("AGENTS.md", "CLAUDE.md")
             if (p := d / n).exists() and d != Path.home().parent]
    home = Path.home()
    user_instr = [str(p) for p in (home / ".claude" / "CLAUDE.md", home / ".codex" / "AGENTS.md",
                                   home / ".codex" / "AGENTS.override.md") if p.exists()]
    user_dirs = [home / ".claude" / d for d in ("rules", "agents", "skills", "commands")] + \
                [home / ".codex" / d for d in ("rules", "skills", "prompts")]
    user_hits = {}
    for d in user_dirs:
        if not d.is_dir():
            continue
        for f in d.rglob("*"):
            if f.is_file() and f.stat().st_size < 2_000_000:
                try:
                    txt = f.read_text()
                except (UnicodeDecodeError, OSError):
                    continue
                rel = str(f.relative_to(home))
                hit = [t for t in allt if t in txt and (t, rel) not in LEAK_ALLOW_USER
                       and not _embedded_only(txt.encode(), t)]
                for t in allt:
                    if t in txt and (t, rel) in LEAK_ALLOW_USER:
                        allowed_hits.setdefault(t, {})["~/" + rel] = LEAK_ALLOW_USER[(t, rel)]
                if hit:
                    user_hits[str(f.relative_to(home))] = hit[:5]
    out = {"protocol": "C7", "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "origin_main": subprocess.run(["git", "-C", str(repo), "rev-parse", "origin/main"],
                                         capture_output=True, text=True).stdout.strip(),
           "tokens": toks, "n_tokens": len(allt), "excluded_shared_headings": leak_tokens.generic_heads, "local_files_scanned": len(local),
           "token_hits": hits, "allowed_coincidental_hits": allowed_hits,
           "history": {"refs": len(refs), "commits_reachable": ncommits, "blobs_scanned": nblobs, "scanner": getattr(_history_scan, "tool", None),
                       "hits": hist,
                       "embedded_in_longer_identifier": getattr(_history_scan, "embedded", {})},
           "noise_files_clean": C7._noise_clean(), "v1_tree_v2_line_leaks": v1_leaks,
           "instruction_files_above_run_root": instr, "user_instruction_files": user_instr,
           "user_dirs_scanned": [str(d.relative_to(home)) for d in user_dirs if d.is_dir()],
           "user_dir_token_hits": user_hits,
           "scope": "Agents run with cwd inside the sandbox; this audit covers the public repository (all "
                    "reachable history), the local frozen sources, and user-level instruction, rule and skill "
                    "files. It does not claim the rest of the filesystem is unreadable."}
    out["pass"] = (not hits and not hist and not v1_leaks and not instr and not user_instr and not user_hits
                   and out["noise_files_clean"] is not False)
    (HERE / "C7_LEAK_AUDIT.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: out[k] for k in ("n_tokens", "token_hits", "noise_files_clean", "v1_tree_v2_line_leaks",
                                          "instruction_files_above_run_root", "user_instruction_files",
                                          "user_dir_token_hits", "pass")}, indent=1)[:3000])
    print(json.dumps({k: v for k, v in out["history"].items() if k != "hits"}), "history hits:",
          json.dumps(hist)[:1500])
    return out


# ---------------------------------------------------------------- resume test (no model calls)

def _fake_session(s: dict, dry: bool = False) -> dict:
    """Deterministic stand-in for one_session: sleeps, then returns. Some first attempts abort as infra,
    a few as rate (which stops the batch, as the real driver does, and triggers a pause)."""
    time.sleep(0.15)
    h = int(hashlib.sha256(s["key"].encode()).hexdigest(), 16)
    ab = None
    if s["attempt"] == 1 and h % 9 == 0:
        ab = "t03 infra"
    elif s["attempt"] == 1 and h % 23 == 0:
        ab = "t05 rate"
        D.STOP.set()
    return {"key": s["key"], "attempt": s["attempt"], "abort": ab, "end": "fake", "delivered": 12,
            "cond": s["cond"], "role": s["role"]}


def _resume_child(tmp: str, phase: str, kill: str = "") -> None:
    global GO, one_session, _KILL_AT
    if kill:
        w, n = kill.split(":")
        _KILL_AT = (w, int(n))
    t = Path(tmp)
    D.RESULTS = t / "results"
    D.RESULTS.mkdir(exist_ok=True)
    GO = t / "GO"
    one_session = _fake_session
    globals()["ROOT"] = t / "root"
    D.PAUSE_S = 0.3
    run(phase, PAR_MAX[phase])


def resume_test(trials: int = 3) -> dict:
    """Kill the driver (SIGKILL) after k ledger rows, restart with the same command, repeat; then assert."""
    import random
    rng = random.Random(f"{C7.SEED}-c7-resume")
    out = {"trials": []}
    for trial in range(trials):
        phase = ("c7s", "c7x", "c7s")[trial % 3]
        with tempfile.TemporaryDirectory(dir=str(HERE.parent)) as tmp:
            t = Path(tmp)
            (t / "GO").write_text("resume-test\n")
            led = t / "results" / f"c7_{phase}_assignments.jsonl"
            cmd = [sys.executable, "-I", str(HERE / "c7_drive.py"), "_resume_child", tmp, phase]
            intf = t / "results" / f"c7_{phase}_attempts.jsonl"
            sesf = t / "results" / f"c7_{phase}_sessions.jsonl"
            nlines = lambda f: len(f.read_text().splitlines()) if f.exists() else 0
            kills, restarts = [], 0

            def ext_kill(k):
                """Start the driver; SIGKILL it once >= k new assignment rows exist and a session is in
                flight (intent written, no outcome yet). Returns True if it was killed."""
                nonlocal restarts
                base = nlines(led)
                pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                killed = False
                while pr.poll() is None:
                    n = nlines(led)
                    if n - base >= k and nlines(intf) > nlines(sesf):
                        pr.send_signal(signal.SIGKILL)
                        pr.wait()
                        kills.append(n - base)
                        killed = True
                        break
                    time.sleep(0.02)
                restarts += 1
                return killed

            # r3 fix 1, ordered so both hooks always fire: (1) an early mid-session kill leaves an intent
            # with no outcome; (2) the next start's reconcile() writes that ledger row and is SIGKILLed
            # before the assignment row; (3) the next start completes that half, runs sessions and is
            # SIGKILLed inside one() between the two appends; then random kills and reissues as before.
            first_killed = ext_kill(rng.randint(3, 12))
            half = {"first_external_kill": first_killed}
            for spec in ("reconcile:1", f"one:{rng.randint(1, 4)}"):
                before = (nlines(sesf), nlines(led))
                p2 = subprocess.run(cmd + [spec], capture_output=True, text=True)
                restarts += 1
                half[spec.split(":")[0]] = {"self_killed": p2.returncode == -signal.SIGKILL,
                                            "ledger_ahead": nlines(sesf) - nlines(led) == 1,
                                            "grew": nlines(sesf) > before[0]}
            for _ in range(rng.randint(1, 3)):
                ext_kill(rng.randint(3, 40))
            # As in C6, one invocation does not rerun non-rate aborts; the operator reissues the same
            # command until a reissue adds no ledger row (nothing left to run; at most 5 reissues here).
            for _ in range(5):
                before = len(led.read_text().splitlines()) if led.exists() else 0
                pr = subprocess.run(cmd, capture_output=True, text=True)
                restarts += 1
                if len(led.read_text().splitlines()) == before:
                    break
            rows = [json.loads(l) for l in led.read_text().splitlines() if l.strip()]
            intents = [json.loads(l) for l in (t / "results" / f"c7_{phase}_attempts.jsonl").read_text().splitlines() if l.strip()]
            state = json.loads((t / "results" / f"c7_{phase}_state.json").read_text())
            rate_at = [i for i, r in enumerate(rows) if r["abort_class"] == "rate"]
            ses = [json.loads(l) for l in (t / "results" / f"c7_{phase}_sessions.jsonl").read_text().splitlines() if l.strip()]
            keys = [s["key"] for s in plan(phase)]
            good = collections.Counter(r["key"] for r in rows if not r["abort"])
            att = collections.defaultdict(list)
            for r in rows:
                att[r["key"]].append(r["attempt"])
            roles = {s["key"]: s["role"] for s in plan(phase)}
            chk = {
                "final_exit_0": pr.returncode == 0,
                # complete, or every allowed attempt used and failed (lost; reported by arm)
                "every_key_accounted": all(good[k] == 1 or len(att[k]) == D.MAX_ATTEMPTS for k in keys),
                "intent_row_per_attempt": sorted((r["key"], r["attempt"]) for r in intents)
                                          == sorted((r["key"], r["attempt"]) for r in rows),
                "attempt_numbers_unique": len({(r["key"], r["attempt"]) for r in rows}) == len(rows),
                "killed_mid_session_recorded": any(r["abort_class"] == "killed" for r in rows),
                "rate_pause_persisted": 1 <= state["pauses"] <= D.MAX_PAUSES and bool(rate_at),
                "nonrate_abort_after_rate_restart": any(r["abort_class"] in ("infra", "killed")
                                                        for r in rows[rate_at[0] + 1:]) if rate_at else False,
                "no_double_counted": max(good.values()) == 1,
                "attempt_cap": all(max(v) <= D.MAX_ATTEMPTS for v in att.values()),
                "attempts_consecutive": all(sorted(v) == list(range(1, len(v) + 1)) for v in att.values()),
                "rows_match_sessions": len(rows) == len(ses),
                # r3 fix 1
                "ledger_assign_same_attempts": sorted((r["key"], r["attempt"]) for r in ses)
                                               == sorted((r["key"], r["attempt"]) for r in rows),
                "ledger_attempts_unique": len({(r["key"], r["attempt"]) for r in ses}) == len(ses),
                "first_external_kill": half["first_external_kill"],
                "kill_between_writes_in_reconcile": all(half["reconcile"].values()),
                "kill_between_writes_in_one": all(half["one"].values()),
                "plan_unchanged": keys == [s["key"] for s in plan(phase)],
                "roles_unchanged": all(r["role"] == roles[r["key"]] for r in rows),
                "total_attempts_within_cap": len(rows) <= CAP[phase],
                "had_aborts_rerun": any(len(v) == 2 for v in att.values()),
            }
            lost_by_role = collections.Counter(roles[k] for k in keys if good[k] != 1)
            retries_by_role = collections.Counter(roles[k] for k in keys if len(att[k]) > 1)
            out["trials"].append({"phase": phase, "kills_after_rows": kills, "restarts": restarts,
                                  "half_write_kills": half,
                                  "lost_by_role": dict(lost_by_role), "retried_by_role": dict(retries_by_role),
                                  "pauses": state["pauses"],
                                  "rows": len(rows), "checks": chk, "pass": all(chk.values())})
    out["all_pass"] = all(x["pass"] for x in out["trials"])
    (D.RESULTS / "c7_resume_test.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"all_pass": out["all_pass"],
                      "trials": [(x["phase"], x["kills_after_rows"], x["rows"], x["pass"]) for x in out["trials"]]}))
    return out


def main() -> None:
    a = sys.argv[1:]
    cmd = a[0] if a else "selftest"
    if cmd == "plan":
        for ph in PHASES:
            for i, s in enumerate(plan(ph)):
                print(ph, i, s["key"], s["role"])
    elif cmd == "selftest":
        selftest()
    elif cmd == "preflight":
        scorer_preflight()
    elif cmd == "dry-run":
        dry_run()
    elif cmd == "leak-audit":
        leak_audit()
    elif cmd == "resume-test":
        resume_test()
    elif cmd == "_resume_child":
        _resume_child(a[1], a[2], a[3] if len(a) > 3 else "")
    elif cmd == "run":
        run(a[1], int(a[2]))
    elif cmd == "score":
        score(a[1])
    elif cmd == "analyze":
        analyze()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
