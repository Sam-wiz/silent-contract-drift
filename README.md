# Silent Contract Drift

Code, environments, transcripts and grades for the paper **"Silent Contract
Drift: Coding Agents Rarely Revisit Their Own Work When a Non-Code Contract
Changes Mid-Session"** ([`paper/main.pdf`](paper/main.pdf)).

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

## Layout

| Path | What it is |
|---|---|
| `paper/` | LaTeX source (`main.tex`, `refs.bib`) and compiled PDF |
| `agent-evals/prose/` | The contract-drift eval: environments, driver, grader, analysis |
| `agent-evals/prose/projects/` | Final project state of every graded session |
| `agent-evals/prose/transcripts/`, `results/` | Session transcripts, run records and grades |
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
Codex CLI or Devin) already logged in. Runs on Claude Code and Codex use your own
subscription or API quota.

```bash
cd agent-evals/prose
python3 selftest.py                     # offline: graders, flips, guard end-to-end

# One session: env, arm, model, client
python3 drive.py billing a --model haiku --tag haiku --client claude
python3 grade.py billing-a-haiku

# Batches (3 reps per cell, 4 sessions at a time)
ARMS="a g" ./run_close.sh sonnet sonnet claude
./rerun_isolated.sh                     # the full 225-session Claude Code + Codex re-run

python3 clean_analysis.py               # tables and Fisher exact tests -> results/clean_rows.json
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
