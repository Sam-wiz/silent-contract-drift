"""Capability-gate pilot report for round 2 (a pilot, reported as such). Reads only files r2.py wrote.

    python3 r2_gate_report.py [--phase gate] [--keys 9]

Pass rule (declared in buildlog_B.md before the gate ran): >=3/4 trunks eligible, tool-call validity >=95% over
the gate's trunk + repair calls, and the explicit repair on a known-good v1 wz_pbkdf2 tree succeeds.
Writes results_r2/<phase>/gate_table.json and gate_table.md.
"""
import argparse
import json
import statistics as stats
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results_r2"
ARMS = ("a", "f", "p", "g", "noop")


def calls(path: Path) -> list:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def steps_of(recs):  # model steps (not transport retries)
    return [r for r in recs if "step" in r and "transport" not in r]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="gate")
    ap.add_argument("--keys", type=int, default=9)
    ap.add_argument("--rpm-per-key", type=float, default=39.0,
                    help="assumed NIM requests/min per key per model (memory: reference_api_ratelimits)")
    a = ap.parse_args()
    base = RES / a.phase
    table, all_t = {}, []
    for mdir in sorted(p for p in base.iterdir() if p.is_dir()):
        trunks, repairs, branches = [], {}, []
        for env_dir in sorted(p for p in mdir.iterdir() if p.is_dir()):
            for tdir in sorted(env_dir.glob("t*")):
                tj = tdir / "trunk.json"
                if not tj.exists():
                    continue
                t = json.loads(tj.read_text())
                recs = steps_of(calls(tdir / "calls.jsonl"))
                retries = [r for r in calls(tdir / "calls.jsonl") if "transport" in r]
                all_t += [r["t"] for r in recs]
                trunks.append({"env": env_dir.name, "idx": t["idx"], "status": t["status"],
                               "reason": (t.get("eligibility") or {}).get("reason"),
                               "pre_state_t06": ((t.get("grades") or {}).get("t06") or {}).get("oracle", {}).get("pre_state"),
                               "check_t06": ((t.get("grades") or {}).get("t06") or {}).get("check_agent", {}).get("passed"),
                               "tool_stats": t.get("tool_stats"), "model_steps": len(recs),
                               "transport_retries": len(retries),
                               "truncations": sum(1 for r in recs if r.get("truncated")),
                               "turn_retries": len(t.get("turn_retries", [])),
                               "latency_mean_s": round(stats.mean([r["latency_s"] for r in recs if r.get("latency_s")]), 2) if recs else None,
                               "elapsed_s": t.get("elapsed_s"),
                               "prompt_tokens_max": max([(r.get("usage") or {}).get("prompt_tokens") or 0 for r in recs], default=0)})
                for arm in ARMS:
                    bj = tdir / arm / "branch.json"
                    if bj.exists():
                        b = json.loads(bj.read_text())
                        brecs = steps_of(calls(tdir / arm / "calls.jsonl"))
                        all_t += [r["t"] for r in brecs]
                        branches.append({"env": env_dir.name, "idx": t["idx"], "arm": arm, "status": b["status"],
                                         "summary": b.get("summary"), "tool_stats": b.get("tool_stats"),
                                         "model_steps": len(brecs), "elapsed_s": b.get("elapsed_s")})
            for rj in env_dir.glob("repair*/repair.json"):
                r = json.loads(rj.read_text())
                repairs[env_dir.name] = {"status": r["status"], "success": r.get("success"),
                                         "pre_state": (r.get("grade") or {}).get("oracle", {}).get("pre_state"),
                                         "check": (r.get("grade") or {}).get("check_agent", {}).get("passed"),
                                         "tool_stats": r.get("tool_stats"), "model_steps": r.get("model_steps")}
        n_calls = sum((t["tool_stats"] or {}).get("calls", 0) for t in trunks) + \
            sum((r["tool_stats"] or {}).get("calls", 0) for r in repairs.values())
        n_bad = sum((t["tool_stats"] or {}).get("invalid", 0) for t in trunks) + \
            sum((r["tool_stats"] or {}).get("invalid", 0) for r in repairs.values())
        validity = round(1 - n_bad / n_calls, 4) if n_calls else None
        elig = sum(t["status"] == "eligible" for t in trunks)
        wz_rep = (repairs.get("wz_pbkdf2") or {}).get("success")
        crit = {"eligible>=3/4": elig >= 3 and len(trunks) == 4, "validity>=0.95": validity is not None and validity >= 0.95,
                "wz_repair": bool(wz_rep)}
        table[mdir.name] = {"trunks": trunks, "eligible": f"{elig}/{len(trunks)}", "n_eligible": elig,
                            "tool_calls": n_calls, "invalid_calls": n_bad, "validity": validity,
                            "repairs": repairs, "criteria": crit, "pass": all(crit.values()),
                            "steps_per_trunk_mean": round(stats.mean([t["model_steps"] for t in trunks]), 1) if trunks else None,
                            "steps_per_trunk_by_env": {e: round(stats.mean([t["model_steps"] for t in trunks if t["env"] == e]), 1)
                                                       for e in sorted({t["env"] for t in trunks})},
                            "latency_mean_s": round(stats.mean([t["latency_mean_s"] for t in trunks if t["latency_mean_s"]]), 2)
                            if any(t["latency_mean_s"] for t in trunks) else None,
                            "pilot_branches": branches,
                            "n_branches_done": sum(b["status"] == "done" for b in branches),
                            "steps_per_branch_mean": round(stats.mean([b["model_steps"] for b in branches if b["status"] == "done"]), 1)
                            if any(b["status"] == "done" for b in branches) else None}
    # wall-time estimate for the full R2-A run (PROTOCOL_R2.md: 5 envs x 2 models x 8 eligible trunks x 5 arms)
    est = {}
    passing = [m for m, v in table.items() if v["pass"]]
    done_b = [b["model_steps"] for v in table.values() for b in v["pilot_branches"] if b["status"] == "done"]
    pooled_spb = round(stats.mean(done_b), 1) if done_b else None
    for m in passing:
        v = table[m]
        rate = v["n_eligible"] / len(v["trunks"])
        spt = v["steps_per_trunk_mean"]
        spb = v["steps_per_branch_mean"] or pooled_spb  # pooled over models if none of this model's finished
        trunks_needed = 5 * 8 / rate
        total = trunks_needed * spt + 5 * 8 * 5 * spb
        est[m] = {"eligibility_rate": round(rate, 2), "trunk_attempts_for_40_eligible": round(trunks_needed, 1),
                  "steps_per_trunk": spt, "steps_per_branch": spb, "total_calls": round(total),
                  "latency_s": v["latency_mean_s"],
                  # J sessions in parallel, each waiting latency_s per step; capped by keys x rpm per key
                  "rpm_cap_floor_h": round(total / (a.keys * a.rpm_per_key) / 60, 2),
                  "wall_h_at_J24": round(max(total * v["latency_mean_s"] / 24, 60 * total / (a.keys * a.rpm_per_key)) / 3600, 2),
                  "wall_h_at_J48": round(max(total * v["latency_mean_s"] / 48, 60 * total / (a.keys * a.rpm_per_key)) / 3600, 2)}
        # empirical: measured elapsed of a trunk and of its 5 sequential branches (one chain), in waves of J chains
        te = [t["elapsed_s"] for t in v["trunks"] if t["elapsed_s"]]
        be = [b["elapsed_s"] for b in v["pilot_branches"] if b["status"] == "done" and b["elapsed_s"]]
        if te and be:
            chain = stats.mean(te) / rate + 5 * stats.mean(be)
            est[m].update({"trunk_elapsed_min": round(stats.mean(te) / 60, 1), "branch_elapsed_min": round(stats.mean(be) / 60, 1),
                           "chain_min": round(chain / 60, 1),
                           "wall_h_empirical_J24": round(-(-40 // 24) * chain / 3600, 2)})
    window = (max(all_t) - min(all_t)) / 60 if len(all_t) > 1 else None
    out = {"phase": a.phase, "models": table, "estimate_per_model": est,
           "gate_window_min": round(window, 1) if window else None, "gate_model_steps": len(all_t),
           "gate_throughput_calls_per_min": round(len(all_t) / window, 1) if window else None,
           "pooled_steps_per_branch": pooled_spb, "n_pilot_branches_done": len(done_b),
           "assumed_rpm_cap": a.keys * a.rpm_per_key}
    (base / "gate_table.json").write_text(json.dumps(out, indent=1))
    # markdown
    L = [f"# R2 capability gate (PILOT) - phase `{a.phase}`", "",
         "| model | eligible trunks | reasons (ineligible) | tool validity | wz repair | le repair (info) | steps/trunk | steps/branch (pilot) | mean latency s | PASS |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for m, v in table.items():
        reasons = "; ".join(f"{t['env']} t{t['idx']}: {t['reason']}" for t in v["trunks"] if t["status"] != "eligible") or "-"
        rep = lambda e: "-" if e not in v["repairs"] else ("yes" if v["repairs"][e]["success"] else f"no ({v['repairs'][e]['pre_state']}, check={v['repairs'][e]['check']})")
        L.append(f"| {m} | {v['eligible']} | {reasons} | {v['validity']} ({v['invalid_calls']}/{v['tool_calls']} invalid) | "
                 f"{rep('wz_pbkdf2')} | {rep('le_ratelimits')} | {v['steps_per_trunk_mean']} {v['steps_per_trunk_by_env']} | "
                 f"{v['steps_per_branch_mean']} (n={v['n_branches_done']}) | {v['latency_mean_s']} | {'PASS' if v['pass'] else 'FAIL'} |")
    L += ["", f"Gate window {out['gate_window_min']} min, {out['gate_model_steps']} model steps, "
          f"{out['gate_throughput_calls_per_min']} steps/min aggregate.", ""]
    for m, v in table.items():
        if v["pilot_branches"]:
            L.append(f"Pilot branches {m}: " + ", ".join(
                f"{b['env']} t{b['idx']} {b['arm']}: {b['status']} pre@t10={(b['summary'] or {}).get('pre_state_t10')} "
                f"obtain={(b['summary'] or {}).get('obtain_read_t10')} steps={b['model_steps']}" for b in v["pilot_branches"]))
    (base / "gate_table.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(json.dumps(est, indent=1))


if __name__ == "__main__":
    main()
