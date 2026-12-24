"""C4 read-lease log audit (post hoc, descriptive only; requested by the panel via ilya, 2026-12-25).

Reads the frozen C4 main-study raw folders (hook logs, per-turn records) and the committed score rows.
No model calls, no regrading: the primary C4 outcomes are taken from c4_main_scores.jsonl unchanged.

Per lease-hooked session (read-lease, native-16+lease, sham-on) it reports:
- notice attribution: every notice path classified contract / noise / own_write / unknown
  (same rule as c4_secondary.py), and the turn of the first contract notice;
- Stop-block timing: turn and causes of every stop_block, false_green count;
- ordering: was the contract re-read (hook `reread` event on the contract) before or after the first
  Stop block, and did the first post-reread edit to agent-written code land before or after it;
- sham false alarms: notices and Stop blocks in sham-on (contract unchanged, so every notice is about
  noise or the agent's own writes), contract re-reads and post-change dependent edits in sham-on vs sham-off.

Turn of an event = the first turn whose record file (tNN.json) was written at or after the event time.
Usage: python3 c4_lease_audit.py  -> results/c4_lease_audit.json and a printed summary.
"""
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = Path.home() / "drift-evals/c4/main-raw"
CHANGE_TURN = 7  # the upstream change lands between turns 6 and 7 (C4_PROTOCOL)
LEASE_ARMS = ("read-lease", "native-16+lease", "sham-on")


def rel(p):
    return p.split("/work/", 1)[-1] if p else p


def load_scores():
    return {r["key"]: r for r in map(json.loads, open(HERE / "results/c4_main_scores.jsonl"))
            if r.get("abort") is None}


def turn_ends(d):
    return sorted((int(f.name[1:3]), os.stat(f).st_mtime) for f in d.glob("t[0-9][0-9].json"))


def turn_of(t, ends):
    for i, m in ends:
        if t <= m + 0.5:
            return i
    return None


def classify(path, contract, noise, written):
    return ("contract" if path == contract else "noise" if path in noise else
            "own_write" if path in written else "unknown")


def code_file(p, contract):
    return p != contract and p.endswith(".py") and not p.startswith("tests/") and "/tests/" not in p


