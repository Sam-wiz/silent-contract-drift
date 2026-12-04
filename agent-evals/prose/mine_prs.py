"""Ecological check: how often does a contract-like file change on the base branch
while an agent-authored pull request is open? (Read-only GitHub API; no agents.)

    python3 mine_prs.py sample      # sample merged agent PRs, October 2026
    python3 mine_prs.py fetch       # per PR: timing, base-branch commits in the open window, files
    python3 mine_prs.py summary     # rates -> results/mining/summary.json

Agents: Devin (app/devin-ai-integration), Copilot coding agent (app/copilot-swe-agent),
and Codex (head branch prefix codex/). Sample: up to PER_DAY merged PRs per agent
per day of October 2026, from search results sorted by creation time.

A PR is *exposed* when a commit that landed on its base branch between PR creation
and merge touched a contract-like file (prose docs, schemas, config; see classify()).
Changes to files the PR itself touched, and changes within MERGE_SLACK seconds
of the merge, are excluded (squash and rebase merges land the PR's own work on
the base branch at merge time). It is *linked* when the PR's own diff mentions that file's name. It was *updated
after* when the PR received a commit after the first such change. Linked-and-not-
updated is an upper bound on silent drift; linkage by name is a crude proxy.
"""
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "mining"
AGENTS = {"devin": "author:app/devin-ai-integration", "copilot": "author:app/copilot-swe-agent", "codex": "head:codex/"}
PER_DAY = 4
MAX_COMMITS = 40
MERGE_SLACK = 120


def gh(path: str, params: dict | None = None, accept: str | None = None):
    cmd = ["gh", "api", "-X", "GET", path]
    for k, v in (params or {}).items():
        cmd += ["-f", f"{k}={v}"]
    if accept:
        cmd += ["-H", f"Accept: {accept}"]
    for attempt in range(4):
        try:
            cp = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            time.sleep(10)
            continue
        if cp.returncode == 0:
            return cp.stdout if accept else json.loads(cp.stdout)
        err = cp.stderr + cp.stdout
        if "rate limit" in err.lower() or "secondary" in err.lower():
            time.sleep(60 * (attempt + 1))
            continue
        return None
    return None


def classify(path: str) -> str | None:
    p = path.lower()
    name = p.rsplit("/", 1)[-1]
    if p.startswith(".github/") or name in ("changelog.md", "license", "license.md", "contributing.md", "code_of_conduct.md"):
        return None
    if re.search(r"(package-lock|yarn\.lock|pnpm-lock|poetry\.lock|cargo\.lock|go\.sum|uv\.lock)", name):
        return None
    if name.startswith("readme"):
        return "readme"
    if re.search(r"\.(sql|prisma|graphql|gql|proto|avsc)$", name) or "migration" in p \
            or re.search(r"(openapi|swagger|schema)[^/]*\.(ya?ml|json)$", name):
        return "schema"
    if re.search(r"\.(md|mdx|rst|adoc|txt)$", name):
        return "prose"
    if re.search(r"\.(ya?ml|toml|ini|cfg)$", name) or (name.endswith(".json") and re.search(r"(config|settings|flags|rules|policy)", p)):
        return "config"
    return None


def sample():
    OUT.mkdir(parents=True, exist_ok=True)
    prs = []
    for agent, q in AGENTS.items():
        for day in range(1, 32):
            d = f"2026-10-{day:02d}"
            res = gh("search/issues", {"q": f"is:pr is:merged is:public {q} created:{d}", "sort": "created",
                                       "order": "asc", "per_page": PER_DAY})
            for it in (res or {}).get("items", []):
                repo = it["repository_url"].split("/repos/")[1]
                prs.append({"agent": agent, "repo": repo, "number": it["number"], "url": it["html_url"]})
            time.sleep(2.2)  # search API: 30 requests/minute
        print(agent, sum(p["agent"] == agent for p in prs), flush=True)
    (OUT / "sample.json").write_text(json.dumps(prs, indent=0))


