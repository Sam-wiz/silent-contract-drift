"""Fetch full diffs (read-only) for candidates whose prefetched patch was truncated or empty,
for the owner's full-diff check of exclusion proposals (ilya condition, 2026-12-24)."""
import json, glob, subprocess, pathlib, concurrent.futures as cf
OUT = pathlib.Path("triage_input/full")
def need(p):
    d = json.load(open(p))
    return d if any(f["patch_truncated"] or not f["patch"] for f in d["files"]) else None
def fetch(d):
    o = OUT / f"n{d['n']:04d}.diff"
    if o.exists(): return
    r = subprocess.run(["gh", "api", "-H", "Accept: application/vnd.github.diff",
                        f"repos/{d['repo']}/commits/{d['sha']}"], capture_output=True)
    o.write_bytes(r.stdout[:3_000_000] if r.returncode == 0 else b"__ERROR__ " + r.stderr[:300])
ds = [d for d in (need(p) for p in sorted(glob.glob("triage_input/n*.json"))) if d]
with cf.ThreadPoolExecutor(6) as ex: list(ex.map(fetch, ds))
print(len(ds), "needed;", sum(1 for p in OUT.glob("*.diff") if p.read_bytes().startswith(b"__ERROR__")), "errors")
