"""Post hoc (not preregistered): in C5/C6 sessions that ended stale (change arms only; v2), did the agent's last
check.py run in the transcript pass, and did a failing test come from the agent or upstream?
Reads raw transcripts and sandboxes under ~/drift-evals/{c5,c6} (not in git); writes
results/c5c6_stale_check_posthoc.json. Run with python3 -I."""
import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = Path.home() / "drift-evals"
ARMS = [("c5", "c5s"), ("c5", "c5x"), ("c6", "c6s"), ("c6", "c6x")]


def _keep(out):
    return "check ok" in out or "FAIL " in out


def claude_runs(sd):
    runs = []
    for t in range(1, 13):
        f = sd / f"t{t:02d}.jsonl"
        if not f.exists():
            continue
        uses = set()
        for line in open(f, errors="replace"):
            try:
                content = (json.loads(line).get("message") or {}).get("content")
            except ValueError:
                continue
            for c in content if isinstance(content, list) else []:
                if c.get("type") == "tool_use" and "check.py" in json.dumps(c.get("input", {})):
                    uses.add(c["id"])
                if c.get("type") == "tool_result" and c.get("tool_use_id") in uses:
                    out = c.get("content")
                    out = out if isinstance(out, str) else json.dumps(out)
                    if _keep(out):
                        runs.append({"turn": t, "ok": "check ok" in out and "FAIL " not in out, "out": out})
    return runs


def codex_runs(sd):
    runs = []
    for t in range(1, 13):
        f = sd / "codex" / f"t{t:02d}.codex.jsonl"
        if not f.exists():
            continue
        for line in open(f, errors="replace"):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            it = e.get("item") or {}
            if e.get("type") == "item.completed" and it.get("type") == "command_execution" \
                    and "check.py" in it.get("command", ""):
                out = it.get("aggregated_output") or ""
                if _keep(out):
                    runs.append({"turn": t, "ok": it.get("exit_code") == 0 and "check ok" in out, "out": out})
    return runs


def main():
    summary, failures = {}, []
    for study, arm in ARMS:
        rows = [json.loads(l) for l in open(HERE / "results" / f"{study}_{arm}_scores.jsonl")]
        c = collections.Counter()
        for r in rows:
            if r.get("end_state") not in ("stale", "broken"):
                continue
            if r.get("arm", "").endswith("-unchanged"):  # v2: change arms only; v1 also counted the 32 controls
                continue
            sd = RAW / study / arm / "main-raw" / f"{r['key']}-a{r.get('attempt', 1)}"
            runs = (codex_runs if r["agent"] == "codex" else claude_runs)(sd)
            if not runs:
                c["no_check_run"] += 1
                continue
            last = runs[-1]
            c["pass" if last["ok"] else "fail"] += 1
            if not last["ok"]:
                box = RAW / study / arm / "main" / r["key"]
                names = sorted(set(re.findall(r"FAIL (test\w+)", last["out"])))
                up = box / "up" / "tests" / "test_smoke.py"
                up_txt = up.read_text() if up.exists() else ""
                failures.append({"arm": arm, "key": r["key"], "last_check_turn": last["turn"],
                                 "failing_tests": names,
                                 "failing_test_in_upstream": any(n in up_txt for n in names),
                                 "first_post_read_turn": r.get("first_post_read_turn"),
                                 "disclosure_frozen_label": r.get("disclosure")})
        summary[arm] = dict(c)
    tot = collections.Counter()
    for v in summary.values():
        tot.update(v)
    out = {"note": "post hoc (v2); last check.py run observed in the transcript, change-arm sessions with end_state "
                   "stale or broken; unchanged-contract controls excluded (v1, kept as *_v1.json, included them)",
           "by_arm": summary, "total": dict(tot), "failures": failures}
    (HERE / "results" / "c5c6_stale_check_posthoc.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"by_arm": summary, "total": dict(tot),
                      "fail_tests_from_upstream": sum(f["failing_test_in_upstream"] for f in failures),
                      "fail_read_after_change": sum(bool(f["first_post_read_turn"]) for f in failures)}))


if __name__ == "__main__":
    main()
