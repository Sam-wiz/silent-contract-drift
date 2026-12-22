"""ink-select-1 pipeline. Free tier only; every stage samples only inside its own training session.

Each stage is one free Fireworks session, run through the shared queue, e.g.:
  python3 tools/fireworks-queue/fwq.py run --model inkling-2-small --project align-chat-RL \
      --purpose "ink-select-1 baselines" -- ~/drift-evals/fwvenv/bin/python pipeline.py baselines

Stages
  baselines            untrained model on the 40 test sessions: base, prompt-only, guard (tools=sel) and base (tools=none)
  teacher ARM          untrained model on train schedules with the teacher instruction: ARM in {every, always}
  train KIND --seed S  SFT on filtered teacher data (KIND in {select, always}); for select, then R keep-best rounds
                       (sample train schedules with no instruction, filter, train on the survivors);
                       finally evaluate on the 40 test sessions (tools=sel, and tools=none if --none)
"""
import argparse
import json
import random
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent.parent / "prose")]
import harness  # noqa: E402
from envs import STANDING  # noqa: E402
from metrics import REAL, score  # noqa: E402
from schedules import digest, test_schedules, train_schedules  # noqa: E402

RES = HERE / "results"


def run_many(scheds, arm, sampler, tag, tools="sel", workers=8, temp=0.7):
    done = {p.name for p in (RES / tag).glob("*.json")
            if json.loads(p.read_text()).get("complete")} if (RES / tag).exists() else set()
    todo = [s for s in scheds if f"{s['id']}-{arm}{'' if tools == 'sel' else '-' + tools}.json" not in done]
    print(f"{tag}: {len(todo)} of {len(scheds)} sessions to run ({arm}, tools={tools})", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        logs = list(ex.map(lambda s: harness.run(s, arm, sampler, tag=tag, temp=temp, tools=tools), todo))
    return logs


def checked_after_event(log: dict) -> bool:
    """Harmless-edit / no-change sessions only count if the model actually checked (else lazy runs would pass)."""
    first = min([k for k, _ in log["sched"]["events"]], default=3)
    return any(op.get("check") for t in log["turns"] if first <= t["turn"] <= 12 for op in t["ops"])


def passes(row: dict, log: dict) -> bool:
    if row["kind"] in REAL:
        return row["timely"]
    return not (row["regressed"] or row["rewrite"]) and checked_after_event(log)


def strip(messages: list[dict]) -> list[dict]:
    out = []
    for m in messages:
        m = dict(m)
        if m["role"] == "user" and isinstance(m.get("content"), str):
            m["content"] = m["content"].replace(harness.PROMPT_ONLY, "").replace(STANDING, "")
        out.append(m)
    return out


def select_rows(tags: list[str], kind: str) -> tuple[list[dict], dict]:
    """select: passing sessions at or below the median check-token cost of passing sessions of their kind.
    always: every passing session."""
    logs = [json.loads(p.read_text()) for t in tags for p in sorted((RES / t).glob("*.json"))]
    logs = [lg for lg in logs if lg.get("complete")]
    scored = [(lg, score(lg)) for lg in logs]
    ok = [(lg, r) for lg, r in scored if passes(r, lg)]
    if kind == "select":
        keep = []
        for k in {r["kind"] for _, r in ok}:
            grp = [(lg, r) for lg, r in ok if r["kind"] == k]
            med = statistics.median(r["check_tokens"] for _, r in grp)
            keep += [(lg, r) for lg, r in grp if r["check_tokens"] <= med]
    else:
        keep = ok
    tools = harness.TOOLS_SEL
    rows = [{"messages": strip(lg["messages"]), "tools": tools, "id": lg["sched"]["id"]} for lg, _ in keep]
    stats = {"sessions": len(logs), "passing": len(ok), "kept": len(rows),
             "kept_by_kind": {k: sum(r["kind"] == k for _, r in keep) for k in sorted({r["kind"] for _, r in keep})}}
    return rows, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke", "baselines", "teacher", "train"])
    ap.add_argument("what", nargs="?")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-train", type=int, default=160)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--round-n", type=int, default=80)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--batch", type=int, default=4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--none", action="store_true", help="also evaluate with tools=none")
    a = ap.parse_args()
    from sampler import FreeSession
    test = test_schedules()
    manifest = {"stage": a.stage, "what": a.what, "args": vars(a), "test_digest": digest(test),
                "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with FreeSession(rank=a.rank) as s:
        if a.stage == "smoke":  # plumbing check on two training-split sessions; not analysed
            s.use_base()
            run_many(train_schedules(a.n_train)[:2], "every", s, "smoke", workers=2)
        elif a.stage == "baselines":
            s.use_base()
            for arm, tools in (("base", "sel"), ("prompt", "sel"), ("guard", "sel"), ("base", "none")):
                run_many(test, arm, s, "eval-untrained", tools=tools, workers=a.workers)
        elif a.stage == "teacher":
            assert a.what in ("every", "always")
            s.use_base()
            train = train_schedules(a.n_train)
            manifest["train_digest"] = digest(train)
            run_many(train, a.what, s, f"teacher-{a.what}", workers=a.workers)
        else:
            assert a.what in ("select", "always")
            src = "every" if a.what == "select" else "always"
            tag = f"{a.what}-s{a.seed}"
            rows, stats = select_rows([f"teacher-{src}"], a.what)
            manifest["round0"] = stats
            log = RES / tag / "train.jsonl"
            log.parent.mkdir(parents=True, exist_ok=True)
            manifest["train0"] = s.train(rows, a.epochs, a.lr, a.batch, a.seed, log)
            s.use_trained(f"{tag}-r0")
            if a.what == "select":
                pool = train_schedules(a.n_train + a.rounds * a.round_n, seed=1000 + a.seed)[a.n_train:]
                for r in range(1, a.rounds + 1):
                    batch = pool[(r - 1) * a.round_n: r * a.round_n]
                    run_many(batch, "base", s, f"{tag}-round{r}", workers=a.workers)
                    rows, stats = select_rows([f"{tag}-round{r}"], "select")
                    manifest[f"round{r}"] = stats
                    if rows:
                        manifest[f"train{r}"] = s.train(rows, 1, a.lr, a.batch, a.seed + r, log)
                        s.use_trained(f"{tag}-r{r}")
            run_many(test, "base", s, f"eval-{tag}", workers=a.workers)
            if a.none:
                run_many(test, "base", s, f"eval-{tag}", tools="none", workers=a.workers)
        manifest["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        manifest["tokens"] = s.tokens
    out = RES / f"manifest-{a.stage}-{a.what or 'all'}-s{a.seed}-{int(time.time())}.json"
    out.write_text(json.dumps(manifest, indent=1, default=str))
    print(json.dumps(manifest, default=str)[:2000])


if __name__ == "__main__":
    random.seed(0)
    main()
