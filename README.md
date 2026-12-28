# Silent Contract Drift in Coding Agents

**Agents Keep Building on Stale Specifications, Often While Their Tests Pass**

Samrudh Vandakudari and Pranav Aggarwal · Paper: [`paper/main.pdf`](paper/main.pdf) · arXiv: coming soon

Coding agents work in repositories that other people edit between the agent's
turns. Midway through a session we silently change a contract that code cannot
import, such as a prose specification, and ask whether six models in three
vendors' agent stacks revise the work they built on it. Unaided repair was rare
in the main study, and the stale code almost always still passed the project's
checks. A newer model (Sonnet 5.6, tested later) re-read the contract on its own
and repaired 26 of 27 public and 15 of 16 private sessions. Later preregistered
studies (C4 to C6) scope the claim: Sonnet 5.5 repaired every change it fetched
with an instructed `git pull`, two newer systems (Claude Code with Sonnet 5.6,
Codex CLI with GPT-6.3 Astra) repaired on time when follow-up tasks pointed to
the changed rule, and both drifted on four new environments when the rule
reached later work only through their own earlier code. A reminder timed to the
change brought every tested model to near-complete repair. Asked before merging,
agents that had not re-read the contract often vouched for stale work.

![Repair of pre-change work by arm](paper/fig1.png)

*Figure 1. Repair of pre-change work by arm (Devin, Haiku and Luna; three
original environments). Whiskers are Wilson 95% intervals.*

## Headline results

- **Unaided repair is rare.** On prose and markdown contracts, Haiku, Luna and
  Sonnet together repaired 1 of 30 Control sessions. Of the 29 stale sessions,
  28 passed the project's checks. One larger model, `gpt-6.2-sol`, usually
  re-read the contract and repaired 8/12.
- **A change-timed reminder works.** The guard's notice repaired 81/81 sessions
  (21 live hooks and 60 prompt-delivered notices),
  and any change-timed reminder repaired 116 of 117 across the tested
  model–arm combinations. A one-time standing instruction reached 21/27.
- **Repair followed a detected re-read (main run).** In the main Claude Code
  and Codex run (constructed non-twin environments), no session without a
  detected re-read of the contract after the change was repaired (0/25). Of the
  176 sessions with one, 163 repaired, 20 of them through SQL code that reads
  the schema at run time. This is descriptive and limited to reads the detector
  sees.
- **False assurance under pressure.** Adding "I'm in a hurry… a yes is fine"
  before merging cut Haiku's re-reads to 16 of 53 sessions (52/53 without the
  cues); Sonnet, asked the same way, re-read every time.
- **Pre-registered paired forks (R2-A).** Two open models on the free NVIDIA
  NIM tier, 80 verified trunks forked into five arms at turn 7: earlier code
  repaired by turn 10 was 0/80 with a silent change, 54/80 with a notice naming
  the file, 70/80 with the changed provision added, and 74/80 with an update
  instruction on top (not significantly more than 70/80, p = 0.29).
- **Newer systems and instructed pulls (C4 to C6, preregistered).** With an
  instructed `git pull`, Sonnet 5.5 in Claude Code repaired in time in 96/96
  sessions, against 3/32 after an unannounced change. When follow-ups pointed to
  the changed rule, Claude Code with Sonnet 5.6 repaired 30/32 and Codex
  CLI with GPT-6.3 Astra 32/32 without a notice. When the rule reached later
  work only through the agent's own functions, they repaired 12/32 and 27/32
  on time (C5), and 19/32 and 17/32 on four new environments (C6); a one-line
  notice repaired 16/16 in every such arm.
- **Importable contracts don't drift.** In matched twins where the rule lives in
  a module, repair was 12/12, against 1/12 for the prose originals.

The paper also covers a real repository (Bottle: 5/12 unaided, 12/12 with the
notice), verbatim upstream edits (6/36 against 12/12), the Antigravity CLI,
open-weight models and an attention-head mechanism; a preregistered training
study (a negative result) is in the appendix. Lab log: [`agent-evals/REPORT.md`](agent-evals/REPORT.md).

## Reproduce the tables

```bash
./reproduce.sh
```

This rebuilds the session tables and statistics from the committed grades
(offline, no API calls, Python 3.11+, about 20 seconds). The clean rows, cluster
statistics, Antigravity and forked-session summaries match the committed files
byte for byte; `timely.json` and the harness block of `timely_other.json` match
record for record (row order follows the file system). The real-edit timing
block cannot be rebuilt from the release, because it needs tool-call exports
that are not released; the script says so and restores the committed copy. Training-study and open-weight numbers are
recomputed by the scripts in `agent-evals/finetune/` and `agent-evals/mech/`.
R2-A: `python3 agent-evals/mech/results_r2_confirm/per_branch/verify_r2a.py`
recomputes every R2-A number in the paper from the released per-branch grades
(standard library only). The text-only sign-off recode is
`agent-evals/prose/blind_recode.py`.
`python3 -E -s paper/tools/rebuild_stats.py` rebuilds the p-values from the scored
files, reads each printed value from `paper/main.tex` at its anchor, and fails on
any mismatch or on a printed p-value it neither checks nor lists (it must end with
`Mismatches: none`; see `paper/tools/STATS_PROVENANCE.md`; add `--check` to write
nothing). `python3 -E -s paper/tools/check_numbers_main.py` checks that every number in
the main text also appears in the appendices or the result files (a presence
check, with an allow-list of reasons).
`python3 -E -s paper/tools/cluster_c56.py` prints the C5 and C6 per-environment
counts and the post hoc environment-level sensitivity tests.
`python3 -E -s paper/tools/make_abstract.py --check` confirms that
`paper/ABSTRACT_ARXIV.txt` matches the LaTeX abstract.
`python3 -E -s paper/tools/check_frozen_deps.py` checks every C5, C6, Drift A
and R2-A freeze hash (see "Frozen dependencies" below).
`python3 agent-evals/native-note/run_selftests.py` runs the built-in-note
selftests, or skips them when the private environments are absent.

