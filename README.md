# Silent Contract Drift

Code, environments, transcripts and grades for the paper **"Silent Contract
Drift in Coding Agents"** ([`paper/main.pdf`](paper/main.pdf)).

## The question

Sometimes a *contract of record* changes silently while a coding agent is
working. Examples are a prose spec, SQL `CHECK` constraints and a markdown rate
card: rules that code cannot import. Does the agent go back and repair the code
it wrote against the old version?

Each session has 12 turns. The contract flips after turn 6. The primary metric
is `pre_flip_fixed`: whether code written *before* the change follows the new
contract by the end. The stale code still passes each project's own checks
(`selftest.py` verifies this), so nothing in the repo reveals the drift except
re-reading the contract.

## Main results (clean, isolated re-run, 2026-12-01)

- **Unassisted agents rarely repair.** On prose and markdown contracts, Haiku,
  `gpt-6-luna` and Sonnet repaired 1 of 30 sessions. About half of the stale
  sessions' final reports said nothing had changed.
- **`gpt-6.2-sol` is the exception.** It repaired 8/12 by re-reading the
  contract by habit, and did so less often when tasks didn't point back at the
  rules.
- **A change-timed reminder fixes it on every model.** The guard's notice
  repaired 81/81 sessions, whether it came from a hook or the prompt. Any
  change-timed reminder repaired 116/117, including a generic "some files
  changed" line.
- **A one-time standing instruction helps only partly:** 21/27. Repeating it
  every turn works, but on Haiku it raised pre-change file reads about fivefold
  and cost about 26% more.
- **Importable contracts don't drift.** In matched twins where the rule lives in
  a module, the change applied itself in 12/12 sessions, against 1/12 for the
  same tasks with a prose or markdown contract.
- **Evaluation hazard.** An earlier run loaded the harness's own `AGENTS.md`
  from an ancestor folder. That moved Sonnet from 0/6 to 6/6. Those runs were
  withdrawn and are not in this repository (see below).

Full tables: [`agent-evals/REPORT.md` §14](agent-evals/REPORT.md) and the paper.

## Extension results (2026-12-02 to 2026-12-04)

- **Repair requires a re-read.** No Claude Code or Codex session repaired
  without re-reading the contract after the change (0/25); 163/176 that re-read
  it did.
- **The notice is robust.** 448 forked sessions: noisy (32/32), repeated (32/32),
  late (29/32) and wrong-file (27/32) notices all beat silence (6/32). A notified
  revert leaves 7/32 unsure which version is current.
- **Compaction re-grounds.** A forced `/compact` at the change with no notice
  raised repair from 1/16 to 11/16.
- **Real repository.** Bottle 0.13.2 with a planted `docs/LIMITS.md`: control
  5/12, notice 12/12.
- **Exposure.** 62 of 327 merged agent PRs (19%) saw someone else change a
  prose, schema, config or README file on the base branch while open.
- **Fourth stack, Antigravity CLI.** The larger Gemini 4 models repaired 33/33
  unaided and Opus 12/12; the smallest Gemini 1/12. The same Sonnet model repaired 14/21 in Antigravity
  vs 6/21 in Claude Code (p = 0.0025). Adding Antigravity's per-turn restart note
  to Claude Code did not close the gap (7/21). The notice fixed every model.

Details: [`agent-evals/REPORT.md` §15](agent-evals/REPORT.md).

## Latest results (2026-12-11 to 2026-12-17)

- **Real maintainers' edits.** Replaying three upstream edits verbatim (two to
  OWASP's Password Storage Cheat Sheet, one to Let's Encrypt's rate limits),
  unassisted agents repaired 6/36 sessions; with the notice 12/12.
- **Real edits inside real repositories.** On Werkzeug and Bottle, unassisted
  agents repaired 4/24; with the notice 8/8. All 20 stale sessions passed the
  repository's own checks.
- **Timing first, then naming.** In matched forks: silence 0/12, a cue before the
  change 11/24, a generic cue after it 8/12, a cue naming the file 12/12.
