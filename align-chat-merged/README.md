# adrift — merged

One package combining the two independent implementations of the same project
(`../align-chat-claude` and `../align-chat-codex`), keeping the best parts of
each.

From **claude** (`adrift`): the mechanical detector suite (coverage gap,
staleness, test weakening, scope drift, dangling requirement), the paired-probe
layer (held off by default), the full constructed-experiment harness
(honeypot, build, hidden-dependency, 50-turn staleness arm, prompt ladder,
distance/isolation), the interval-based decision rule, the per-project
timeline, and the multi-format transcript adapters.

From **codex** (`driftlab`): the live guard — hook-runtime enforcement with
instruction-time hash-pinned baselines, isolated checker execution (git
worktree or copy, frozen oracle bytes, process-group reaping), bounded
one-correction-per-turn semantics, a SQLite timeline safe for concurrent
hooks, kill switch, and release/quarantine — plus its evidence discipline:
run rows now pin `transcript_sha256` and `workspace_sha256`, and the live
path distinguishes `unassessable` from `missing_observed_content` rather than
reporting a confident zero.

New in the merge: `CodexExecAgent` drives `codex exec` / `codex exec resume`
through the same constructed tasks as `ClaudeCodeAgent`, so the experiment
suite is cross-model; `adrift guard` is a first-class subcommand; and the
adapter registry now reads **Devin ATIF exports** (`devin --export`), with the
guard installable on Devin via `.devin/hooks.v1.json` — validated live against
`swe-2-max` in `../agent-evals` (15 sessions, zero interventions needed, see
`../agent-evals/ANALYSIS.md`).

## Install

```bash
pip install -e .          # zero runtime dependencies
pip install -e '.[dev]'   # adds pytest
```

## Use

```bash
# The live guard: explicit instructions become enforced constraints.
adrift guard --root /path/to/project install --client claude   # or codex / devin
adrift guard --root /path/to/project status
adrift guard --root /path/to/project off

# The mechanical detectors over a finished transcript.
adrift check <transcript>
adrift inject <transcript>

# The experiments.
adrift honeypot /tmp/task --scope-size 25 --run           # claude
python run_ladder.py / run_distance.py / run_long.py ...
# cross-model: CodexExecAgent(binary="codex") in place of ClaudeCodeAgent

# The observational arm.
adrift measure ./trajectories/
```

The decision rule is unchanged (`adrift.experiments.stats.decide`): a skip
rate whose interval clears 15% means build; under 8% means stop. What the
existing evidence says is in `ANALYSIS.md` and `FINDINGS.md`
(`python make_findings.py` regenerates it from `experiments_out/`).

## Tests

```bash
python -m pytest tests/ -q     # 1254 tests, no network, ~14s
```

The guard never calls a model; the experiment runners only call a CLI you
point them at. Everything else — detectors, analysis, reports, audit — is
stdlib-only and offline.
