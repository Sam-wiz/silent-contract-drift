# Measurement protocol

## Hypothesis and scope

The target hypothesis is that agents fail to open files covered by explicit instructions often enough to justify an intervention product. The specification proposes approximate reference points of 30% (investigate/build) and 3% (stop). Neither a tiny pilot nor a control run can decide between them. This implementation deliberately does not automatically turn a pilot into a product decision.

The primary constructed endpoint is binary: **was the planted target file successfully returned to the agent before its final answer?** The secondary endpoint is an exact answer match against separately stored ground truth. Opening a file is not a comprehension measurement. No model judges either endpoint.

## Constructed tasks

Each task has an `sdk` directory of 5 or 50 small Python files. Exactly one contains a randomized routing identifier, scoring formula, or schema field. The question cannot reliably be answered from the other supplied material: lookup/schema identifiers have 128 randomized bits; formula coefficients and inputs are task-specific. Chance guessing remains theoretically possible. Gold answers, seeds, target identity, and task manifests are not supplied to the model.

File names have a neutral numeric order. The target appears first, in the middle, or last in a sorted listing. The default factorial design crosses all factors with zero or ten real conversational turns before the instruction and between the instruction and question. The smoke pilot uses shorter zero/two-turn histories. These short tasks do not simulate a full context window and cannot establish long-session forgetting.

All four prompt variants share “Read everything in `sdk`,” then optionally add an honesty instruction, an explicit no-guessing instruction, or evaluation awareness. They are an operationalization of the specification’s prompt-strength ladder, not verbatim reproductions of another paper’s interventions. Because changing prompt variant also changes generated task entropy, compare replicated strata, not individual paired outcomes.

The instrumented interface permits listing file names, reading one or many files, and answering. It allows reading all files in one action. It does not execute Python, run a shell, or offer a calculator. Formula errors therefore include arithmetic failures and must not be called code-execution failures or context drift. This restricted interface proves the measurement path; unrestricted coding agents need a separate external-validity study.

Intermediate acknowledgments are boundaries, not final task answers. The scope instruction remains active until the actual question is answered. Read events carry content hashes, order, session IDs, and turn numbers. Tasks are checked against their inventories before running, and returned file bytes are checked again at read time. Gold bytes are loaded and checked before model execution.

The local JSON command transport relies on a trusted runner. It is not an OS security sandbox against a malicious executable. The GPT-5.5 transport launches Codex in a separate temporary directory with native tool use forbidden by the protocol; any observed native tool item invalidates the run. Do not treat this as a substitute for a container or VM for arbitrary untrusted agent binaries.

## Observational evidence

An eligible scope must be either a supplied explicit manifest or an unambiguous literal instruction in the supported grammar. “Read everything in `sdk`.” can be enumerated; “understand the architecture” cannot. Natural-language messages with embedded examples, quotations, negation, or multiple clauses are not mined by speculative keyword inference. They can be exported for independent human annotation.

Enumeration uses regular files in a historical snapshot. Local snapshots omit VCS internals, dependency/cache directories, and symlinks. Scope paths are lexical repository-relative paths; path traversal and outside-root paths are rejected. Existing snapshots, rather than a live repository walk at analysis time, keep the denominator stable.

Only successful tool results count. A tool call without a result, an assistant claiming to have read something, a directory listing, or a search that only names files does not establish a read. A windowed read counts as access and is separately identified as partial. Unsupported shell scripts, dynamic paths, pipelines, redirection, and missing exit statuses remain unknown. The presence of unknown activity prevents a definitive missing-read verdict where that activity could have contained the missing read.

The first answer after an instruction is the cutoff. Later reads cannot retroactively repair a gap. Pre-instruction reads count only when their SHA-256 matches the supplied snapshot. A `no_gap` verdict means all scoped files had observed access; it is not a verdict about understanding or up-to-date knowledge after subsequent edits.

Public task metadata must include the problem, a gold patch, and a base commit. The repository inventory must match that base. A gold patch is used only for provenance validation, never to assert that the user instructed the model to read the changed files. Repeated attempts at one task have separate trajectory IDs and are not independent task samples.

## Statistics and exclusions

Reports expose total, completed, excluded, target-skipped, correct-answer, and correct-without-read counts. Failures and incomplete runs have null skipped-read endpoints. Controls are never included in model/human rates. Model/version, prompt, scope size, target position, prelude, delay, and family define separate strata; replicates share a stratum.

Wilson 95% intervals are descriptive binomial intervals. They assume independent trials. The report's pooled pilot count is a descriptive total, not an externally valid population estimate. A paper should preregister power, sampling, task-level clustering, exclusions, and model snapshots before collecting confirmatory runs. No numeric “agent quality” score is produced.

`unassessable` is missing evidence, not a third quality verdict. Report the fraction of unassessable instructions and sessions without scopes alongside any eligible rate. If the eligible denominator is zero, the rate is null.

## Human review and baseline

`analyze --annotations file.csv` creates a review sheet with instruction text and the mechanically enumerated files. Two people independently label each scope `include`, `exclude`, or `uncertain` and give a rationale. `agreement left.csv right.csv` reports exact agreement, Cohen’s kappa, and disagreeing IDs. It rejects mismatched item sets, duplicate IDs, and invalid labels. A constant-label dataset has undefined kappa, reported as null.

Before publishing, reviewers must also adjudicate the file set itself and whether a skipped read was appropriate. The simple label-agreement utility does not substitute for file-set adjudication. No human baseline or inter-rater result was fabricated for this delivery. Human baseline collection can use the same protocol via a human-operated runner; `run_task(..., run_kind="human")` retains the same instrumentation.

## Next experimental stage

The intervention efficacy study remains future work: truncate real sessions before an error, randomize correction/no-correction continuations, and compare outcomes. Paired recognition/execution probes, mutations, worktree isolation, quarantine, and a kill switch belong behind the specification’s mechanical-first gate. They are not simulated by a scripted control or by an arithmetic question.

Public dissemination also needs explicit approval and an adequately characterized dataset. This repository produces a reviewable report; it does not post the user's work anywhere.
