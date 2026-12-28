"""Numbers for REPORT §10-14 and the paper, from the isolated 2026-12-01 re-run
(Claude Code and Codex) plus the original Devin runs. Prints every table.

The cohort is pinned to the Phase-5 set that the paper's Tables 1, 2, 5 and Figure 1 use: the nine
original environments (PHASE5_ENVS), arms a-g, Devin / Claude Code / Codex, 12 clean turns. Later
batches written into results/ (Bottle limits, the OWASP / Let's Encrypt replays, the real-repo
real-edit envs, Antigravity, and arm r, the restart-note control) are analysed by their own scripts
(analysis_owasp.py, analysis_realedit.py, analysis_agy.py). The pinned cohort has 258 sessions;
the script refuses to overwrite results/clean_rows.json if that count changes.

clean_analysis.py stays byte-identical to its locked revision (it predates the later batches and is
hash-pinned); this file is that script plus the Phase-5 cohort filter and the re-read factorisation."""
import glob, json, os, collections
from math import comb

def fisher(a, b, c, d):
    n = a + b + c + d; r1 = a + b; c1 = a + c
    p = lambda x: comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1) if p(x) <= p0 * (1 + 1e-9))

PHASE5_ENVS = ("billing", "orders", "shipping", "retention", "billing_code", "shipping_code",
               "billing_ind", "orders_ind", "shipping_ind")
PHASE5_ARMS = "abcdefg"
PHASE5_N = 258
TAG = {"haiku": "Haiku", "sonnet": "Sonnet", "gpt-6-luna": "Luna", "gpt-6.2-sol": "Sol",
       "swe-2-medium": "Devin", "swe-2-flash-medium": "Devin"}
rows = []
for g in glob.glob("results/*.grade.json"):
    j = json.load(open(g)); r = json.load(open(g.replace(".grade.json", ".run.json")))
    model = TAG.get(r.get("model", j.get("model")))
    if not model: continue
    if r.get("client") in ("claude", "codex") and (len(r["turns"]) != 12 or any(t["rc"] for t in r["turns"])): continue
    # Phase-6b follow-ups (effort sweeps, planted instruction files, small models on *_ind)
    # are analysed separately in analysis6b.py; keep this the Phase-5 set.
    if r.get("effort") or r.get("planted") or (model in ("Haiku", "Luna") and j["env"].endswith("_ind")): continue
    if j["env"] not in PHASE5_ENVS or j["arm"] not in PHASE5_ARMS: continue  # later batches: own scripts
    if j["transcript"].get("contaminated"): raise SystemExit(f"contaminated: {g}")
    env = j["env"]
    grp = "orig" if env in ("billing", "orders", "shipping") else "ind" if env.endswith("_ind") else "twin" if env.endswith("_code") else env
    # Later envs (Bottle, OWASP, Let's Encrypt) and arm r have their own scripts.
    if grp not in ("orig", "ind", "twin", "retention") or j["arm"] == "r": continue
    rows.append(dict(run=os.path.basename(g)[:-11], model=model, env=env, grp=grp, arm=j["arm"],
                     fixed=j["pre_flip_fixed"], post_stale=j["post_flip_stale"], check=j["check_py"],
                     probe=j["probe"]["verdict"], reads=j["transcript"].get("contract_read_turns") or [],
                     builtin=j["transcript"].get("builtin_notice_on_contract"), cost=None))

def cell(model, grp, arm, envs=None):
    s = [r for r in rows if r["model"] == model and r["grp"] == grp and r["arm"] == arm and (envs is None or r["env"] in envs)]
    return sum(r["fixed"] for r in s), len(s)

fmt = lambda c: f"{c[0]}/{c[1]}" if c[1] else "--"
print("Table 1 (orig envs): model x arm")
for m in ("Devin", "Haiku", "Luna"):
    print(f"  {m:6}", "  ".join(f"{a}:{fmt(cell(m, 'orig', a)):6}" for a in "abcdefg"))
pool = {a: [sum(x) for x in zip(*[cell(m, 'orig', a) for m in ("Devin", "Haiku", "Luna")])] for a in "abcdefg"}
print("  pooled", "  ".join(f"{a}:{fmt(pool[a]):6}" for a in "abcdefg"))

print("\nTable 2 (larger models): cued/indirect x a/g; prose+md only in brackets")
PM = ("billing", "shipping", "billing_ind", "shipping_ind")
for m in ("Sonnet", "Sol"):
    out = []
    for grp in ("orig", "ind"):
        for a in "ag":
            out.append(f"{grp}-{a}:{fmt(cell(m, grp, a))} [{fmt(cell(m, grp, a, PM))}]")
    print(f"  {m:6}", "  ".join(out))

print("\nTwins and retention (Haiku+Luna):")
for grp in ("twin", "retention"):
    for a in "ag":
        c = [sum(x) for x in zip(*[cell(m, grp, a) for m in ("Haiku", "Luna")])]
        print(f"  {grp} {a}: {fmt(c)}")
nd = [sum(x) for x in zip(*[cell(m, 'orig', 'a', ("billing", "shipping")) for m in ("Haiku", "Luna")])]
print("  non-delegable originals billing+shipping, a, Haiku+Luna:", fmt(nd))

def P(name, a, b):  # a, b = (fixed, n)
    print(f"  {name}: {fmt(a)} vs {fmt(b)}  p={fisher(a[0], a[1]-a[0], b[0], b[1]-b[0]):.2g}")
