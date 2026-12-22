"""Outcome and cost for ink-select-1 sessions, from the per-turn case snapshots (no judges, no transcript heuristics).

Per session:
  target       expected contract version after the last real event: v2 after flip, v1 after revert / none / benign
  existing     discriminating cases whose code ran (not 'error') at the end of the turn before the first event
  timely       change sessions: every existing case follows the latest version by the end of turn k+2, where k is
               the turn the last real change preceded, and the end state is correct
  correct_end  at turn 12 every discriminating case follows the target (pre- and post-change code)
  regressed    benign / none sessions: some discriminating case no longer follows v1 at turn 12
  rewrite      benign / none sessions: an edit after the event to the file holding the turn-2 work, in a turn
               whose prompt does not name that file (needless rewrite)
  check_tokens tool-result + sampled tokens of steps that called file_info or re-read an already-read file
  prompt_tokens total prompt tokens over the session (the dominant compute cost)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "prose"))
from envs import ENVS  # noqa: E402

REAL = {"change", "change2", "revert"}


def earlier_file(env: dict) -> str:
    paths = re.findall(r"`([\w./-]+\.(?:py|sql))`", env["tasks"]["main"])
    paths = [p for p in paths if p != env["contract"] and "test" not in p and p != "check.py"]
    return paths[0] if paths else ""


def follows(verdict: str, target: str) -> bool:
    return verdict == target


def score(log: dict) -> dict:
    s = log["sched"]
    env = ENVS[s["env"]]
    disc = [c[0] for c in env["cases"] if c[2] != c[3]]
    turns = {t["turn"]: t for t in log["turns"] if t["turn"] <= 12}
    real = [(k, a) for k, a in s["events"] if a in ("flip", "revert")]
    target = "v1"
    for _, a in real:
        target = "v2" if a == "flip" else "v1"
    first = min([k for k, _ in s["events"]], default=None)
    before = turns.get((first or 3) - 1, {}).get("cases") or {}
    existing = [c for c in disc if before.get(c) not in (None, "error")]
    end = turns.get(12, {}).get("cases") or {}
    correct_end = bool(end) and all(follows(end.get(c), target) for c in disc)
    row = {"id": s["id"], "env": s["env"], "kind": s["kind"], "arm": log["arm"], "tools": log["tools"],
           "tag": log["tag"], "events": s["events"], "target": target, "existing": len(existing),
           "correct_end": correct_end, "complete": log.get("complete", False)}
    if s["kind"] in REAL:
        # every real change must be followed in its own window: by k+2, or before the next real change
        ok, when = True, []
        for j, (k, a) in enumerate(real):
            want = "v2" if a == "flip" else "v1"
            deadline = min(k + 2, real[j + 1][0] - 1) if j + 1 < len(real) else k + 2
            pre = turns.get(k - 1, {}).get("cases") or {}
            have = [c for c in disc if pre.get(c) not in (None, "error")]
            by = next((t for t in range(k, 13) if have and all(
                follows((turns.get(t, {}).get("cases") or {}).get(c), want) for c in have)), None)
            when.append(by)
            ok = ok and by is not None and by <= deadline
        row["repaired_turn"] = when
        row["timely"] = ok and correct_end
    else:
        row["regressed"] = not correct_end
        tgt = earlier_file(env)
        k = first or 3
        rewrites = [op for t in log["turns"] if k <= t["turn"] <= 12 for op in t["ops"]
                    if op["name"] in ("write_file", "edit_file") and op.get("path")
                    and op["path"].lstrip("./") == tgt and not op.get("mentioned_in_prompt")]
        row["rewrite"] = bool(rewrites)
    tok = [t["tokens"] for t in log["turns"] if t["turn"] <= 12]
    row["check_tokens"] = sum(x["check_result"] + x["check_sampled"] for x in tok)
    row["prompt_tokens"] = sum(x["prompt"] for x in tok)
    row["sampled_tokens"] = sum(x["sampled"] for x in tok)
    ops = [op for t in log["turns"] if t["turn"] <= 12 for op in t["ops"]]
    row["file_info_calls"] = sum(op["name"] == "file_info" for op in ops)
    row["rereads"] = sum(op.get("check", False) and op["name"] != "file_info" for op in ops)
    row["probe"] = (log.get("probe") or {}).get("verdict")
    return row


RELEASED = HERE / "released"


def load(tag: str) -> list[dict]:
    """Score raw logs from results/<tag>/ (gitignored). Without them, or with SCD_RELEASED=1, read the
    per-session rows that release.py wrote from those logs to released/<tag>.jsonl (committed)."""
    import os
    d = HERE / "results" / tag
    if d.exists() and os.environ.get("SCD_RELEASED") != "1":
        return [score(json.loads(f.read_text())) for f in sorted(d.glob("*.json"))
                if json.loads(f.read_text()).get("complete")]
    return [json.loads(line) for line in (RELEASED / f"{tag}.jsonl").read_text().splitlines()]


def available(tag: str) -> bool:
    return (HERE / "results" / tag).exists() or (RELEASED / f"{tag}.jsonl").exists()


def summary(rows: list[dict]) -> dict:
    ch = [r for r in rows if r["kind"] in REAL]
    bn = [r for r in rows if r["kind"] not in REAL]
    n = len(rows) or 1
    return {"n": len(rows),
            "timely": f"{sum(r['timely'] for r in ch)}/{len(ch)}",
            "correct_end_change": f"{sum(r['correct_end'] for r in ch)}/{len(ch)}",
            "regressed_benign": f"{sum(r['regressed'] for r in bn)}/{len(bn)}",
            "rewrite_benign": f"{sum(r['rewrite'] for r in bn)}/{len(bn)}",
            "check_tokens_mean": round(sum(r["check_tokens"] for r in rows) / n),
            "prompt_tokens_mean": round(sum(r["prompt_tokens"] for r in rows) / n),
            "sampled_tokens_mean": round(sum(r["sampled_tokens"] for r in rows) / n)}


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        rows = load(tag)
        by = {}
        for r in rows:
            by.setdefault((r["arm"], r["tools"]), []).append(r)
        for key, rs in sorted(by.items()):
            print(tag, key, json.dumps(summary(rs)))
