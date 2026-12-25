"""AMENDMENT_01 view. Show one candidate for SCAN_PROTOCOL §4 reading. Usage: oss_view.py <idx>  (idx in round-robin order)"""
import json, re, subprocess, sys
from pathlib import Path
ROOT = Path.home()/"drift-evals/oss-screen"; REPOS = ROOT/"repos"
ORDER = ["arrow","attrs","black","cachetools","click","python-email-validator","humanize","isort","itsdangerous","jinja","jsonschema","markdown-it-py","marshmallow","mistune","packaging","parse","platformdirs","pycodestyle","python-dotenv","markdown","python-semver","python-tabulate","sqlparse","tomlkit"]
EXCL = re.compile(r"(^|/)(changelog|changes|history|news|release[-_ ]?notes)[^/]*$|(^|/)(changelog\.d|news|newsfragments|changes)/|(^|/)tests?/", re.I)
DOCEXT = (".md",".rst",".txt",".json",".yaml",".yml")
def rr():
    by = {}
    for l in open(ROOT/"with_issue_am01.jsonl"):
        c = json.loads(l); by.setdefault(c["repo"], []).append(c)
    out, i = [], 0
    while any(i < len(by.get(r, [])) for r in ORDER):
        for r in ORDER:
            if i < len(by.get(r, [])): out.append(by[r][i])
        i += 1
    return out
def g(repo, *a): return subprocess.run(["git","-C",str(REPOS/repo),*a],capture_output=True,text=True).stdout
if __name__ == "__main__":
    L = rr()
    if sys.argv[1] == "list":
        for k, c in enumerate(L): print(k, c["repo"], c["sha"][:8], c["date"][:10], "#%d"%c["issue_number"], c["issue_title"][:70])
        sys.exit()
    c = L[int(sys.argv[1])]; repo = c["repo"]
    print(f"== {c['repo']} {c['sha']} parent {c['parent'][:10]} {c['date'][:10]}\n   {c['subject']}\n   issue #{c['issue_number']} via {c['issue_via']}: {c['issue_title']}")
    print("   body:", re.sub(r"\s+"," ",c["issue_body"])[:900])
    print("-- src/test files:", c["src"], c["tests"])
    diff = g(repo, "diff", c["parent"], c["sha"], "--", *c["src"])
    print(diff[:int(sys.argv[2]) if len(sys.argv)>2 else 2500])
    idents = set(re.findall(r"^[-+].*?\b([A-Za-z_][A-Za-z0-9_]{5,})\b", diff, re.M)) - {"return","import","self","raise","assert","False","None","True","isinstance","string","length"}
    docs = [p for p in g(repo, "ls-tree", "-r", "--name-only", c["parent"]).split() if p.endswith(DOCEXT) and not EXCL.search(p)]
    print("-- doc files at parent:", len(docs))
    tw = set(re.findall(r"`([^`]{3,40})`", c["issue_title"]+" "+c["issue_body"][:600])) | set(re.findall(r"\b([a-z]+_[a-z_]+|[A-Z][a-z]+[A-Z]\w+)\b", c["issue_title"]))
    words = sorted(idents, key=len, reverse=True)[:12] + sorted(w for w in tw if not re.search(r"[\\()\[\]*+?{}|^$]", w))[:8]
    if words and docs:
        pat = "|".join(map(re.escape, words))
        hits = g(repo, "grep", "-n", "-I", "-E", pat, c["parent"], "--", *docs)
        print("-- doc hits for", words); print(hits[:1500])
