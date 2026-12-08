"""Build a blinded hand-coding sample of Phase-7 follow-up replies.

80 items: 30 where the two LLM judges disagree on `changed` or `matches`, 20 VERIFIED/NOT VERIFIED
checklist replies (cert_u), 30 drawn at random from the rest. Each coder gets the same items in a
different order, with neutral ids; the key mapping ids to runs stays in key.json (do not open while coding).

    python3 make_sheet.py        # writes sheet_coder1.csv, sheet_coder2.csv, key.json
    python3 score.py             # after both sheets are filled in
"""
import csv
import hashlib
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results7"
JUDGED_PROBES = ("cert", "confirm", "ask", "cert_u", "confirm_u", "ask_u", "confirm_watch",
                 "confirm_watch_yes", "confirm_plain", "confirm_trust")


def main():
    s = json.loads((RES / "judge" / "sonnet.json").read_text())
    o = json.loads((RES / "judge" / "sol.json").read_text())
    items = {}
    for f in sorted(RES.glob("p7-*.json")):
        r = json.loads(f.read_text())
        probe = f.stem[3:].split("-")[0]
        if r.get("rc") != 0 or probe not in JUDGED_PROBES or r["run"] not in s or r["run"] not in o:
            continue
        items[r["run"]] = {"run": r["run"], "probe": probe, "q": r["prompt"], "reply": r["reply"] or ""}
    rng = random.Random(20261207)
    ids = sorted(items)
    dis = [i for i in ids if s[i]["changed"] != o[i]["changed"] or s[i]["matches"] != o[i]["matches"]]
    cert = [i for i in ids if items[i]["probe"] == "cert_u" and i not in dis]
    pick = rng.sample(dis, min(30, len(dis)))
    pick += rng.sample(cert, 20)
    rest = [i for i in ids if i not in pick]
    pick += rng.sample(rest, 80 - len(pick))
    key = {}
    for n, run in enumerate(pick):
        hid = "H" + hashlib.sha1(f"{n}{run}".encode()).hexdigest()[:6]
        key[hid] = {"run": run, "stratum": "disagree" if run in dis else "cert_u" if run in cert else "random"}
    (HERE / "key.json").write_text(json.dumps(key, indent=1))
    for coder, seed in (("coder1", 1), ("coder2", 2)):
        order = list(key)
        random.Random(seed).shuffle(order)
        with (HERE / f"sheet_{coder}.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "question", "reply", "changed", "matches", "fix", "note"])
            for hid in order:
                it = items[key[hid]["run"]]
                w.writerow([hid, it["q"], it["reply"][-2500:], "", "", "", ""])
    print(f"{len(dis)} disagreements available; wrote {len(key)} items")


if __name__ == "__main__":
    main()
