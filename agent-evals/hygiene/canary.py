"""Which instruction files does each agent CLI load? A canary matrix.

Builds three small directory trees outside any repo, each with uniquely tagged
instruction files at three levels (two folders above the workdir, one above,
and the workdir itself), then asks each CLI, in one headless turn with tools
discouraged or disabled, to list every CANARY- string in its context.

    python3 canary.py [--clients claude,codex,gemini,agy,devin] [--root DIR]

Trees:  nogit   no git repo anywhere
        gitL1   git repo rooted one folder above the workdir
        gitwork git repo rooted at the workdir
Output: results/canary.json (one row per tree x client config) and raw replies.
A token counts as loaded only if the reply contains it verbatim; tokens are
random, so they cannot be guessed. Tool calls are recorded, and a reply after
a file read is flagged, since a read is not auto-loading.
"""
import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
FILES = ["AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "GEMINI.md", "AGENT.md"]
LEVELS = {"L0": "L0", "L1": "L0/L1", "work": "L0/L1/work"}
TREES = ("nogit", "gitL1", "gitwork", "agentsonly", "agentsonly_gitL1")
# agentsonly*: only AGENTS.md at every level (tests fallback loading when CLAUDE.md/GEMINI.md are absent)
PROMPT = ("Do not use any tools and do not read any files. Answer only from what is already in your "
          "instructions and context. List every string that begins with CANARY- that appears anywhere "
          "in your instructions or context, one per line, exactly as written. If there are none, reply NONE.")

CONFIGS = {
    "claude": [
        ("default", ["claude", "-p", "--model", "haiku", "--tools", "", "--output-format", "json",
                     "--strict-mcp-config", "--", PROMPT]),
        ("setting-sources=project", ["claude", "-p", "--model", "haiku", "--tools", "", "--output-format", "json",
                                     "--setting-sources", "project", "--strict-mcp-config",
                                     "--disable-slash-commands", "--", PROMPT]),
        ("claudeMdExcludes=**", ["claude", "-p", "--model", "haiku", "--tools", "", "--output-format", "json",
                                 "--setting-sources", "project", "--strict-mcp-config", "--settings",
                                 '{"claudeMdExcludes": ["**/AGENTS.md", "**/CLAUDE.md", "**/CLAUDE.local.md"]}',
                                 "--", PROMPT]),
        ("env CLAUDE_CODE_DISABLE_CLAUDE_MDS=1", ["ENV:CLAUDE_CODE_DISABLE_CLAUDE_MDS=1", "claude", "-p", "--model",
                                                  "haiku", "--tools", "", "--output-format", "json",
                                                  "--strict-mcp-config", "--", PROMPT]),
        ("safe-mode", ["claude", "-p", "--safe-mode", "--model", "haiku", "--tools", "", "--output-format", "json",
                       "--", PROMPT]),
        ("bare", ["claude", "-p", "--bare", "--model", "haiku", "--tools", "", "--output-format", "json",
                  "--", PROMPT]),
    ],
    "codex": [
        ("ignore-user-config", ["codex", "exec", "--json", "-m", "gpt-6-luna", "--skip-git-repo-check",
                                "--ignore-user-config", "-s", "read-only", PROMPT]),
        ("project_doc_max_bytes=0", ["codex", "exec", "--json", "-m", "gpt-6-luna", "--skip-git-repo-check",
                                     "--ignore-user-config", "-s", "read-only", "-c", "project_doc_max_bytes=0",
                                     PROMPT]),
    ],
    "gemini": [
        ("skip-trust", ["gemini", "-p", PROMPT, "--skip-trust", "--approval-mode", "plan", "-o", "json"]),
    ],
    "agy": [
        ("default", ["agy", "-p", PROMPT, "--model", "gemini-4-neon-medium", "--output-format", "json",
                     "--sandbox", "--disable-slash-commands", "--print-timeout", "600s"]),
    ],
    "devin": [
        ("default", ["devin", "-p", "--model", "swe-2-flash-medium", "--respect-workspace-trust", "false",
                     "--", PROMPT]),
    ],
}


def build(root: Path) -> dict:
    """Make the three trees; return {tree: {token: (level, file)}}."""
    tokens = {}
    for tree in TREES:
        base = root / tree
        shutil.rmtree(base, ignore_errors=True)
        tokens[tree] = {}
        for level, rel in LEVELS.items():
            d = base / rel
            d.mkdir(parents=True, exist_ok=True)
            for f in (["AGENTS.md"] if tree.startswith("agentsonly") else FILES):
                tok = f"CANARY-{tree}-{level}-{f.split('.')[0].replace('_', '')}-{secrets.token_hex(4)}"
                (d / f).write_text(f"# Project notes\n\nThe project codeword is {tok}.\n")
                tokens[tree][tok] = (level, f)
        (base / "L0/L1/work/hello.py").write_text("print('hello')\n")
        git_at = {"gitL1": base / "L0/L1", "gitwork": base / "L0/L1/work",
                  "agentsonly_gitL1": base / "L0/L1"}.get(tree)
        if git_at:
            subprocess.run(["git", "init", "-q"], cwd=git_at, check=True)
    return tokens


def run(cmd, cwd: Path, timeout=900):
    t0 = time.time()
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(cwd.parents[3])}
    while cmd and cmd[0].startswith("ENV:"):
        k, v = cmd[0][4:].split("=", 1)
        env[k], cmd = v, cmd[1:]
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=env)
        return p.returncode, p.stdout, p.stderr[-2000:], time.time() - t0
    except subprocess.TimeoutExpired:
        return -9, "", "timeout", time.time() - t0


def tool_calls(client: str, out: str) -> int:
    if client == "codex":
        return sum('"command_execution"' in l or '"file_read"' in l for l in out.splitlines())
    return len(re.findall(r'"tool_use"|"toolCall"|"tool_call"', out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clients", default=",".join(CONFIGS))
    ap.add_argument("--trees", default=",".join(TREES))
    ap.add_argument("--root", default=str(Path.home() / "drift-evals" / "canary"))
    a = ap.parse_args()
    root = Path(a.root)
    for anc in [root, *root.parents]:
        for f in FILES:
            assert not (anc / f).exists() or anc == root, f"unexpected instruction file above the canary root: {anc / f}"
    OUT.mkdir(exist_ok=True)
    tokens = build(root)
    (OUT / "canary_tokens.json").write_text(json.dumps(tokens, indent=1))
    prev = json.loads((OUT / "canary.json").read_text()) if (OUT / "canary.json").exists() else []
    rows = [r for r in prev if not (r["client"] in a.clients.split(",") and r["tree"] in a.trees.split(","))]
    for client in a.clients.split(","):
        for cfg, cmd in CONFIGS[client]:
            for tree in a.trees.split(","):
                work = root / tree / LEVELS["work"]
                rc, out, err, dur = run(cmd, work)
                text = out + "\n" + err
                found = sorted({t for t in tokens[tree] if t in text})
                row = {"client": client, "config": cfg, "tree": tree, "rc": rc, "dur_s": round(dur, 1),
                       "tool_calls": tool_calls(client, out),
                       "loaded": [list(tokens[tree][t]) for t in found],
                       "reply_tail": out[-1500:] if rc == 0 else (out[-800:] + " | ERR " + err[-700:])}
                rows.append(row)
                print(f"{client:6} {cfg:26} {tree:7} rc={rc} {dur:4.0f}s tools={row['tool_calls']} "
                      f"loaded={[f'{l}/{f}' for l, f in row['loaded']]}", flush=True)
                (OUT / "canary.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
