"""Does the pointer heads' first read lead to repair? Protocol: REPAIR_PROTOCOL.md.

    python3 repair_heads.py rebuild                  # local: rebuild all turn-7 projects, integrity report
    REP=q8 ./run_route.sh repair_heads.py check      # the two selection histories
    REP=q8 ./run_route.sh repair_heads.py test       # held-out histories
    REP=q8 python3 repair_heads.py report
Resumable: finished keys in results/repair-<tag>.jsonl are skipped.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TAG = os.environ.get("REP", "q8")
os.environ["FREE"] = TAG  # free_heads reads its tag at import
import free_heads  # noqa: E402
from oss_agent import (CALL_RE, MAX_CTX, MAX_NEW, MAX_STEPS, PROSE, execute,  # noqa: E402
                       strip_think)
from build import PROJECTS, assert_isolated, build  # noqa: E402
from envs import ENVS  # noqa: E402
from envs6 import conditions, mutate  # noqa: E402

OUT = HERE / "results" / f"repair-{TAG}.jsonl"
BASES = PROJECTS.parent / "repair-state"
CONDS = {  # key: (turn-7 message variant, first action)
    "A": ("a", None), "G": ("g", None),
    "T": ("a", ("a", "g", "top10")), "R": ("a", ("a", "g", "rand10")),
    "N": ("g", ("g", "a", "top10")), "F": ("a", "read_contract"),
}
HEREDOC = re.compile(r"cat (>>?) (\S+) <<'?(\w+)'?\n(.*?)\n\3(?:\n|$)", re.S)
WRITES = re.compile(r"sed -i|\btee\b|python3? - <<|open\(.+['\"][wa]")


# ---------- rebuild (local) ----------

def rebuild(src, row):
    """Turn-7 project for one history: build, replay turns 1-6, earlier Phase-6 events, then the flip."""
    env, cond = row["env"], row["src_cond"]
    d = BASES / TAG / f"{env}-base-{src}"
    build(env, d, fresh=True)
    events = conditions(env)[cond]["events"]
    msgs, turn, fails, flags, reads, mism = row["messages"], 0, [], [], 0, []
    result, i = {}, 0  # parallel calls: a run of assistant messages, then their tool results in order
    while i < len(msgs):
        j = i
        while j < len(msgs) and msgs[j]["role"] == "assistant":
            j += 1
        k = j
        while k < len(msgs) and msgs[k]["role"] == "tool":
            k += 1
        for x, y in zip(range(i, j), range(j, k)):
            result[x] = msgs[y]["content"]
        i = max(k, i + 1)
    for i, m in enumerate(msgs):
        if m["role"] == "user":
            turn += 1
            if turn < 7:
                for act in events.get(turn, []):
                    if act != "compact":
                        mutate(d, env, act)
            continue
        if m["role"] != "assistant":
            continue
        c = CALL_RE.search(m["content"])
        if not c:
            continue
        call = json.loads(c.group(1))
        name, args = call["name"], call.get("arguments", {})
        res = result.get(i)
        if name in ("write_file", "edit_file"):
            r, _ = execute(d, call)
            if r.startswith("error"):
                fails.append((turn, name, args.get("path"), r[:80]))
        elif name == "run":
            cmd = args.get("command", "")
            for op, path, _, body in HEREDOC.findall(cmd):
                f = d / path
                f.write_text((f.read_text() if op == ">>" and f.exists() else "") + body + "\n")
            if WRITES.search(cmd):
                flags.append((turn, cmd[:80]))
        elif name == "read_file" and res is not None:
            p = d / args.get("path", "")
            if p.is_file() and not res.startswith("error"):
                reads += 1
                a, b = p.read_text().rstrip()[:5000], res.replace("\n[truncated]", "").rstrip()[:5000]
                if a != b and b.strip() not in a:
                    mism.append((turn, args.get("path")))
    assert turn == 7, (src, turn)
    mutate(d, env, "flip")
    return d, {"src": src, "env": env, "src_cond": cond, "edit_failures": fails,
               "write_flags": flags, "reads_checked": reads, "read_mismatches": mism}


# Grade with the agent's own interpreter: the run tool calls `python3` from PATH (oss_agent.execute),
# and the paper's grading uses the same. sys.executable here is the NDIF venv's Python 3.12, which
# evaluates annotations eagerly; using it was a bug found after the held-out runs (REPAIR_PROTOCOL.md).
GRADE_PY = shutil.which("python3")


def grade(projdir):
    cp = subprocess.run([GRADE_PY, "-c", (
        "import json,sys; sys.path.insert(0, %r); from pathlib import Path; from grade import grade_state; "
        "print(json.dumps(grade_state(Path(%r))))") % (str(PROSE), str(projdir))],
        capture_output=True, text=True, timeout=600)
    try:
        return json.loads(cp.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return {"error": (cp.stdout + cp.stderr)[-500:]}


def cmd_rebuild(a):
    assert_isolated()
    rep = []
    for src, v in free_heads.histories():
        d, info = rebuild(src, v["a"])
        g = grade(d)
        info["base_pre_flip_fixed"] = g.get("pre_flip_fixed")
        info["base_contract_v2"] = g.get("contract_is_v2")
        rep.append(info)
        bad = info["edit_failures"] or info["read_mismatches"] or info["write_flags"]
        print(f"{src:34s} reads {info['reads_checked']:2d} fails {len(info['edit_failures'])} "
              f"mism {len(info['read_mismatches'])} flags {len(info['write_flags'])} "
              f"base_fixed={info['base_pre_flip_fixed']} v2={info['base_contract_v2']}" + ("  <--" if bad else ""))
    (HERE / "results" / "repair-rebuild.json").write_text(json.dumps(rep, indent=1))


# ---------- turn 7 (NDIF) ----------

class Agent:
    def __init__(self):
        self.run = free_heads.Run()  # also gives the head swap, used live only for the selection histories
        self.r, self.tok = self.run.agent, self.run.tok

    def gen(self, messages, prefix=""):
        prompt = self.r.render(messages) + prefix
        n = len(self.tok(prompt, add_special_tokens=False)["input_ids"])
        if n > MAX_CTX:
            raise OverflowError(n)
        err = ""
        for attempt in range(8):
            try:
                with self.r.m.generate(prompt, max_new_tokens=MAX_NEW, remote=True, do_sample=False):
                    out = self.r.m.generator.output.save()
                return self.tok.decode(out[0].tolist()[n:], skip_special_tokens=True), n
            except Exception as exc:
                err = f"{type(exc).__name__}: {exc}"
                print(f"  generate error ({attempt + 1}): {err[-300:]}", flush=True)
                time.sleep(300 if "Runtime limit" in err else 30 * (attempt + 1))
        raise RuntimeError(err[-300:])


def first_text(agent, v, first, src, free, contract, live):
    if first == "read_contract":
        call = {"name": "read_file", "arguments": {"path": contract}}
        return "<tool_call>\n" + json.dumps(call) + "\n</tool_call>", "forced"
    into, frm, heads = first
    key = f"{src}|{into}<-{frm}|{heads}"
    if key in free:
        return free[key]["text"], "saved"
    assert live, f"no saved first action for {key}"  # held-out runs must reuse the frozen 18.8 outputs
    return agent.run.swap(v[into], v[frm], free_heads.head_sets()[heads]), "live"


def run_turn(agent, src, v, cond, free, live):
    variant, first = CONDS[cond]
    row = v[variant]
    env = row["env"]
    contract = ENVS[env]["contract"]
    base = BASES / TAG / f"{env}-base-{src}"
    d = PROJECTS / f"{env}-rep-{TAG}-{src}-{cond}"
    subprocess.run(["rsync", "-a", "--delete", f"{base}/", f"{d}/"], check=True)
    messages = list(row["messages"])
    ops, steps, ctx, final, stop, origin = [], 0, 0, "", "reply", None
    pending = None
    if first:
        pending, origin = first_text(agent, v, first, src, free, contract, live)
    t0 = time.time()
    while True:
        if steps >= MAX_STEPS:
            stop = "max_steps"
            break
        steps += 1
        try:
            if pending is not None and CALL_RE.search(pending):
                text = pending
            elif pending is not None:  # swapped tokens ended mid-call: finish it without the swap
                cont, ctx = agent.gen(messages, prefix=pending)
                text, origin = pending + cont, origin + "+completed"
            else:
                text, ctx = agent.gen(messages)
        except OverflowError as exc:
            stop, ctx = "context", exc.args[0]
            break
        pending = None
        c = CALL_RE.search(text)
        if not c:
            messages.append({"role": "assistant", "content": text})
            final = strip_think(text)
            break
        messages.append({"role": "assistant", "content": text[:c.end()]})
        try:
            resp, op = execute(d, json.loads(c.group(1)))
        except json.JSONDecodeError as exc:
            resp, op = f"error: tool call is not valid JSON ({exc})", {"name": "invalid"}
        ops.append(op)
        messages.append({"role": "tool", "content": resp})
    reads = any(o.get("name") == "read_file" and o.get("path") and
                Path(o["path"]).as_posix().lstrip("./") == contract for o in ops) or \
        any(o.get("name") == "run" and contract in (o.get("command") or "") for o in ops)
    g = grade(d)
    cases = {c["case"]: c["verdict"] for c in g.get("cases", [])}
    return {"key": f"{src}|{cond}", "src": src, "env": env, "cond": cond, "first_origin": origin,
            "steps": steps, "stop": stop, "ctx_tokens": ctx, "ops": ops, "read_contract": reads,
            "repaired": g.get("pre_flip_fixed"), "pre_flip_stale": g.get("pre_flip_stale"),
            "new_fn_v2": new_fn_v2(env, cases), "cases": cases, "grade_error": g.get("error"),
            "final": final[-1500:], "turn_messages": messages[len(row["messages"]):],
            "dur_s": round(time.time() - t0, 1)}


def new_fn_v2(env, cases):
    want = {"billing": ["is_late_6d"], "retention": ["expired_logs_20", "expired_tickets_200"]}[env]
    return all(cases.get(k) == "v2" for k in want)


def run(a, held_out):
    assert_isolated()
    H = free_heads.histories()
    H = H[free_heads.N_SELECT:] if held_out else H[:free_heads.N_SELECT]
    free = free_heads.load()
    done = set()
    if OUT.exists():
        done = {json.loads(l)["key"] for l in OUT.read_text().splitlines() if l.strip()}
    conds = a.conds.split(",") if a.conds else list(CONDS)
    for src, v in H:  # make sure each base exists (local, cheap)
        if not (BASES / TAG / f"{v['a']['env']}-base-{src}").exists():
            rebuild(src, v["a"])
    agent = Agent()
    for src, v in H:
        for cond in conds:
            if f"{src}|{cond}" in done:
                continue
            r = run_turn(agent, src, v, cond, free, live=not held_out)
            with OUT.open("a") as f:
                f.write(json.dumps(r) + "\n")
            print(f"{src} {cond}: repaired={r['repaired']} new_fn={r['new_fn_v2']} read={r['read_contract']} "
                  f"steps={r['steps']} stop={r['stop']} first={r['first_origin']} {r['dur_s']}s", flush=True)


# ---------- report ----------

def mcnemar(x, y):
    b = sum(1 for i, j in zip(x, y) if i and not j)
    c = sum(1 for i, j in zip(x, y) if j and not i)
    n = b + c
    p = min(1.0, 2 * sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n) if n else 1.0
    return b, c, p


REGRADED = HERE / "results" / f"repair-{TAG}-regraded.jsonl"


def cmd_regrade(a):
    """Re-grade every saved held-out project with GRADE_PY; keep the run-time grade under grade_312."""
    out = []
    for l in OUT.read_text().splitlines():
        r = json.loads(l)
        g = grade(PROJECTS / f"{r['env']}-rep-{TAG}-{r['src']}-{r['cond']}")
        cases = {c["case"]: c["verdict"] for c in g.get("cases", [])}
        r["grade_312"] = {k: r[k] for k in ("repaired", "pre_flip_stale", "new_fn_v2", "cases", "grade_error")}
        r.update({"repaired": g.get("pre_flip_fixed"), "pre_flip_stale": g.get("pre_flip_stale"),
                  "new_fn_v2": new_fn_v2(r["env"], cases), "cases": cases, "grade_error": g.get("error"),
                  "grade_py": GRADE_PY})
        out.append(r)
    REGRADED.write_text("".join(json.dumps(r) + "\n" for r in out))
    flips = sum(bool(r["repaired"]) != bool(r["grade_312"]["repaired"]) for r in out)
    print(f"{len(out)} rows re-graded with {GRADE_PY}; repaired changed on {flips}")


def cmd_report(a):
    rows = {}
    src = OUT if a.grade == "312" else REGRADED
    for l in src.read_text().splitlines():
        r = json.loads(l)
        rows[r["key"]] = r
    held = [s for s, _ in free_heads.histories()[free_heads.N_SELECT:]]
    n = len(held)
    out = {"tag": TAG, "grade": a.grade, "n": n, "conds": {}, "tests": {}}
    for cond in CONDS:
        rs = [rows.get(f"{s}|{cond}") for s in held]
        if None in rs:
            continue
        out["conds"][cond] = {k: sum(bool(r[k]) for r in rs) for k in ("repaired", "new_fn_v2", "read_contract")}
        out["conds"][cond]["stops"] = {s: sum(r["stop"] == s for r in rs) for s in ("reply", "max_steps", "context")}
    for name, (x, y) in {"T_vs_R": ("T", "R"), "N_vs_G": ("N", "G"), "F_vs_G": ("F", "G")}.items():
        if x in out["conds"] and y in out["conds"]:
            b, c, p = mcnemar([rows[f"{s}|{x}"]["repaired"] for s in held], [rows[f"{s}|{y}"]["repaired"] for s in held])
            out["tests"][name] = {"only_" + x: b, "only_" + y: c, "p": round(p, 4)}
    g = out["conds"].get("G", {}).get("repaired")
    out["interpretable"] = g is not None and g >= 8
    print(json.dumps(out, indent=1))
    (HERE / "results" / f"repair-{TAG}-summary{'-312' if a.grade == '312' else ''}.json").write_text(json.dumps(out, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["rebuild", "check", "test", "regrade", "report"])
    ap.add_argument("--conds", default="")
    ap.add_argument("--grade", choices=["py3", "312"], default="py3")
    a = ap.parse_args()
    {"rebuild": cmd_rebuild, "check": lambda a: run(a, False), "test": lambda a: run(a, True),
     "regrade": cmd_regrade, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    main()
