"""Build the pre-admission OSS manifest (SCAN_PROTOCOL §6, AMENDMENT_01 §3). Git reads only."""
import json, random, subprocess, hashlib, pathlib, re
R = pathlib.Path.home() / "drift-evals/oss-screen"
ORDER = ["arrow","attrs","black","cachetools","click","email-validator","humanize","isort","itsdangerous","jinja",
         "jsonschema","markdown-it-py","marshmallow","mistune","packaging","parse","platformdirs","pycodestyle",
         "python-dotenv","python-markdown","python-semver","python-tabulate","sqlparse","tomlkit"]
log = [json.loads(l) for l in open(R / "scan_log_am01.jsonl")]
inc = [r for r in log if r.get("decision") == "include"]
pool = {(r["repo"], r["sha"]): r for r in map(json.loads, open(R / "with_issue_am01.jsonl"))}

def git(repo, *a):
    return subprocess.run(["git", "-C", str(R / "repos" / repo), *a], capture_output=True, text=True, check=True).stdout

def licence(repo, parent):
    names = git(repo, "ls-tree", "--name-only", parent).split()
    lic = [n for n in names if re.match(r"(?i)^(licen[cs]e|copying)", n)]
    if not lic:
        return {"file": None, "first_line": None}
    txt = git(repo, "show", f"{parent}:{lic[0]}")
    first = next((l.strip() for l in txt.splitlines() if l.strip()), "")
    kind = ("MIT" if "Permission is hereby granted" in txt else
            "BSD-3-Clause" if "Neither the name" in txt else
            "BSD-2-Clause" if "Redistribution and use" in txt else
            "Apache-2.0" if "Apache License" in txt else "UNKNOWN")
    return {"file": lic[0], "first_line": first, "kind": kind}

# round-robin in §1 order, newest first within repo (scan_log order is already newest first per repo)
by_repo = {}
for r in sorted(inc, key=lambda r: r["idx"]):
    by_repo.setdefault(r["repo"], []).append(r)
for k in by_repo:
    by_repo[k].sort(key=lambda r: pool[(r["repo"], r["sha"])]["date"], reverse=True)
ordered, p = [], 0
while len(ordered) < min(20, len(inc)):
    for repo in ORDER:
        if p < len(by_repo.get(repo, [])):
            ordered.append(by_repo[repo][p])
    p += 1

def test_command(repo, tests):
    """Builder change B1 (disclosed): black's hidden tests under tests/data/cases/ are data files that
    tests/test_format.py parametrizes by name; pytest does not collect them directly."""
    py = [t for t in tests if t.endswith(".py")]
    cases = [t for t in py if repo == "black" and t.startswith("tests/data/cases/")]
    rest = [t for t in py if t not in cases]
    parts = rest[:]
    if cases:
        names = " or ".join(pathlib.PurePosixPath(t).stem for t in cases)
        parts.append(f'tests/test_format.py -k "test_simple_format and ({names})"')
    return "python -m pytest -q " + " ".join(parts)

rng = random.Random(20261225)
tasks = []
for r in ordered:
    w = pool[(r["repo"], r["sha"])]
    tests = w["tests"]
    tasks.append({
        "task": len(tasks) + 1, "scan_idx": r["idx"], "repo": r["repo"],
        "license": licence(r["repo"], r["parent"]),
        "parent_sha": r["parent"], "fix_sha": r["sha"], "fix_date": w["date"],
        "D_path": r["D_path"], "D_lines": r["D_lines"], "D_quote": r["D_quote"], "D_cluster": r["D_cluster"],
        "issue_number": w["issue_number"], "issue_via": w.get("issue_via"),
        "issue_title": w["issue_title"], "issue_body": w["issue_body"],
        "src_files": w["src"], "hidden_test_files": tests,
        "test_command": test_command(r["repo"], tests),
        "LA_order": "LA" if rng.random() < 0.5 else "AL",
    })
man = {"protocol": "SCAN_PROTOCOL d397bb8f + AMENDMENT_01 (sha256 prefix 1951db75526ab29b)",
       "status": "pre-admission: §4 passed; §5 admission not run (needs Samrudh's install yes)",
       "builder_changes": ["B1: black tests/data/cases/*.py hidden tests run via tests/test_format.py -k test_simple_format over the case names (pytest does not collect data cases)"],
       "seed": 20261225, "n_counted": len(tasks),
       "n_repos": len({t["repo"] for t in tasks}), "tasks": tasks}
out = R / "manifest_pre_admission.json"
out.write_text(json.dumps(man, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
print(out, hashlib.sha256(out.read_bytes()).hexdigest())
for t in tasks:
    print(t["task"], t["scan_idx"], t["repo"], t["license"].get("kind"), t["D_cluster"], t["LA_order"], t["hidden_test_files"])