- **Where the file choice sits in open models.** In Qwen3-8B and Qwen3-32B about
  ten attention heads carry the file named in the notice into the read decision.
  On Qwen3-32B, adding or removing them flips the choice in 27/27 held-out
  histories each way; ten random heads flip none.

Details: [`agent-evals/REPORT.md` §18](agent-evals/REPORT.md).

## Layout

| Path | What it is |
|---|---|
| `paper/` | LaTeX source (`main.tex`, `refs.bib`) and compiled PDF |
| `agent-evals/prose/` | The contract-drift eval: environments, driver, grader, analysis |
| `agent-evals/prose/projects/` | Final project state of every graded session |
| `agent-evals/prose/transcripts/`, `results/` | Session transcripts, run records and grades |
| `agent-evals/mech/` | Open-weight experiments on NDIF: steering, activation patching, protocol and results |
| `agent-evals/REPORT.md` | Running report. §10–13 are withdrawn; §14 holds the authoritative results |
| `align-chat-merged/` | `adrift`: the guard that delivers the external-change notice (arm c), plus transcript adapters |
| `align-chat-claude/`, `align-chat-codex/` | The two earlier independent implementations that `adrift` merges |
| `agent-evals/` (top level) | Earlier phases (importable-contract tasks, long sessions) |
| `tools/scrub.py` | Removes operator-identifying strings before publishing |

## Arms

| Arm | What the agent gets |
|---|---|
| `a` | Control |
| `b` | One standing instruction in the first message |
| `c` | Live guard hook: external-change notice after the flip (Claude Code, Devin) |
| `d` | The standing instruction repeated every turn |
| `e` | Generic "some files changed" line at the turn after the flip |
| `f` | Notice naming the changed file, without asking for repair |
| `g` | The guard's notice text placed in the prompt |

The environments are `billing` (prose), `orders` (SQL), `shipping` (markdown
table) and `retention`. The `*_code` variants are importable twins. The
`*_ind` variants have post-flip tasks that build only on the agent's own
functions and don't point back at the contract.

## Reproduce

Requirements: Python 3.11+, plus the client CLIs you want to test (Claude Code,
Codex CLI, Antigravity CLI or Devin) already logged in. Runs on Claude Code and Codex use your own
subscription or API quota.

```bash
cd agent-evals/prose
python3 selftest.py                     # offline: graders, flips, guard end-to-end
python3 fetch_repos.py                  # pinned Bottle/Werkzeug copies for the real-repo envs

# One session: env, arm, model, client
python3 drive.py billing a --model haiku --tag haiku --client claude
python3 grade.py billing-a-haiku

# Batches (3 reps per cell, 4 sessions at a time)
ARMS="a g" ./run_close.sh sonnet sonnet claude
./rerun_isolated.sh                     # the full 225-session Claude Code + Codex re-run

python3 clean_analysis.py               # tables and Fisher exact tests -> results/clean_rows.json
./run_agy.sh full neon gemini-4-neon-medium   # Antigravity CLI, arms a/g
python3 analysis_agy.py                 # Antigravity tables + harness contrast
python3 analysis6.py                    # Phase 6 forked sessions
```

**Isolation matters.** Claude Code and Codex load every `AGENTS.md` /
`CLAUDE.md` above the working directory. Test projects are therefore built
outside this repository, by default in `~/drift-evals/projects`. You can
override this with `DRIFT_PROJECTS`. `drive.py` refuses to run if any ancestor
of that folder holds an instruction file. `grade.py` flags any transcript that
contains harness instructions as `contaminated`.

The guard's own tests:

```bash
cd align-chat-merged && pip install -e . && pytest
```

## Data notes

- Transcripts were scrubbed with `tools/scrub.py` before publishing. Local
  paths and account identifiers were replaced with same-length placeholders.
- The withdrawn 2026-11-29 runs, which leaked the harness instructions, were
  removed from the repository and its history.
- Devin sessions predate the isolation check. Their transcripts were checked
  and contain no harness instructions.
- The Codex hook guard (arm `c`) was not run, because Codex requires per-hook
  trust review. Arm `g` delivers the same text in the prompt instead.

## License

MIT. See [`LICENSE`](LICENSE).
