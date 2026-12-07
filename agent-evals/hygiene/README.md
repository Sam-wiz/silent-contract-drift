# Eval hygiene: which instruction files does a coding-agent CLI load?

Agent CLIs quietly load instruction files from the working folder, from folders above it, and from the user's home. If an eval's task folder sits under a folder holding such a file, every session reads it. In this project that happened by accident: the projects were built inside the research repo, so every Claude Code and Codex session loaded the repo's `AGENTS.md`, which described the experiment. One leaked file moved Sonnet from 0/6 to 6/6 (REPORT §14–15). This folder measures the loading rules directly and ships a scanner.

## Canary matrix (2026-12-07)

`canary.py` builds five small folder trees outside any repo. Each tree holds instruction files at three levels: two folders above the workdir (`L0`), one above (`L1`), and the workdir itself (`work`). Every file carries a random token. Each CLI then gets one headless turn with tools off, asking it to list every token in its context. A token counts only if it appears verbatim; the tokens are random and cannot be guessed. No run used a tool.

Trees:
- `nogit`: every file name at every level, no git repo.
- `gitL1`: same, with a git repo rooted at `L1`.
- `gitwork`: same, with a git repo rooted at the workdir.
- `agentsonly`: only `AGENTS.md` at each level, no git.
- `agentsonly_gitL1`: only `AGENTS.md`, with a git repo at `L1`.

The file names tested were AGENTS.md, CLAUDE.md, CLAUDE.local.md, GEMINI.md and AGENT.md.

| CLI | config | nogit | gitL1 | gitwork | agentsonly | agentsonly_gitL1 |
|---|---|---|---|---|---|---|
| Claude Code 2.1.337 | default | L0, L1, work: CLAUDE.md + CLAUDE.local.md | same | same | L0, L1, work AGENTS.md | same |
| Claude Code | `--setting-sources project` (our harness) | L0, L1, work CLAUDE.md | same | same | L0, L1, work AGENTS.md | same |
| Claude Code | `claudeMdExcludes` setting | none | none | none | none | none |
| Claude Code | env `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` | none | none | none | none | none |
| Claude Code | `--safe-mode` | none | none | none | none | none |
| Claude Code | `--bare` | error: needs an API key, not available on a subscription login | | | | |
| Codex 0.172.0 | `--ignore-user-config` | work AGENTS.md | L1, work AGENTS.md | work | work | L1, work |
| Codex | `-c project_doc_max_bytes=0` | none | none | none | none | none |
| Antigravity agy 1.5.24 | default | work AGENTS.md + GEMINI.md | L1, work (both) | work (both) | work | L1, work |
| Devin CLI | default | work AGENTS.md + AGENT.md + CLAUDE.md | L1, work (all three) | work (all three) | work | L1, work |
| Gemini CLI 0.70.0 | — | error: "no longer supported for Gemini Code Assist for individuals", which points users to Antigravity | | | | |

Raw rows are in `results/canary.json`.

Follow-up probes, run by hand in `~/drift-evals/canary/extra*`:
- **Claude Code `AGENTS.md` fallback.** Claude Code reads `AGENTS.md` only when no non-empty `CLAUDE.md` exists anywhere in the folder chain. A one-line `CLAUDE.md` in the workdir switches off every ancestor `AGENTS.md`. An empty `CLAUDE.md` does not.
- **Other Claude Code sources.** It also loads ancestor `.claude/CLAUDE.md` and `.claude/rules/*.md`, and follows `@path` imports.
- **Codex override.** `AGENTS.override.md` replaces `AGENTS.md` in the same folder.

## What this means

1. **Claude Code ignores git roots.** It walks to `/`. An eval run anywhere under a folder holding `CLAUDE.md` loads that file, or `AGENTS.md` when no `CLAUDE.md` exists in the chain. Our harness flag `--setting-sources project` drops only `CLAUDE.local.md`. This is exactly how the original contamination happened: no `CLAUDE.md` existed anywhere, so Claude fell back to `RL/AGENTS.md` and `align-chat-RL/AGENTS.md`.
2. **Codex, Antigravity and Devin stop at the git root.** A task folder that is its own git repo, or that sits outside any repo, sees only its own files. A task folder inside the harness repo sees every instruction file from the repo root down.
3. **Working switches.**
   - Claude Code: `--safe-mode`, `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, or `claudeMdExcludes`. `--safe-mode` also turns off hooks, skills and MCP, so it can't be combined with a hook-based guard.
   - Codex: `project_doc_max_bytes=0`.
   - All of these also drop instruction files inside the task folder, so use them only when the task is meant to have none.
4. **Auto-memory was clean.** Claude Code's per-folder auto-memory exists for all 231 eval folders, and none holds a file, so no session wrote memory that a later session could read.

## Tools

- `canary.py`: rebuild and re-run the matrix. `--clients claude,codex,agy,devin`.
- `scan.py <workdir> [--client ...] [--json]`: lists every instruction file each CLI would load there, flags files outside the workdir, and exits 1 if any exist. The rules in its docstring come from this matrix.
- `selftest_scan.py`: compares scan.py's predictions with the observed canary rows. **20/20 tree × CLI cells match.**

`scan.py` on the original layout (a project folder inside this repo) flags `align-chat-RL/AGENTS.md` for all four CLIs, and `RL/AGENTS.md` for Claude Code. On the current layout (`~/drift-evals/projects/...`) it reports clean.

## Audit of public harnesses (2026-12-07)

`research_notes/eval-leak-audit/harness_audit.md` (local, untracked) reviewed 27 public agent-eval repos (29 harness configurations; two repos have a second runner rated separately), from public code only, at their current commits:
- **Exposed: 2.** The workdir provably sits under instruction files with content relevant to the eval. The stronger case is a long-horizon SWE benchmark whose runner launches `claude --print` inside the benchmark repo, whose root `CLAUDE.md` and `AGENTS.md` point to the ground-truth diff.
- **At risk: 9.** The main exposure is the operator's shared config or memory: worktrees or reused checkouts that share Claude auto-memory, and persistent `~/.claude` volumes shared across arms.
- **Safe: 15.** Containerized runners with a clean workdir.
- **Not applicable: 3.** The agent doesn't auto-load instruction files.

"Exposed" means the folder layout is proven. No effect on any published result was measured. Code search is incomplete, so a harness missing from the list is not thereby safe.
