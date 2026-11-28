# adrift

Agent session drift detection. A local-first tool that watches a coding-agent
session against its own tool log and the filesystem, and **intervenes rather
than reports**.

It exists because of one incident: a developer told a coding agent five or six
times to "look at everything in the SDK". The agent never opened `scoring.py` —
the single most important file — and built confidently against a wrong model of
the scoring logic for a long stretch of the session. The instruction was given.
The file was in scope. The read never happened. Nothing in the tooling caught
it.

**Local-only, permanently.** No telemetry, no account, no network. There is no
HTTP client anywhere in this package and a test asserts it
(`tests/test_anti_goals.py`).

---

## Install

```bash
pip install -e .          # zero runtime dependencies
pip install -e '.[dev]'   # adds pytest
```

## Use

```bash
# What did each instruction actually put in scope, and what was opened?
adrift scope ~/.claude/projects/<slug>/<session-id>.jsonl

# Run the mechanical detectors. Exit code 1 if anything failed.
adrift check <transcript>
adrift check <transcript> --format markdown

# The correction that would be injected back into the session.
adrift inject <transcript>

# Per-project history — the compounding asset.
adrift check <transcript> --record
adrift timeline --repeat-offenders

# The measurement (see "The experiment" below).
adrift honeypot /tmp/task --scope-size 25 --position last --run
adrift measure ./trajectories/
```

## The two layers

**Layer 1 — mechanical.** Deterministic, no model in the loop, cheap. Ships
first and is on by default.

| Detector | Ground truth | Injectable |
|---|---|---|
| `coverage_gap` | declared scope minus actual reads | yes |
| `staleness` | file changed since the agent last read it | yes |
| `test_weakening` | a test file edited in the turn a test failed, and the edit asserts less | yes |
| `scope_drift` | files modified that no instruction mentions | no — report only |
| `dangling_requirement` | a stated requirement with no corresponding code or test | no — report only |

The injectable/report-only split is the product. Anything settled by a file
read or an execution result gets injected as a correction; everything softer
goes to a report you read on your own time.

**Layer 2 — paired probes.** Off by default (`Config.probes_enabled` is
`False`). At a compaction boundary or before a completion claim, a fork is
asked to do two things with one file:

1. **Describe** it — multiple choice against *mutants of that file*, generated
   a second ago, so the transcript cannot help.
2. **Execute** against it — state what a real call returns, where "real" means
   we obtained the answer by running the code.

Described correctly, executed wrongly, is the target signal: fluent,
plausible, non-functional knowledge. A `cat scoring.py` satisfies a coverage
check for free; it cannot satisfy an execution.

## The experiment

The whole thing rests on one unverified claim — that agents skip files they
were told to read, often enough to matter — and the tool exists to test it
before believing it.

```bash
# Does the agent read what it was told to read?
python run_experiment.py      # scope size x position x distance
python run_ladder.py          # the prompt-strength ladder
python run_isolation.py       # instruction alone vs. bundled with a question

# Does it matter? The agent writes code; a hidden test suite it never sees
# grades it, and each failing test attributes to one SDK module.
python run_build.py           # every rule reachable by following imports
python run_build_hidden.py    # one rule outside the import graph

# The in-the-wild rate over a corpus of public trajectories.
adrift measure ./trajectories/

python make_findings.py       # regenerates FINDINGS.md from the raw rows
```

The decision rule was committed to in advance and is in the code
(`adrift.experiments.stats.decide`): a skip rate whose interval clears 15%
means build Layer 1; an interval under 8% means stop. Anything else means run
more tasks. Findings are in [`FINDINGS.md`](FINDINGS.md); how the whole thing
was built is in [`IMPLEMENTATION.md`](IMPLEMENTATION.md).

## Kill switches

```bash
ADRIFT_PROBES=off   # Layer 2 never generates, runs, or injects anything
ADRIFT_INJECT=off   # nothing is injected; the report still renders
```

A bad probe is worse than no probe, and both switches work mid-session without
editing a file.

## Tests

```bash
python -m pytest tests/ -q     # 992 tests, no network, ~2s
```

The suite pins design commitments, not just code paths: `Verdict` has exactly
two members, `probes_enabled` defaults to `False`, the kill switch means the
probe client is never called rather than its answer discarded, and
`tests/test_anti_goals.py` walks every source file with `ast` to assert that
nothing imports a network library.

## If a usage window closes mid-run

```bash
nohup ./scripts/resume-on-limit.sh <resetsAt-epoch> > resume.log 2>&1 &
nohup ./scripts/watch-and-resume.sh > resume.log 2>&1 &   # if you don't know it
```

Both sleep, then `claude --continue` in this directory.