def fetch():
    prs = json.loads((OUT / "sample.json").read_text())
    path = OUT / "prs.json"
    done = {f"{d['repo']}#{d['number']}": d for d in json.loads(path.read_text())} if path.exists() else {}
    for i, p in enumerate(prs):
        key = f"{p['repo']}#{p['number']}"
        if key in done:
            continue
        rec = dict(p)
        pr = gh(f"repos/{p['repo']}/pulls/{p['number']}")
        if not pr or not pr.get("merged_at"):
            rec["error"] = "unavailable"
            done[key] = rec
            continue
        rec.update(created=pr["created_at"], merged=pr["merged_at"], base=pr["base"]["ref"],
                   open_hours=(time.mktime(time.strptime(pr["merged_at"], "%Y-%m-%dT%H:%M:%SZ"))
                               - time.mktime(time.strptime(pr["created_at"], "%Y-%m-%dT%H:%M:%SZ"))) / 3600)
        files = gh(f"repos/{p['repo']}/pulls/{p['number']}/files", {"per_page": 100}) or []
        rec["pr_files"] = [f["filename"] for f in files]
        diff_text = "\n".join((f.get("patch") or "") for f in files)
        pr_commits = gh(f"repos/{p['repo']}/pulls/{p['number']}/commits", {"per_page": 100}) or []
        rec["pr_commit_times"] = [c["commit"]["committer"]["date"] for c in pr_commits]
        own = {c["sha"] for c in pr_commits}
        base_commits = gh(f"repos/{p['repo']}/commits", {"sha": pr["base"]["ref"], "since": pr["created_at"],
                                                         "until": pr["merged_at"], "per_page": 100}) or []
        changes = []
        for c in base_commits[:MAX_COMMITS]:
            if c["sha"] in own or len(c.get("parents", [])) > 1:
                continue  # the PR's own commits, or merge commits (incl. the PR's merge)
            detail = gh(f"repos/{p['repo']}/commits/{c['sha']}")
            for f in (detail or {}).get("files", []):
                kind = classify(f["filename"])
                if kind:
                    base_name = f["filename"].rsplit("/", 1)[-1]
                    changes.append({"file": f["filename"], "kind": kind, "time": c["commit"]["committer"]["date"],
                                    "linked": base_name in diff_text or f["filename"] in rec["pr_files"],
                                    "touched_by_pr": f["filename"] in rec["pr_files"]})
        rec["base_commits_in_window"] = len(base_commits)
        rec["contract_changes"] = changes
        done[key] = rec
        if i % 10 == 0:
            path.write_text(json.dumps(list(done.values()), indent=0))
            print(f"{i + 1}/{len(prs)}", flush=True)
    path.write_text(json.dumps(list(done.values()), indent=0))


def _ts(t: str) -> float:
    return time.mktime(time.strptime(t, "%Y-%m-%dT%H:%M:%SZ"))


def genuine(r: dict) -> list:
    """Base-branch contract changes made by others while the PR was open.

    GitHub's squash commit is timestamped up to a second before merged_at, and
    rebase merges replay the PR's commits onto the base; both touch the PR's own
    files. Drop changes to files the PR touched and changes within MERGE_SLACK
    seconds of the merge."""
    end = _ts(r["merged"]) - MERGE_SLACK
    return [c for c in r["contract_changes"] if not c["touched_by_pr"] and _ts(c["time"]) < end]


def summary():
    recs = [r for r in json.loads((OUT / "prs.json").read_text()) if "error" not in r]
    for r in recs:
        r["raw_changes"], r["contract_changes"] = r["contract_changes"], genuine(r)
    res = {}
    for agent in [*AGENTS, "all"]:
        s = [r for r in recs if agent == "all" or r["agent"] == agent]
        if not s:
            continue
        exposed = [r for r in s if r["contract_changes"]]
        linked = [r for r in s if any(c["linked"] for c in r["contract_changes"])]
        def updated_after(r):
            first = min(c["time"] for c in r["contract_changes"] if c["linked"])
            return any(t > first for t in r["pr_commit_times"])
        upd = [r for r in linked if updated_after(r)]
        hours = sorted(r["open_hours"] for r in s)
        res[agent] = {
            "prs": len(s), "median_open_hours": hours[len(hours) // 2],
            "share_open_over_24h": sum(h > 24 for h in hours) / len(s),
            "raw_exposed_before_filter": sum(bool(r["raw_changes"]) for r in s),
            "exposed": len(exposed), "exposed_by_kind": Counter(c["kind"] for r in exposed for c in {x["kind"]: x for x in r["contract_changes"]}.values()),
            "linked": len(linked), "linked_updated_after": len(upd), "linked_not_updated": len(linked) - len(upd),
            "linked_examples": [r["url"] for r in linked][:15],
        }
        print(agent, {k: v for k, v in res[agent].items() if k != "linked_examples"})
    (OUT / "summary.json").write_text(json.dumps(res, indent=1, default=dict))


if __name__ == "__main__":
    {"sample": sample, "fetch": fetch, "summary": summary}[sys.argv[1]]()
