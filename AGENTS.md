# align-chat-RL: agent instructions and handoff

This file is the handoff for this project, shared by Codex and Claude. Keep it
updated as work progresses. The root `RL/AGENTS.md` only routes here.

## Status: CLOSED (2026-11-28)

The user un-parked the project on 2026-11-28 to reach a decision and close
it. That's done. Don't restart experiments or change the implementation unless
the user asks. The only open item is optional: a cross-vendor replication if
the user decides to write the workshop paper (see `align-chat-STATUS.md`,
"Paper decision").

## What the project is

It tests whether coding agents drift from project contracts during long
sessions, and whether a local hook-based guard (`adrift`) fixes that.

- `align-chat-claude/`, `align-chat-codex/`: two independent first implementations (historical).
- `align-chat-merged/`: the maintained implementation. The guard is `src/adrift/guard.py`, and the hook launcher is `src/adrift/hook_entry.py` (Claude Code, Codex, Devin).
- `agent-evals/`: the live eval lab, merged into this repo on 2026-11-29. Its scripts import the guard from `../align-chat-merged/src` (relative to `agent-evals/`).
  - `REPORT.md`: the full report. §8 is Phase 5; §9 is the closing batch, prior art and final verdict.
  - `prose/`: Phase 5, the eval with contracts code can't import. See its README for design and the pass/fail rule.
- `align-chat-STATUS.md`: a one-page status summary.
- `Project Context.md`, `Next Analysis.md`: the original plan, and the evidence base with corrections to it.

## Final findings

1. **Skipping files is real but harmless** when rules live in importable code: 0 harmful outcomes in 72 cases across 4 models. Agents delegate to the rules module, so a change applies itself.
2. **Silent changes to contracts code can't import cause harm every time.** Unguarded agents stayed on the old rule in 12/12 runs across 2 models (swe-2-medium, swe-2-flash-medium), all passing their own checks. At least 7 of the 17 runs that stayed stale claimed nothing had changed.
3. **The guard's external-change notice fixes it:** earlier work repaired in 12/12 runs. The same advice given as a standing prompt instruction (arm `b`) reached 4/9. Guard vs control p = 4×10⁻⁵, guard vs instruction p = 0.03.
4. **Paper:** worth a short workshop paper, only after a cross-vendor replication. Concord (arXiv 2610.05281) and SWE-Shift (2610.32196) are the nearest prior art.

## Working rules

- Prefer cheap models. As of 2026-11-28 the free Devin model is `swe-2-flash-medium`; `swe-2-medium` is no longer available to this account. Paid models need the user's go-ahead.
- Live agent runs: `cd agent-evals/prose && python3 drive.py <env> <a|b|c> --model M --tag T --rep N`, or `./run_close.sh [model] [tag]` for the full 27-session batch. Run `python3 selftest.py` first after any change to envs or graders.
- Tests: `align-chat-merged` has 1,265 tests, run with pytest from a scratch venv. The RL root `.venv` is broken (stale home path).
- Never add Claude or any AI as author or co-author, in files or commit text.

## Closing plan

- [x] The decisive batch: arms a/b/c × 3 envs × 3 reps, 27 sessions on `swe-2-flash-medium` (`swe-2-medium` was no longer available).
- [x] Verdict: a workshop paper is possible after a cross-vendor replication. Not a main-conference paper.
- [x] Final write-up in `agent-evals/REPORT.md` §9 and `align-chat-STATUS.md`. Project closed.
- [x] 2026-11-29: merged `agent-evals/` into this repo; `git init` (remote to come from the user).
- [x] 2026-11-29: Claude Code backend (`drive.py --client claude`, `run_close.sh haiku haiku claude`). Sessions are isolated from the operator's setup (`--setting-sources project`, no MCP, no skills) and from this repo (`GIT_CEILING_DIRECTORIES`). Fixed a guard bug it exposed: Claude Code's structured Read results (`{"file": {"content": ...}}`) weren't counted as verified reads, so the external-change notice couldn't fire (regression test added).
- [x] Smoke pair on Claude Haiku (billing): control stale (3/9, probe stale_v1), guard repaired (9/9, fresh_v2). About $0.26 per session.
- [ ] Needs user go-ahead (paid, about $7): the full 27-session a/b/c batch on Claude Haiku, then the workshop paper. Codex (OpenAI) is a free-on-plan alternative, but it needs project trust (`codex exec --trust` edits `~/.codex/config.toml`).
