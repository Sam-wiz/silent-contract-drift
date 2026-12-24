"""C1: build the search-ordered candidate list from step-1 raw results (protocol §3.5). No decisions here.
Order: query order, then the order GitHub returned; a commit seen in an earlier query is not repeated."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
RAW = HERE / "search_raw"

def main():
    langs = json.loads((RAW / "repo_lang.json").read_text())
    seen, out = set(), []
    for i in range(15):
        d = json.loads((RAW / f"q{i:02d}.json").read_text())
        for it in d["items"]:
            if langs.get(it["repo"]) != "Python" or it["fork"] or it["sha"] in seen:
                continue
            seen.add(it["sha"])
            out.append({"n": len(out) + 1, "query": d["query"], "repo": it["repo"], "sha": it["sha"],
                        "date": it["date"], "msg": it["msg"]})
    (HERE / "C1_CANDIDATES.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
    print(len(out), "candidates;", len({r['repo'] for r in out}), "repos")

if __name__ == "__main__":
    main()