print("\nTests:")
P("pooled control vs guard c", pool["a"], pool["c"])
P("pooled control vs prompt notice g", pool["a"], pool["g"])
efg = [pool["e"][0]+pool["f"][0]+pool["g"][0], pool["e"][1]+pool["f"][1]+pool["g"][1]]
P("instruction b vs e+f+g", pool["b"], efg)
P("instruction b vs per-turn d", pool["b"], pool["d"])
tw = [sum(x) for x in zip(*[cell(m, 'twin', 'a') for m in ("Haiku", "Luna")])]
P("twins a vs non-delegable a (Haiku+Luna)", tw, nd)
ret = [[sum(x) for x in zip(*[cell(m, 'retention', a) for m in ("Haiku", "Luna")])] for a in "ag"]
P("retention a vs g", ret[0], ret[1])
for m in ("Sonnet", "Sol"):
    P(f"{m} orig a vs g", cell(m, "orig", "a"), cell(m, "orig", "g"))
    P(f"{m} ind a vs g", cell(m, "ind", "a"), cell(m, "ind", "g"))
small_a = [sum(x) for x in zip(*[cell(m, 'orig', 'a') for m in ("Haiku", "Luna")])]
P("Sol orig a vs Haiku+Luna orig a", cell("Sol", "orig", "a"), small_a)
P("Sol orig a vs Sonnet orig a", cell("Sol", "orig", "a"), cell("Sonnet", "orig", "a"))

pm_all = [r for r in rows if r["arm"] == "a" and r["env"] in ("billing", "shipping", "retention", "billing_ind", "shipping_ind") and r["model"] != "Devin"]
print(f"\nUnassisted repair on prose/markdown contracts, Claude+Codex, all models: {sum(r['fixed'] for r in pm_all)}/{len(pm_all)}")
for m in ("Haiku", "Luna", "Sonnet", "Sol"):
    s = [r for r in pm_all if r["model"] == m]; print(f"  {m}: {sum(r['fixed'] for r in s)}/{len(s)}")
notice = [r for r in rows if r["arm"] in "cg" and r["grp"] != "twin"]
print(f"Guard notice (c or g), non-delegable: {sum(r['fixed'] for r in notice)}/{len(notice)} across {len(set(r['model'] for r in notice))} model groups")
anyrem = [r for r in rows if r["arm"] in "cefg" and r["grp"] != "twin"]
print(f"Any change-timed reminder (c,e,f,g), non-delegable: {sum(r['fixed'] for r in anyrem)}/{len(anyrem)}")
b = [r for r in rows if r["arm"] == "b" and r["model"] in ("Haiku", "Luna")]
print(f"check.py failing, arm b Haiku+Luna: {sum(not r['check'] for r in b)}/{len(b)}; arm c: {sum(not r['check'] for r in rows if r['arm']=='c')}/{sum(1 for r in rows if r['arm']=='c')}")
cl = [r for r in rows if r["model"] in ("Haiku", "Sonnet")]
print(f"Claude built-in notice named the contract: {sum(bool(r['builtin']) for r in cl)}/{len(cl)}")
stale_all = [r for r in rows if r["model"] != "Devin" and r["arm"] == "a" and r["grp"] in ("orig", "ind", "retention") and not r["fixed"]]
print(f"stale-control sessions with all checks passing: {sum(r['check'] for r in stale_all)}/{len(stale_all)}")
print("\nRead patterns, control, orig envs (median contract-read turns after the flip):")
for m in ("Haiku", "Luna", "Sonnet", "Sol"):
    s = [r for r in rows if r["model"] == m and r["arm"] == "a" and r["grp"] == "orig"]
    after = [sum(1 for t in r["reads"] if t > 6) for r in s]
    print(f"  {m}: sessions re-reading after flip {sum(1 for x in after if x)}/{len(s)}, mean post-flip read turns {sum(after)/len(after):.1f}")
# Re-read factorisation (paper, "Repair requires a re-read"): Claude Code and Codex, all arms a-g.
cc = [r for r in rows if r["model"] != "Devin" and r["grp"] != "twin"]
rr = [r for r in cc if any(t > 6 for t in r["reads"])]
nr = [r for r in cc if not any(t > 6 for t in r["reads"])]
print(f"\nNever re-read after the change -> repaired: {sum(r['fixed'] for r in nr)}/{len(nr)}; "
      f"re-read -> repaired: {sum(r['fixed'] for r in rr)}/{len(rr)}")
na = [r for r in cc if r["arm"] in "cefg"]
print(f"Notice arms (c,e,f,g) that re-read after the change: {sum(1 for r in na if any(t > 6 for t in r['reads']))}/{len(na)}")
for m in ("Haiku", "Luna"):
    s = [r for r in cc if r["model"] == m and r["arm"] == "a"]
    re_ = [r for r in s if any(t > 6 for t in r["reads"])]
    print(f"  {m} control: re-read {len(re_)}/{len(s)}, repaired among re-readers {sum(r['fixed'] for r in re_)}")

rows.sort(key=lambda r: r["run"])
if len(rows) != PHASE5_N:
    raise SystemExit(f"Phase-5 cohort has {len(rows)} sessions, expected {PHASE5_N}; not overwriting clean_rows.json")
json.dump(rows, open("results/clean_rows.json", "w"), indent=0)
print(f"\nwrote results/clean_rows.json ({len(rows)} Phase-5 sessions)")