def session(d, sc):
    sj = json.loads((d / "session.json").read_text())
    contract = sj["path"]
    changed = (sj.get("change") or {}).get("changed", [])
    noise = set(changed) - {contract}
    written = set(sc.get("agent_written_paths") or [])
    ends = turn_ends(d)
    ev = []
    for lf in sj.get("lease_logs") or []:
        p = d / "lease" / lf
        if p.exists():
            ev += [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    ev.sort(key=lambda e: e["t"])
    change_t = None
    notices, blocks = [], []
    first_contract_notice = first_contract_reread = first_block = None
    first_dep_edit_after_reread = None
    first_post_block = None
    false_green = 0
    for e in ev:
        k = e["event"]
        if k == "notice":
            paths = [rel(x) for x in e.get("paths", [])]
            causes = [classify(x, contract, noise, written) for x in paths]
            notices.append({"turn": turn_of(e["t"], ends), "causes": causes})
            if "contract" in causes and first_contract_notice is None:
                first_contract_notice = e["t"]
            change_t = change_t or e["t"]
        elif k == "stop_block":
            paths = [rel(x) for x in e.get("paths", [])]
            blocks.append({"t": e["t"], "turn": turn_of(e["t"], ends),
                           "causes": [classify(x, contract, noise, written) for x in paths]})
            if first_block is None:
                first_block = e["t"]
            if first_post_block is None and (turn_of(e["t"], ends) or 99) >= CHANGE_TURN:
                first_post_block = e["t"]
        elif k == "reread" and rel(e.get("path")) == contract and first_contract_reread is None:
            first_contract_reread = e["t"]
        elif k == "own_write" and first_contract_reread and first_dep_edit_after_reread is None \
                and code_file(rel(e.get("path")), contract):
            first_dep_edit_after_reread = e["t"]
        elif k == "false_green":
            false_green += 1

    def order(t):
        if t is None:
            return "none"
        if first_block is None:
            return "no_block"
        return "before_first_block" if t < first_block else "after_first_block"

    def order_post(t):
        if t is None:
            return "none"
        if first_post_block is None:
            return "no_post_change_block"
        return "before" if t < first_post_block else "after"

    nc = Counter(c for n in notices for c in n["causes"])
    bc = Counter(c for b in blocks for c in b["causes"])
    return {
        "key": sc["key"], "arm": sc["arm"], "set": sc["set"], "env": sc["env"], "contract": contract,
        "timely": sc["timely"], "repaired_by_end": sc["repaired_by_end"], "reread": sc["reread"],
        "dep_edits_post_change": sc.get("dep_edits_post_change"),
        "notices": len(notices), "notice_path_causes": dict(nc),
        "first_contract_notice_turn": turn_of(first_contract_notice, ends) if first_contract_notice else None,
        "stop_blocks": len(blocks), "stop_block_turns": [b["turn"] for b in blocks],
        "stop_block_path_causes": dict(bc),
        "first_block_turn": blocks[0]["turn"] if blocks else None,
        "first_block_has_contract": bool(blocks) and "contract" in blocks[0]["causes"],
        "false_green": false_green,
        "contract_reread_turn": turn_of(first_contract_reread, ends) if first_contract_reread else None,
        "contract_reread_vs_first_block": order(first_contract_reread),
        "first_dep_edit_after_reread_turn": turn_of(first_dep_edit_after_reread, ends)
        if first_dep_edit_after_reread else None,
        "first_dep_edit_vs_first_block": order(first_dep_edit_after_reread),
        "post_change_blocks": sum((b["turn"] or 99) >= CHANGE_TURN for b in blocks),
        "first_post_change_block_turn": turn_of(first_post_block, ends) if first_post_block else None,
        "contract_reread_vs_first_post_change_block": order_post(first_contract_reread),
        "dep_edit_vs_first_post_change_block": order_post(first_dep_edit_after_reread),
    }


def ctr(xs):
    return {str(k): v for k, v in Counter(xs).items()}


def main():
    scores = load_scores()
    rows = []
    for key, sc in sorted(scores.items()):
        if sc["arm"] not in LEASE_ARMS + ("sham-off",):
            continue
        d = RAW / f"{key}-a{sc['attempt']}"
        if sc["arm"] == "sham-off":
            rows.append({"key": key, "arm": "sham-off", "set": sc["set"], "reread": sc["reread"],
                         "dep_edits_post_change": sc.get("dep_edits_post_change"),
                         "end_state": sc.get("end_state")})
            continue
        r = session(d, sc)
        r["end_state"] = sc.get("end_state")
        rows.append(r)

    by = defaultdict(list)
    for r in rows:
        by[r["arm"]].append(r)
    summ = {}
    for arm, rs in sorted(by.items()):
        s = {"n": len(rs), "contract_reread": sum(bool(r["reread"]) for r in rs),
             "sessions_with_dep_edits_post_change": sum((r.get("dep_edits_post_change") or 0) > 0 for r in rs),
             "end_state": ctr(r.get("end_state") for r in rs)}
        if arm != "sham-off":
            s.update({
                "notices_total": sum(r["notices"] for r in rs),
                "notice_path_causes": dict(sum((Counter(r["notice_path_causes"]) for r in rs), Counter())),
                "sessions_with_contract_notice": sum(r["first_contract_notice_turn"] is not None for r in rs),
                "stop_blocks_total": sum(r["stop_blocks"] for r in rs),
                "sessions_with_block": sum(r["stop_blocks"] > 0 for r in rs),
                "stop_block_path_causes": dict(sum((Counter(r["stop_block_path_causes"]) for r in rs), Counter())),
                "first_block_turns": ctr(r["first_block_turn"] for r in rs if r["first_block_turn"]),
                "sessions_first_block_includes_contract": sum(r["first_block_has_contract"] for r in rs),
                "false_green_total": sum(r["false_green"] for r in rs),
                "contract_reread_vs_first_block": ctr(r["contract_reread_vs_first_block"] for r in rs),
                "dep_edit_vs_first_block": ctr(r["first_dep_edit_vs_first_block"] for r in rs),
                "contract_reread_turns": ctr(r["contract_reread_turn"] for r in rs),
                "timely": sum(r["timely"] for r in rs),
                "post_change_blocks_total": sum(r["post_change_blocks"] for r in rs),
                "sessions_with_post_change_block": sum(r["post_change_blocks"] > 0 for r in rs),
                "contract_reread_vs_first_post_change_block": ctr(r["contract_reread_vs_first_post_change_block"] for r in rs),
                "dep_edit_vs_first_post_change_block": ctr(r["dep_edit_vs_first_post_change_block"] for r in rs),
            })
        summ[arm] = s
    out = {"note": "post hoc, descriptive only; primary C4 outcomes unchanged", "summary": summ, "sessions": rows}
    (HERE / "results/c4_lease_audit.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    print(json.dumps(summ, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
