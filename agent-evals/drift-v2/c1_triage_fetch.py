"""Mechanical prefetch for C1 triage (A01 §5): commit message, file list with truncated patches, and
repository licence for candidates n=1..400 of C1_CANDIDATES.jsonl. Read-only GitHub API calls.
No decisions are made here. Output: triage_input/n####.json (gitignored), hashed in the triage log."""
import json, os, subprocess, sys, pathlib, concurrent.futures as cf

HERE = pathlib.Path(__file__).parent
OUT = HERE / "triage_input"; OUT.mkdir(exist_ok=True)
N_MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 400
PATCH_CAP = 4000

def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if r.returncode:
        return {"_error": r.stderr.strip()[:300]}
    return json.loads(r.stdout)

_lic = {}
def licence(repo):
    if repo not in _lic:
        d = gh(f"repos/{repo}")
        _lic[repo] = {"spdx": (d.get("license") or {}).get("spdx_id"), "fork": d.get("fork"),
                      "archived": d.get("archived"), "default_branch": d.get("default_branch"),
                      "stars": d.get("stargazers_count"), "error": d.get("_error")}
    return _lic[repo]

def fetch(row):
    p = OUT / f"n{row['n']:04d}.json"
    if p.exists():
        return
    c = gh(f"repos/{row['repo']}/commits/{row['sha']}")
    files = [{"filename": f.get("filename"), "status": f.get("status"), "additions": f.get("additions"),
              "deletions": f.get("deletions"), "patch": (f.get("patch") or "")[:PATCH_CAP],
              "patch_truncated": len(f.get("patch") or "") > PATCH_CAP} for f in c.get("files", [])]
    out = {"n": row["n"], "query": row["query"], "repo": row["repo"], "sha": row["sha"], "date": row["date"],
           "message": (c.get("commit") or {}).get("message", row["msg"]), "parents": [x["sha"] for x in c.get("parents", [])],
           "files": files, "n_files": len(c.get("files", [])), "repo_info": licence(row["repo"]), "error": c.get("_error")}
    p.write_text(json.dumps(out, indent=1))

rows = [json.loads(l) for l in open(HERE / "C1_CANDIDATES.jsonl")][:N_MAX]
for r in rows:  # repo info sequentially first (cache), then commits in parallel
    pass
with cf.ThreadPoolExecutor(6) as ex:
    list(ex.map(fetch, rows))
errs = [json.loads(p.read_text())["n"] for p in sorted(OUT.glob("n*.json")) if json.loads(p.read_text()).get("error")]
print(len(list(OUT.glob("n*.json"))), "fetched; errors:", errs)
