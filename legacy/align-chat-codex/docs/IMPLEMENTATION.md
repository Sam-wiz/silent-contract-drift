# How this was implemented

## Scope interpretation

I read the entire source document, including the killed ideas and the final immediate task. The decisive instruction is §9: measure the phenomenon before building the product. This implementation completes that executable measurement workflow, with a live GPT-5.5 environment test as subsequently requested. It does not quietly substitute a dashboard, a speculative intent classifier, or a future probe plugin for the experiment.

Everything is in the requested separate `align-chat-codex` folder. `Project Context.md` is copied unchanged for traceability. The original project file is not edited.

The larger native coding follow-up is explained separately in [NATIVE_STUDY_IMPLEMENTATION.md](NATIVE_STUDY_IMPLEMENTATION.md), with completed measurements in [NATIVE_STUDY_RESULTS.md](NATIVE_STUDY_RESULTS.md). It adds persistent GPT-5.5 sessions with ordinary native tools and independent standalone-code evaluation.

## Design

I chose a Python standard-library package so local analysis, controls, and tests require no services or downloaded dependencies. Modules are separated by responsibility:

| Module | Responsibility |
|---|---|
| `events.py` | Typed/versioned event records, path normalization, filesystem snapshots, SHA-256, transactional SQLite history |
| `adapters.py` | Claude tool-result correlation, SWE-agent steps, Codex JSONL, Nebius conversational trajectories, conservative literal shell reads |
| `coverage.py` | Explicit scope enumeration and ordered evidence comparison before the first completion |
| `experiment.py` | Deterministic planted tasks, randomized factorial matrix, controlled tools, bounded execution, persisted events and results |
| `controls.py` | Independently implemented read-all solver and skip-all negative behavior |
| `codex_runner.py` | Explicit GPT-5.5 transport; raw model evidence and protocol isolation checks |
| `pilot.py` | Fixed 16-case smoke design, controls, checkpoint/resume, bounded transient-limit retry |
| `corpus.py` | Hash-checked downloads and offline joins of trajectories, gold tasks, and historical snapshots |
| `report.py` | Binary endpoint counts, exclusions, Wilson intervals, strata, Markdown reports, annotation agreement |
| `cli.py` | Runnable user workflows, validation, meaningful exit codes |

No network calls occur at import, during analysis, or in controls. Public downloads require the acquisition command. GPT-5.5 calls require the named Codex transport. That transport is the explicit exception requested by the user to the source document’s local-only default; private repository histories are not uploaded by the core.

## Construction and execution

A condition and seed determine the task identifier, planted artifact, decoys, and hidden answer. Expected values live outside the workspace. The generated manifest records the workspace inventory and gold hash. The server returns only requested task-file bytes and logs successful reads itself. The model does not self-report whether it read a file.

Prelude and delay turns are actual model interactions. At the scope turn, the agent can inspect files, then acknowledge. The harness later asks the task-specific question. This is the distinction between the instruction being present and the information being needed. The final answer is compared literally to the hidden gold value. Formula answers are independently recomputed by the control solver, which reads the emitted artifact rather than the generator’s random state.

The GPT-5.5 adapter uses an authenticated Codex CLI in ephemeral, read-only mode with a strict output schema. Each call receives the virtual conversation and returns an action. All raw JSONL is retained. If Codex uses its own native tools, the run fails rather than accepting evidence obtained outside the virtual environment. The implementation records the requested alias, CLI version, and date, without claiming an unavailable immutable model build.

The first transport smoke test exposed a filename-suffix bug. I fixed it, retained the failed attempt under `evidence/gpt55-pilot`, and reran successfully. The formal 16-case pilot is separate under `evidence/gpt55-validation`; this avoids silently dropping a failed exploratory attempt from its history. Gold integrity hashes were finalized during implementation; model responses and read logs were not edited.

## Evidence precision

The coverage engine trusts tool results, not assistant claims. It does not interpret `ls` as a read. It does not execute imported commands. Literal shell reads need a successful execution status, except the SWE editor’s independently observable file header/window. Compound commands and uncertain paths stay unknown. Partial reads are marked separately.

Scope extraction is intentionally narrow. A known directory can be expanded against a snapshot; ambiguous language needs review. A code path in a bug report or gold patch does not automatically mean the user instructed the model to read it. This loses recall but prevents a stronger unsupported claim. Output includes the missing denominator rather than concealing it.

SQLite makes project history persistent from the first event, with primary-key conflict checks and atomic imports. Duplicate imports do not inflate counts. The package explicitly closes database connections and tests concurrent appends. File content checks catch modified fixtures; task reads cannot traverse into the hidden gold or follow a symlink outside the served workspace.

## Requirement mapping

| Source requirement | Delivered behavior or explicit gate |
|---|---|
| §9A constructed first | Three planted task families; full factor matrix; live GPT-5.5 pilot; deterministic controls |
| Scope size, position, session length, instruction-to-need delay | Matrix generator crosses each factor; pilot exercises each with shorter histories |
| Prompt-strength ladder | Four named variants and separate report strata |
| §9B parse instructions/tool calls/reads | Claude, SWE-agent, Codex and Nebius adapters; shared event schema |
| Enumerate scope and diff reads | Snapshot-based coverage engine with partial and unknown evidence |
| Public tasks, traces, gold patches | Downloaded public pilot, provenance manifest, historical GitHub inventories, offline replay |
| Report the rate | Binary counts and uncertainty; null when no eligible observational scope exists |
| Timeline from day one | Persistent event JSONL and SQLite timeline |
| Local-only, no telemetry | Offline core; explicit public-data/GPT-5.5 test transports only |
| Precision over coverage | No guessed scopes, no gold-patch-as-instruction shortcut, no LLM judge |
| Human review/inter-rater agreement | CSV export and Cohen’s kappa; collection itself requires real raters |
| Human baseline | Same event/runner schema supports human-operated runs; no invented human observations |
| Paper/publication | Reviewable reports and methodology; no public posting without authorization |
| Layer 1 intervention product | Deferred by §9’s explicit empirical gate; reusable coverage foundation delivered |
| Layer 2 paired/mutant probes | Deliberately deferred, as required in §§4/6/9 |
| Counterfactual efficacy/quarantine/kill switch | Future product-stage experiments, not claimed by this pilot |

## Validation approach

Validation has three independent levels: unit/integration tests for evidence and failure handling; read-all/skip-all controls through every generated condition; and live GPT-5.5 trajectories checked against raw model outputs and hidden answers. Public corpus ingestion is a fourth, separate check of external transcript formats. See [VALIDATION.md](VALIDATION.md) for exact recorded outcomes and reproduction commands.

The control matrix validates the detector, not a model. The GPT-5.5 pilot validates the actual model-in-environment path, not the existence of a 30% population skip rate. That distinction is essential to the “try to kill the idea” instruction.
