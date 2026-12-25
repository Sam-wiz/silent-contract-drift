"""SCAN_PROTOCOL §3(d): resolve #N refs (commit msg, else PR body) to a same-repo issue. Read-only gh API."""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path.home() / "drift-evals/oss-screen"
SLUG = {"attrs":"python-attrs/attrs","black":"psf/black","click":"pallets/click","python-email-validator":"JoshData/python-email-validator",
 "humanize":"python-humanize/humanize","isort":"PyCQA/isort","jsonschema":"python-jsonschema/jsonschema","markdown-it-py":"executablebooks/markdown-it-py",
 "packaging":"pypa/packaging","pycodestyle":"PyCQA/pycodestyle","markdown":"Python-Markdown/markdown","python-semver":"python-semver/python-semver",
 "sqlparse":"andialbrecht/sqlparse","tomlkit":"python-poetry/tomlkit",
 "arrow":"arrow-py/arrow","cachetools":"tkem/cachetools","itsdangerous":"pallets/itsdangerous","jinja":"pallets/jinja",
 "marshmallow":"marshmallow-code/marshmallow","mistune":"lepture/mistune","parse":"r1chardj0n3s/parse",
 "platformdirs":"tox-dev/platformdirs","python-dotenv":"theskumar/python-dotenv","python-tabulate":"astanin/python-tabulate"}
cache_p = ROOT/"gh_cache.json"; cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
def api(path):
    if path not in cache:
        r = subprocess.run(["gh","api",path],capture_output=True,text=True)
        cache[path] = json.loads(r.stdout) if r.returncode == 0 else None
    return cache[path]
def issue(repo, n):
    d = api(f"repos/{SLUG[repo]}/issues/{n}")
    if not d or d.get("pull_request"): return None, d
    return d, None
CAP = int(sys.argv[1]) if len(sys.argv) > 1 else 40
hits = {}
out = open(ROOT/"with_issue_am01.jsonl","w")
for line in open(ROOT/"prefilter_am01.jsonl"):
    c = json.loads(line); found = None; via = None
    if hits.get(c["repo"], 0) >= CAP: continue
    for n in c["refs"]:
        iss, pr = issue(c["repo"], n)
        if iss: found, via = iss, "commit"; break
        if pr and pr.get("pull_request"):
            body = (api(f"repos/{SLUG[c['repo']]}/pulls/{n}") or {}).get("body") or ""
            for m in sorted(set(re.findall(r"#(\d+)", body)), key=int):
                i2, _ = issue(c["repo"], m)
                if i2: found, via = i2, f"pr#{n}"; break
        if found: break
    if found:
        c.update(issue_number=found["number"], issue_title=found["title"], issue_body=found.get("body") or "", issue_via=via, slug=SLUG[c["repo"]])
        out.write(json.dumps(c)+"\n"); out.flush(); hits[c["repo"]] = hits.get(c["repo"], 0) + 1
    if len(cache) % 100 == 0: cache_p.write_text(json.dumps(cache))
cache_p.write_text(json.dumps(cache))
print(hits, "api calls cached:", len(cache))
