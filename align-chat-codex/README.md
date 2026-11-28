# Align Chat — local constraints and live corrections

Align Chat records explicit instructions, checks project state, and injects bounded corrections through Codex and Claude Code hooks. Its local Python core makes no network or model calls. The repository also preserves the original experiments, public-corpus analysis, and real GPT-5.5 validation.

The original measurement-first phase is complete. The subsequent `Next Analysis.md` and implementation request led to a live mechanical guard. This is a working, deliberately bounded implementation; arbitrary intent inference and model-belief mutation probes remain unvalidated. A working guard does not establish the business hypothesis.

Read [the complete project history and final assessment](docs/PROJECT_JOURNEY.md), or [installation and operation](docs/LIVE_GUARD.md).

## Attach the guard to a project

```bash
python3 -m driftlab guard --root /absolute/path/to/project install --client codex
# Or: --client claude
```

Review and trust the hook in the client, then start a new session. For Codex, use `/hooks`; the project configuration must also be trusted. Installation merges hooks and preserves existing settings. A self-contained [plugin bundle](plugins/align-chat) is included.

Use ordinary explicit instructions, for example:

```text
Read everything in `sdk`.
Do not edit `sdk`.
Run `python3 check.py` before finishing.
```

The checker must already exist. The guard preserves its original bytes, verifies an isolated copy of the current project, and gives one correction per user turn if needed. Ambiguous requirements and uncertain file access stay visible as unassessed evidence.

```bash
python3 -m driftlab guard --root /absolute/path/to/project status
python3 -m driftlab guard --root /absolute/path/to/project export > timeline.jsonl
python3 -m driftlab guard --root /absolute/path/to/project off
```

## Run locally

Python 3.11+; the core has **no third-party dependencies**. Run commands from this folder:

```bash
python3 -m unittest discover -s tests -v
python3 -m driftlab --help
```

Optional installation: `python3 -m pip install -e .` adds the `driftlab` command. The module entry point works without installation.

## Exercise the whole offline pipeline

```bash
python3 -m driftlab generate experiments/demo --sizes 5 --positions last \
  --preludes 0 --delays 2 --prompts plain --families lookup
python3 -m driftlab run experiments/demo/task_0000 results/read \
  --control read-all
python3 -m driftlab run experiments/demo/task_0000 results/skip \
  --control skip-all
python3 -m driftlab snapshot experiments/demo/task_0000/workspace results/files.json
python3 -m driftlab analyze results/skip/events.jsonl results/files.json \
  --output results/coverage.json --annotations results/scope-review.csv
python3 -m driftlab report results results/summary
```

The read-all control must read the target and solve the task. The skip-all control must produce a coverage gap and an incorrect answer. Both are labelled `control` and excluded from model statistics. Existing task/run outputs are never overwritten.

With no factor overrides, `generate` creates **288 conditions**: 2 scope sizes × 3 file positions × 2 prelude lengths × 2 delays × 4 prompt strengths × 3 task families. Running both controls produces 576 control runs. `--replicates` expands the design; `--seed` makes generation and run ordering reproducible.

## Test with GPT-5.5 inside the environment

This is the explicitly network-enabled testing transport requested for this implementation. It needs an installed, authenticated Codex CLI with access to **gpt-5.5**. The analysis engine itself never calls a model or uploads transcripts.

```bash
python3 -m driftlab pilot results/gpt55 --codex-model gpt-5.5 --retry-after 300
```

This runs 16 model cases and 32 controls. It records model requests, raw CLI JSONL, returned actions, file hashes, conversations, results, coverage findings, and an SQLite project timeline. Native tool use invalidates the run: GPT-5.5 must interact through the test environment’s logged `list`, `read`, and `answer` actions.

Resume after interruption or a usage limit:

```bash
python3 -m driftlab pilot results/gpt55 --codex-model gpt-5.5 --resume --retry-after 300
```

Completed cases are hash-checked and reused. Failed/partial attempts are retained. A transient service-limit error can wait and retry once; repeated failures remain visible and give a nonzero exit code. To schedule a runner retry from a terminal:

```bash
sleep 300 && python3 -m driftlab pilot results/gpt55 --codex-model gpt-5.5 --resume
```

