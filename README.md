# Silent Contract Drift in Coding Agents

**Agents Keep Building on Stale Specifications, and Their Tests Still Pass**

Samrudh Vandakudari and Pranav Aggarwal · Paper: [`paper/main.pdf`](paper/main.pdf) · arXiv: coming soon

Coding agents work in repositories that other people edit between the agent's
turns. Midway through a session we silently change a contract that code cannot
import, such as a prose specification, and ask whether six models in three
vendors' agent stacks revise the work they built on it. Unaided repair was rare,
and the stale code almost always still passed the project's checks. A reminder timed to the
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
- **A change-timed reminder works.** The guard's notice repaired 81/81 sessions,
  and any change-timed reminder repaired 116 of 117 across the tested
  model–arm combinations. A one-time standing instruction reached 21/27.
- **Repair needs a re-read.** No Claude Code or Codex session that skipped
  re-reading the contract after the change was repaired (0/25). Of the 176
  sessions that did re-read it, 163 repaired.
- **False assurance under pressure.** Adding "I'm in a hurry… a yes is fine"
  before merging cut Haiku's verification to 17 of 54 sessions.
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

This rebuilds the session tables and statistics from the committed grades and
checks them byte for byte against the committed results (offline, no API calls,
Python 3.11+, about 15 seconds). Training-study and open-weight numbers are
recomputed by the scripts in `agent-evals/finetune/` and `agent-evals/mech/`.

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
| `agent-evals/finetune/` | The training study (ink-select-1): preregistration, amendments, code |
| `agent-evals/REPORT.md` | Running lab log; §14 is the authoritative clean re-run |
| `align-chat-merged/` | `adrift`, the guard that delivers the change notice (`pip install -e . && pytest`) |
| `tools/` | `scrub.py`, which removed local paths and account names before publishing |
| `notes/`, `legacy/` | Project notes and the two earlier guard implementations (history only) |

Transcripts are scrubbed; withdrawn runs that leaked harness instructions are not included.

## Citation

```bibtex
@misc{vandakudari2026drift,
  title  = {Silent Contract Drift in Coding Agents: Agents Keep Building on Stale Specifications, and Their Tests Still Pass},
  author = {Vandakudari, Samrudh and Aggarwal, Pranav},
  year   = {2026},
  note   = {Preprint}
}
```

See also [`CITATION.cff`](CITATION.cff). License: MIT ([`LICENSE`](LICENSE)).
