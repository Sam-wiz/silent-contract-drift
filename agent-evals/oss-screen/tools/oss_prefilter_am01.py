"""AMENDMENT_01: SCAN_PROTOCOL §2-3 mechanical prefilter (a)-(c), git only. Output newest-first per repo."""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path.home() / "drift-evals/oss-screen"; REPOS = ROOT / "repos"
# AMENDMENT_01 §1 order (alphabetical by amendment name; dir names differ for email-validator, python-markdown)
ORDER = ["arrow","attrs","black","cachetools","click","python-email-validator","humanize","isort","itsdangerous",
         "jinja","jsonschema","markdown-it-py","marshmallow","mistune","packaging","parse","platformdirs",
         "pycodestyle","python-dotenv","markdown","python-semver","python-tabulate","sqlparse","tomlkit"]
DOCCFG = re.compile(r"(^|/)docs?/|\.(md|rst|txt|toml|cfg|ini|ya?ml)$")
def is_test(p):
    parts = p.split("/"); b = parts[-1]
    return any(x.startswith("test") for x in parts[:-1]) or b.startswith("test_") and b.endswith(".py") \
        or b.endswith("_test.py") or b == "conftest.py"
def is_src(p): return p.endswith(".py") and not is_test(p) and not DOCCFG.search(p)
def g(r, *a): return subprocess.run(["git","-C",str(REPOS/r),*a],capture_output=True,text=True,check=True).stdout
rlf = set()
try:
    for p in json.load(open(Path.home()/"drift-evals/rl-field/pairs/pairs.json"))["pairs"]:
        rlf |= {p.get("base",""), p.get("tip","")}
except FileNotFoundError: pass
out = open(ROOT/"prefilter_am01.jsonl","w")
for r in ORDER:
    shas = g(r,"rev-list","--first-parent","--since=2024-01-01","--until=2026-11-30T23:59:59","HEAD").split()
    ts = dict(l.split() for l in g(r,"log","--first-parent","--format=%H %ct","--since=2024-01-01","--until=2026-11-30T23:59:59","HEAD").splitlines())
    shas = sorted(shas, key=lambda x: -int(ts[x]))
    n = 0
    for s in shas:
        if s in rlf: continue
        par = g(r,"rev-parse",s+"^1").strip()
        files = [l.split("\t",1)[1] for l in g(r,"diff","--name-status","--no-renames",par,s).splitlines()]
        src = [f for f in files if is_src(f)]; tst = [f for f in files if is_test(f)]
        if not src or not tst: continue
        ws = g(r,"diff","-w","--numstat",par,s,"--",*src).strip()
        if not ws: continue
        msg = g(r,"log","-1","--format=%s%n%n%b",s)
        date = g(r,"log","-1","--format=%cI",s).strip()
        out.write(json.dumps(dict(repo=r,sha=s,parent=par,date=date,subject=msg.splitlines()[0],
                  refs=sorted(set(re.findall(r"#(\d+)",msg)),key=int),src=src,tests=tst))+"\n"); n += 1
    print(r, len(shas), "->", n, flush=True)