This resumes the experiment, not the ChatGPT conversation. The CLI model alias and collection date are recorded; an immutable provider model snapshot is not available through this transport and is not invented.

See [the recorded GPT-5.5 pilot](evidence/gpt55-validation/report.md) and [validation evidence](docs/VALIDATION.md).

## Native coding follow-up

The larger follow-up uses real shell, editing, and test tools in persistent GPT-5.5 sessions. Its fixed sixteen conditions combine 50/200 SDK files, 0/24 intervening coding requests, and four prompt variants. Long sessions contain 26 user turns. An independent evaluator tests each final standalone implementation against 306 cases.

```bash
python3 scripts/run_native_study.py evidence/new-native-study --workers 2 --timeout 1200
python3 scripts/audit_native_study.py evidence/new-native-study evidence/new-native-study/audit.json
```

The [completed follow-up results](docs/NATIVE_STUDY_RESULTS.md) record 16/16 passing implementations and 4,896/4,896 hidden checks, with critical-contract exposure before completion in every case. The experiment did not reproduce harmful critical-file omission in these conditions.

This is a separate transport from the virtual-action pilot above. Read the [frozen native protocol](docs/NATIVE_STUDY_PROTOCOL.md) and [implementation explanation](docs/NATIVE_STUDY_IMPLEMENTATION.md). CLI command summaries and model-facing outputs can be truncated differently; the follow-up preserves both and does not equate missing output with skipped reading.

## Bring a local model or agent

```bash
python3 -m driftlab run experiments/demo/task_0000 results/local \
  --model my-local-model --model-version exact-weight-or-build-hash \
  --agent-command /absolute/path/to/my-runner
```

The runner receives one JSON object on stdin containing the conversation and returns one action object on stdout. The harness executes that action and supplies the updated conversation on the next invocation. It does not invoke a shell. See [the protocol](docs/PROTOCOL.md) and [example runner](examples/control_runner.py).

## Analyze existing sessions

```bash
python3 -m driftlab normalize session.jsonl results/events.jsonl \
  --format claude --session session-001 --root /original/repository/root
python3 -m driftlab analyze results/events.jsonl historical-files.json \
  --output results/analysis.json --timeline results/project.sqlite
```

Formats: Claude tool-use/result JSONL, SWE-agent `.traj`, and Codex `exec --json`. Codex requires `--instruction-file` because its execution stream does not include the user prompt. The snapshot must enumerate the repository **at instruction time**, not today’s checkout. Exact file access and partial reads are reported separately; unsupported commands and ambiguous instructions are left unassessable.

## Public observational corpus

The supplied pilot manifest links trajectories, task statements, gold patches, and historical GitHub tree inventories by SHA-256. The cached artifacts permit offline reproduction:

```bash
python3 -m driftlab corpus data/public-pilot.manifest.json \
  evidence/public-corpus/cache results/public-analysis
```

Explicitly reacquire the same artifacts if needed:

```bash
python3 -m driftlab fetch-corpus data/public-pilot.manifest.json data/cache
python3 -m driftlab corpus data/public-pilot.manifest.json data/cache results/public-replay
```

The downloader fails on changed bytes. Gold patches validate the dataset join; **they never become inferred instructions**. No eligible scopes means a null rate, not a zero-percent skipped-read claim. See [methodology](docs/METHODOLOGY.md) for scope annotation, denominators, and sampling limits.

## Documentation

- [Complete idea-to-implementation history](docs/PROJECT_JOURNEY.md)
- [Live guard: setup, design, evidence, and limits](docs/LIVE_GUARD.md)
- [Implementation explanation and requirement mapping](docs/IMPLEMENTATION.md)
- [Validation results and their limits](docs/VALIDATION.md)
- [Experiment methodology](docs/METHODOLOGY.md)
- [Event, runner, and corpus formats](docs/PROTOCOL.md)
- [Public data attribution](data/ATTRIBUTION.md)
- [Native coding study results](docs/NATIVE_STUDY_RESULTS.md)
- [Native study implementation](docs/NATIVE_STUDY_IMPLEMENTATION.md)
- [Review of the subsequent research brief](docs/NEXT_ANALYSIS_REVIEW.md)
