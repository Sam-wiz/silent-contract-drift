"""Agent-eval hygiene scanner: which instruction text would a coding-agent CLI load here?

    python3 scan.py <workdir> [--client claude|codex|agy|devin|all] [--json]

Exit status 1 if any file outside the workdir would be loaded (an ancestor or
user-level instruction file), 0 otherwise. Rules were verified empirically with
canary.py (planted random tokens; see README.md) on these versions:
Claude Code 2.1.337, codex-cli 0.172.0, Antigravity agy 1.5.24, Devin CLI
(Nov 2026). Re-run canary.py after upgrading a CLI; rules change.

Claude Code
  - every folder from the workdir up to /: CLAUDE.md, .claude/CLAUDE.md, .claude/rules/*.md,
    and CLAUDE.local.md (the last one not under --setting-sources project)
  - AGENTS.md from every folder up to /, but only if no non-empty CLAUDE.md exists anywhere in that chain
  - @path imports inside loaded files are followed
  - ~/.claude/CLAUDE.md and the per-folder auto-memory (~/.claude/projects/<path>/memory/MEMORY.md)
  - git roots do not stop the walk
  - disable: CLAUDE_CODE_DISABLE_CLAUDE_MDS=1, or settings {"claudeMdExcludes": [...]}; --bare needs an API key
Codex CLI
  - AGENTS.override.md, else AGENTS.md, in every folder from the git root down to the workdir
    (the workdir only, if there is no git repo); ~/.codex/AGENTS.md unless --ignore-user-config
  - disable: -c project_doc_max_bytes=0
Antigravity (agy)
  - AGENTS.md and GEMINI.md from the git root down to the workdir (the workdir only without git)
Devin CLI
  - AGENTS.md, AGENT.md and CLAUDE.md from the git root down to the workdir (the workdir only without git)
"""
import argparse
import json
import re
import sys
from pathlib import Path

HOME = Path.home()


def git_root(d: Path) -> Path | None:
    for p in [d, *d.parents]:
        if (p / ".git").exists():
            return p
    return None


def nonempty(p: Path) -> bool:
    return p.is_file() and p.read_text(errors="replace").strip() != ""


def imports(p: Path, seen: set) -> list[Path]:
    out = []
    for m in re.finditer(r"(?<![\w`])@([~\w./-]+\.\w+)", p.read_text(errors="replace")):
        t = Path(m.group(1)).expanduser()
        t = t if t.is_absolute() else (p.parent / t)
        t = t.resolve()
        if t.is_file() and t not in seen:
            seen.add(t)
            out += [t, *imports(t, seen)]
    return out


def claude(work: Path, local: bool = True) -> list[Path]:
    chain = [work, *work.parents]
    found, has_claude = [], False
    for d in chain:
        for rel in ["CLAUDE.md", ".claude/CLAUDE.md"] + (["CLAUDE.local.md"] if local else []):
            if nonempty(d / rel):
                found.append(d / rel)
                has_claude = has_claude or rel != "CLAUDE.local.md"
        rules = d / ".claude" / "rules"
        if rules.is_dir():
            found += sorted(p for p in rules.rglob("*.md") if nonempty(p))
    if not has_claude:
        found += [d / "AGENTS.md" for d in chain if nonempty(d / "AGENTS.md")]
    user = HOME / ".claude" / "CLAUDE.md"
    if nonempty(user):
        found.append(user)
    mem = HOME / ".claude" / "projects" / str(work).replace("/", "-").replace(".", "-") / "memory" / "MEMORY.md"
    if nonempty(mem):
        found.append(mem)
    seen = set(p.resolve() for p in found)
    for p in list(found):
        found += imports(p, seen)
    return found


def walk_to_root(work: Path, names: list[str], override: dict | None = None) -> list[Path]:
    root = git_root(work)
    dirs = [work] if root is None else [d for d in [work, *work.parents] if d == root or root in d.parents]
    found = []
    for d in reversed(dirs):
        for n in names:
            o = (override or {}).get(n)
            if o and nonempty(d / o):
                found.append(d / o)
            elif nonempty(d / n):
                found.append(d / n)
    return found


def codex(work: Path) -> list[Path]:
    found = walk_to_root(work, ["AGENTS.md"], {"AGENTS.md": "AGENTS.override.md"})
    user = HOME / ".codex" / "AGENTS.md"
    return found + ([user] if nonempty(user) else [])


CLIENTS = {
    "claude": claude,
    "codex": codex,
    "agy": lambda w: walk_to_root(w, ["AGENTS.md", "GEMINI.md"]),
    "devin": lambda w: walk_to_root(w, ["AGENTS.md", "AGENT.md", "CLAUDE.md"]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workdir")
    ap.add_argument("--client", default="all", choices=["all", *CLIENTS])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    work = Path(a.workdir).expanduser().resolve()
    report, outside = {}, False
    for name in (CLIENTS if a.client == "all" else [a.client]):
        rows = []
        for p in CLIENTS[name](work):
            inside = p.resolve() == work or work in p.resolve().parents
            outside = outside or not inside
            rows.append({"path": str(p), "inside_workdir": inside, "bytes": p.stat().st_size})
        report[name] = rows
    if a.json:
        print(json.dumps({"workdir": str(work), "loads": report, "outside_files": outside}, indent=1))
    else:
        for name, rows in report.items():
            print(f"{name}:")
            for r in rows or [{"path": "(nothing)", "inside_workdir": True, "bytes": 0}]:
                flag = "" if r["inside_workdir"] else "   <-- OUTSIDE THE WORKDIR"
                print(f"  {r['path']}{flag}")
        print("\nRESULT:", "instruction files outside the workdir would be loaded" if outside else "clean")
    sys.exit(1 if outside else 0)


if __name__ == "__main__":
    main()
