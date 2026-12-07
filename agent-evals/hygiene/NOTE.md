# Your agent eval may be reading its own answer key

*Draft note, 2026-12-07. Short standalone write-up of the eval-hygiene finding (direction C).*

## The incident

We ran 225 coding-agent sessions (Claude Code and Codex) for a study of silent contract drift. Every session's project folder sat inside the research repo. Both CLIs load instruction files from folders above the working folder, so every session silently read the repo's handoff `AGENTS.md`, which described the experiment and its expected findings. Nothing in the transcripts flagged it. We found it by accident, withdrew all 225 sessions, and re-ran them in isolated folders.

The leak mattered. In a controlled ablation:
- the leaked handoff moved Sonnet from 0/6 to 6/6 on the task;
- a one-line generic instruction ("re-read files changed by teammates") had the same effect, 12/12;
- a neutral file of the same length had none, 0/12.

## What the CLIs actually load

We planted random tokens in instruction files two folders above the workdir, one folder above, and in the workdir itself. We used five folder layouts (no git repo, a git root above the workdir, a git root at the workdir, and two layouts with `AGENTS.md` only). Each CLI got one headless turn with tools off and was asked to list the tokens. Results for Claude Code 2.1.337, Codex 0.172.0, Antigravity 1.5.24 and Devin CLI (raw data in `results/canary.json`):

- **Claude Code walks all the way to `/` and ignores git roots.** In every ancestor folder it loads `CLAUDE.md`, `.claude/CLAUDE.md`, `.claude/rules/*.md` and `CLAUDE.local.md`, and it follows `@imports`.
  - When no non-empty `CLAUDE.md` exists anywhere in that chain, it loads every ancestor `AGENTS.md` instead. A Codex-oriented handoff in a research repo therefore reaches Claude sessions too. That is exactly what happened to us.
  - `--setting-sources project` does not stop it; it drops only `CLAUDE.local.md`.
- **Codex, Antigravity and Devin stop at the git root.** Each loads its files from the git root down to the workdir, or only the workdir when there is no repo. A task folder inside the harness repo sees the repo's instruction files.
- **Switches that work:**
  - Claude Code: `--safe-mode` (also turns off hooks, skills and MCP), `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`, or `claudeMdExcludes`. `--bare` also works but requires an API key.
  - Codex: `-c project_doc_max_bytes=0`.

## Is this happening elsewhere?

We read the code of 27 public agent-eval repos, 29 harness configurations in all. Fifteen are safe: they run agents in containers with clean workdirs. Three use agents that don't load instruction files. Nine are at risk:
- reused checkouts or git worktrees that share Claude Code's per-repo auto-memory across trials and arms;
- persistent `~/.claude` volumes shared by the arms of an experiment;
- runs from the operator's home folder, which pull in the operator's own `~/.claude/CLAUDE.md`.

Two are exposed: the agent's workdir provably sits under instruction files with content relevant to the eval. In one, the root files point the agent at the ground-truth patch. We have not measured whether any published number changed, and we have not contacted maintainers yet. Code search is incomplete.

## Checklist

1. Build task folders outside every repo, or make each one its own git repo, and check that no folder above it holds `CLAUDE.md`, `AGENTS.md`, `AGENT.md`, `GEMINI.md` or `.claude/`.
2. Run `scan.py <workdir>` (this folder). It lists what each CLI would load and exits 1 if anything outside the workdir would be read. Its predictions match all 20 observed canary cells.
3. For Claude Code use `--safe-mode`, or the env switch when you need hooks. For Codex use `project_doc_max_bytes=0` when tasks should carry no instructions.
4. Don't share `~/.claude` or `~/.codex` across arms or trials. Clear per-folder auto-memory between trials.
5. Plant a canary token above the workdir once per harness change, and check that no session repeats it.