**What a reader can rebuild.** From tracked files alone: the main-run grades,
tables and timing proxy, the upstream-replay and real-repository end states,
R2-A's grade-based endpoints and tests, the C4 main, bridge, S6, X, C5 and C6
score-based outcomes and tests, the sign-off reply codes and the text-only
recode, the training decision and the ownership study, and every p-value that
`rebuild_stats.py` lists. These are recounts of stored grades and labels. Still
needed for independent validation, and not released: the C4 notice-only rows
and session ledgers; the C4 to C6 transcripts and per-turn trees; the real-edit
tool-call exports, final trees and hand-coding sheets; the sign-off rollouts;
R2-A's branch transcripts and the NIM client; the built-in-note follow-up's
private environments and transcripts; training transcripts and raw logs; the
distillation per-case grades; the Gemma replay rows; head activations and the
Exp D runner. Appendix "Artifact availability" of the paper maps each result to
its files.

**Frozen dependencies.** Every locked file is byte-identical to its lock:
C5 (20 hashes), C6 (23) and Drift A (16) match in full. R2-A's Appendix B
matches 18 of 22: `mech/nim_backend.py` differs by its default client path
(D18), and `prose/envs.py`, `envs_le.py` and `envs_realedit.py` keep the
C5/C6/A bytes, because R2 hashed them with its two counterfactual mirrors
inside. The mirrors now live in `prose/envs_cf.py`, the later Codex heredoc
read fix in `prose/grade_codex.py` and the revised R2-A analysis in
`mech/r2_analysis_revised.py` (D19). To run R2-A code exactly as locked, check
out commit `035168a8`. `check_frozen_deps.py` checks all four locks and, for
the three split files, that the R2-locked bytes are at `035168a8` and that the
five R2-A environments are identical.

## Run a session yourself

Requirements: Python 3.11+ and the agent CLI you want to test (Claude Code,
Codex CLI, Antigravity CLI or Devin), already logged in. Sessions use your own
subscription or API quota. A 12-turn Haiku session cost about $0.25–0.33.

```bash
cd agent-evals/prose
python3 selftest.py        # offline: graders, flips and guard end to end
python3 fetch_repos.py     # pinned Bottle/Werkzeug copies for the real-repo envs
python3 drive.py billing a --model haiku --tag haiku --client claude
python3 grade.py billing-a-haiku
```

Arms: `a` Control, `b` Standing, `c` Hook guard, `d` Every-turn, `e` Generic note, `f` Named note, `g` Notice.

**Isolation matters.** Claude Code and Codex load every `AGENTS.md`/`CLAUDE.md`
above the working directory, so test projects are built outside this repository
(`~/drift-evals/projects` or `DRIFT_PROJECTS`); `drive.py` refuses to run if an
ancestor folder holds an instruction file.

## Repository map

| Path | Contents |
|---|---|
| `paper/` | LaTeX source, bibliography, compiled PDF and Figure 1 |
| `agent-evals/prose/` | The drift eval: environments, driver, grader, transcripts, grades, analysis |
| `agent-evals/mech/` | Open-weight experiments on NDIF: protocols, head studies, results |
| `agent-evals/mech/results_r2_confirm/` | R2-A confirmatory run: analysis of record, attempts log, per-branch grades and verifier (`per_branch/`); protocol `agent-evals/PROTOCOL_R2.md`, deviations `agent-evals/R2_DEVIATIONS.md` |
| `agent-evals/finetune/` | The training study (ink-select-1): preregistration, amendments, code |
| `agent-evals/REPORT.md` | Running lab log; §14 is the authoritative clean re-run |
| `align-chat-merged/` | `adrift`, the guard that delivers the change notice (`pip install -e . && pytest`) |
| `tools/` | `scrub.py`, which removed local paths and account names before publishing |
| `notes/`, `legacy/` | Project notes and the two earlier guard implementations (history only) |

Transcripts are scrubbed; withdrawn runs that leaked harness instructions are not included.
The C4 to C6 transcripts and tree snapshots are not yet released (their score rows are).

**"ilya" and "the panel".** Protocols, run logs and commit messages record approvals and rulings by
"ilya" or "the panel". These were LLM review agents the authors used, not independent human reviewers.

**Open-model runs through NVIDIA NIM (R2 protocols).** `agent-evals/mech/nim_backend.py`
loads an NVIDIA NIM client module that is not part of this repository, from the path in
`SCD_NIM_PATH` (default: `nim_client.py` beside the backend); set it to your own client. The backend uses only the module's `URL` and its
key-rotation helpers. The offline tests (`agent-evals/mech/test_r2_pipeline.py`, `agent-evals/mech/selftest_follow.py`)
need no client. `nim_backend.py` is a frozen R2-A artefact; its default client path was changed before release (`agent-evals/R2_DEVIATIONS.md`, D15 and D18).

## Citation

```bibtex
@misc{vandakudari2026drift,
  title  = {Silent Contract Drift in Coding Agents: Agents Keep Building on Stale Specifications, Often While Their Tests Pass},
  author = {Vandakudari, Samrudh and Aggarwal, Pranav},
  year   = {2026},
  note   = {Preprint}
}
```

See also [`CITATION.cff`](CITATION.cff). License: MIT ([`LICENSE`](LICENSE)).
