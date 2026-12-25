"""C1 step-1 commit search (protocol §3.5). Read-only GitHub API; raw results to search_raw/.
Commit search has no language qualifier, so the Python restriction is applied by repo language afterwards."""
import json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
RAW = HERE / "search_raw"
QUERIES = ['"OWASP" iterations', '"cheat sheet" update', '"Mozilla" "server side TLS"', '"ssl-config"',
           '"NIST" "800-63"', '"RFC" errata', '"per the spec"', '"to match the spec"', '"rate limit" docs update',
           '"deprecat" "per"', '"PEP 639"', '"core metadata" 2.4', 'tzdata', '"public suffix list"', '"IANA"']
DATE = "committer-date:2023-01-01..2026-12-01"

def gh(path, **params):
    args = ["gh", "api", "-X", "GET", path, "-H", "Accept: application/vnd.github+json"]
    for k, v in params.items():
        args += ["-f", f"{k}={v}"]
    for attempt in range(3):
        cp = subprocess.run(args, capture_output=True, text=True)
        if cp.returncode == 0:
            return json.loads(cp.stdout)
        time.sleep(30)
    raise RuntimeError(cp.stderr[-300:])

def main():
    langs = json.loads((RAW / "repo_lang.json").read_text()) if (RAW / "repo_lang.json").exists() else {}
    for i, q in enumerate(QUERIES):
        out = RAW / f"q{i:02d}.json"
        if not out.exists():
            items = []
            for page in (1, 2, 3):
                r = gh("search/commits", q=f"{q} {DATE}", per_page="100", page=str(page))
                items += r.get("items", [])
                time.sleep(3)
                if len(r.get("items", [])) < 100:
                    break
            out.write_text(json.dumps({"query": q, "total": r.get("total_count"), "items": [
                {"repo": it["repository"]["full_name"], "sha": it["sha"], "date": it["commit"]["committer"]["date"],
                 "msg": it["commit"]["message"][:400], "fork": it["repository"].get("fork")} for it in items]}, indent=0))
        d = json.loads(out.read_text())
        for it in d["items"]:
            if it["repo"] not in langs:
                try:
                    langs[it["repo"]] = gh(f"repos/{it['repo']}").get("language")
                except RuntimeError:
                    langs[it["repo"]] = None
                (RAW / "repo_lang.json").write_text(json.dumps(langs, indent=0))
        py = [it for it in d["items"] if langs.get(it["repo"]) == "Python" and not it["fork"]]
        print(f"q{i:02d} {q!r}: total {d['total']}, fetched {len(d['items'])}, python non-fork {len(py)}", flush=True)

if __name__ == "__main__":
    main()
