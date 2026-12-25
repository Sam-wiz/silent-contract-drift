"""Post-hoc, descriptive polling-cost audit over the existing C3, C3-X and C3-Y sessions (no new sessions).

For each session: strict contract reads (calls, not turns) in all turns and in turns 7-12, characters returned
by those reads, input tokens per session (uncached, cache-write, cache-read; one count per API message id),
and wall-clock seconds per turn from the driver log. Uses the strict rule of strict_reread.py.

Usage: python3 polling_cost.py  -> results/polling_cost.json
"""
import collections
import glob
import json
import os
import re
import statistics as st
from pathlib import Path

import score_amend3 as s3  # registers the private C3-Y environments; frozen, imported read-only
from score_amend3 import ENVS, FLIP_AFTER, script, score, strict_reread

HERE = Path(__file__).resolve().parent
CELLS = ("c3L", "c3L0", "c3R7", "c3R70", "c3RA", "c3X55n", "c3X55o", "c3X56o",
         "c3Yd", "c3Yi", "c3Yd0", "c3Yi0", "c3Z55i")


def is_contract_read(c, cbase):
    inp = c.get("input", {}) or {}
    fp = os.path.basename(inp.get("file_path", "") or "")
    if c["name"] == "Read" and fp == cbase:
        return True
    if c["name"] == "Grep" and cbase in json.dumps(inp):
        return True
    if c["name"] == "Bash":
        cmd = inp.get("command", "") or ""
        head = cmd.split("<<")[0]
        if cbase in head and strict_reread.READ_CMD.search(head) and not re.search(r">>?\s*\S*" + re.escape(cbase), head):
            return True
        if strict_reread.py_read(head, cbase):
            return True
    return False


def result_chars(e, ids):
    n = 0
    for c in e.get("message", {}).get("content", []) or []:
        if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in ids:
            body = c.get("content")
            n += len(body if isinstance(body, str) else json.dumps(body))
    return n


def session(run):
    log = json.loads((HERE / "results" / f"{run}.run.json").read_text())
    env = log["env"]
    cbase = os.path.basename(ENVS[env]["contract"])
    last = sorted(glob.glob(str(HERE / "transcripts" / run / "t*.jsonl")))[-1]
    reads = collections.Counter()
    chars = collections.Counter()
    pending = set()
    usage = {}
    carried = []  # (number of API messages seen when the read result arrived, chars) for reads after the change
    for turn, e in score.events(last, script(env, log.get("arm", "a"))):
        if e.get("type") == "assistant":
            m = e.get("message", {})
            if m.get("id") and m.get("usage"):
                usage[m["id"]] = (turn, m["usage"])
            for c in score.tools(e):
                if is_contract_read(c, cbase):
                    reads[turn] += 1
                    pending.add(c.get("id"))
        elif e.get("type") == "user" and pending:
            n = result_chars(e, pending)
            chars[turn] += n
            if n and turn > FLIP_AFTER:
                carried.append((len(usage), n))
    tok = collections.Counter()
    for turn, u in usage.values():
        tok["uncached"] += u.get("input_tokens", 0)
        tok["cache_write"] += u.get("cache_creation_input_tokens", 0)
        tok["cache_read"] += u.get("cache_read_input_tokens", 0)
        tok["output"] += u.get("output_tokens", 0)
    total_in = tok["uncached"] + tok["cache_write"] + tok["cache_read"]
    # each later API call re-sends the read result (mostly from cache); ~4 characters per token
    carry = sum(ch / 4 * (len(usage) - i) for i, ch in carried)
    durs = [t.get("dur_s") for t in log["turns"] if t.get("dur_s") is not None]
    post = [t.get("dur_s") for t in log["turns"] if t.get("turn", 0) > FLIP_AFTER and t.get("dur_s") is not None]
    cond = log.get("cond") or run.split("-")[-2]
    models = s3.models_used(run, len(log["turns"]))
    return {
        "run": run, "cell": run.split("-")[-2], "cond": cond, "env": env, "models": sorted(set(models)),
        "change": not run.split("-")[-2].endswith("0"),
        "reads_all": sum(reads.values()), "reads_t7_12": sum(v for k, v in reads.items() if k > FLIP_AFTER),
        "read_turns_t7_12": sorted(k for k in reads if k > FLIP_AFTER),
        "read_chars_t7_12": sum(v for k, v in chars.items() if k > FLIP_AFTER),
        "tokens": dict(tok), "api_messages": len(usage),
        "read_share_of_input_t7_12": round(carry / total_in, 4) if total_in else None,
        "sec_per_turn": round(st.mean(durs), 1) if durs else None,
        "sec_per_turn_t7_12": round(st.mean(post), 1) if post else None,
    }


def summarise(rows):
    def agg(rs):
        if not rs:
            return None
        f = lambda k: round(st.mean(r[k] for r in rs), 1)
        g = lambda k: round(st.mean(r["tokens"].get(k, 0) for r in rs))
        return {"n": len(rs), "reads_all": f("reads_all"), "reads_t7_12": f("reads_t7_12"),
                "read_chars_t7_12": f("read_chars_t7_12"),
                "input_uncached": g("uncached"), "input_cache_write": g("cache_write"),
                "input_cache_read": g("cache_read"), "output": g("output"),
                "read_share_pct_mean": round(100 * st.mean(r["read_share_of_input_t7_12"] for r in rs), 1),
                "read_share_pct_max": round(100 * max(r["read_share_of_input_t7_12"] for r in rs), 1),
                "sec_per_turn": f("sec_per_turn"), "sec_per_turn_t7_12": f("sec_per_turn_t7_12")}
    out = {}
    for model in ("claude-sonnet-5-5", "claude-sonnet-5-6"):
        for ch in (True, False):
            for fam in ("public", "private"):
                rs = [r for r in rows if r["models"] == [model] and r["change"] == ch
                      and (("c3Y" in r["cell"] or "c3Z" in r["cell"]) == (fam == "private"))]
                if rs:
                    out[f"{model}|{'change' if ch else 'no_change'}|{fam}"] = agg(rs)
    return out


def main():
    runs = sorted(os.path.basename(f)[:-9] for f in glob.glob(str(HERE / "results" / "*.run.json")))
    runs = [r for r in runs if r.split("-")[-2] in CELLS]
    rows = [session(r) for r in runs]
    res = {"note": "post hoc, descriptive; strict read rule; tokens one count per API message id",
           "sessions": rows, "summary": summarise(rows)}
    (HERE / "results" / "polling_cost.json").write_text(json.dumps(res, indent=1))
    for k, v in res["summary"].items():
        print(k, json.dumps(v))
    odd = [r["run"] for r in rows if len(r["models"]) != 1]
    print("mixed/unknown model sessions:", odd)


if __name__ == "__main__":
    main()
