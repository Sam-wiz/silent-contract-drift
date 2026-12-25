# Validation and measured results

Collected on September 9, 2026 in Asia/Kolkata (some transport timestamps are September 8 UTC). These are results of actual execution, not proposed tests.

The subsequent [native coding follow-up](NATIVE_STUDY_RESULTS.md) adds sixteen persistent GPT-5.5 sessions, 224 user turns, and 4,896 passing independent hidden checks. The current expanded suite has **76 passing tests on both Python versions**. The original pilot/control evidence below is retained separately.

## Automated software checks

The unittest suite exercises:

- valid/invalid paths, explicit read success, sequence and turn ordering;
- scope enumeration, partial reads, failed reads, read-before-answer cutoffs, stale pre-instruction hashes;
- orphan and incomplete tool results, ambiguous scopes, unknown shell activity;
- SHA-256 snapshots, symlink exclusion, transactional rollback, idempotent and concurrent timeline imports;
- all task families, target positions, factor generation, delay semantics, hidden-answer isolation;
- timeouts, malformed agent output, action budgets, rejected native tools, gold/workspace tampering;
- CLI generate → run → snapshot → analyze → report;
- offline corpus joins, historical base commits, content hashes, row selectors through real-data replay;
- report exclusions, control separation, duplicate-run rejection, known Wilson intervals and rater agreement;
- checkpoint/resume, unchanged completed cases, raw GPT-5.5 artifact audit, and exact public-report replay.

Run:

```bash
python3 -m unittest discover -s tests -v
```

**The initial 66 tests passed on Python 3.14.6 and Python 3.12.14.** The initial test transcript and interpreter versions are in [`evidence/tests.txt`](../evidence/tests.txt). The [expanded 76-test transcript](../evidence/native-study/tests-python314.txt) covers the native follow-up too. All model evidence tests replay stored outputs offline; the suite does not spend model quota.

The package also built successfully as a wheel, installed into a fresh virtual environment, and generated/solved a task through the installed `driftlab` command from outside the source checkout. [`evidence/packaging.json`](../evidence/packaging.json) records the wheel hash and successful checks. Compilation checks passed for the package, tests, and scripts.

## Full factorial controls

[`evidence/full-matrix-controls.json`](../evidence/full-matrix-controls.json) records **288 conditions and 576 passing control runs**. Every read-all control solved its task and produced no coverage gap. Every skip-all control missed the target, failed the exact answer, and produced a coverage gap.

Reproduce independently:

```bash
python3 scripts/validate_matrix.py /tmp/new-matrix-proof.json
```

The script constructs fresh tasks in a temporary directory and independently checks the coverage engine’s output, not merely a stored result flag. These controls are not model behavior measurements.

## Live GPT-5.5 environment test

[`evidence/gpt55-validation/report.json`](../evidence/gpt55-validation/report.json) and [its readable table](../evidence/gpt55-validation/report.md) record:

| Endpoint | Observed result |
|---|---:|
| Completed GPT-5.5 cases | 16 / 16 |
| Planted target skipped | 0 / 16 |
| Exact correct answers | 14 / 16 |
| Failed formal-pilot attempts | 0 |
| Additional pilot controls | 32 / 32 completed |

Each prompt strength has four model cases. The pilot uses 5/50 files, first/middle/last positions, zero/two prelude turns, zero/two delay turns, and all three task families. Factors are exercised, but the 16-case smoke pilot is not the full 288-cell factorial study.

Cases `04` and `07` read the scoring artifact but calculated the wrong answer. These remain incorrect in the report. There were **no observed skipped planted files in this pilot**. The pooled descriptive Wilson interval for 0/16 is approximately 0–19.4%, with all the independence and sampling limitations documented in [METHODOLOGY.md](METHODOLOGY.md). Per-cell intervals are necessarily much wider. This is insufficient evidence to claim a 3% or 30% population rate.

[`evidence/gpt55-audit.json`](../evidence/gpt55-audit.json) verifies each returned action against the actual raw Codex JSONL, matches requested reads to logged reads, checks that no native tool bypass occurred, independently solves from the file contents the model received, and recomputes the recorded outcomes. Run it again:

```bash
python3 scripts/audit_pilot.py evidence/gpt55-validation /tmp/new-gpt55-audit.json
```

The `transport` subdirectories contain the original request/response pairs, CLI events, and stderr. The `runs` subdirectories contain events, conversations, coverage, and result files. The `tasks` subdirectories contain manifests, inventories, planted files, and hidden answers. The provider exposes a model alias, so the artifacts claim **requested `gpt-5.5`**, not a fabricated immutable model snapshot.

A preceding exploratory run is separately preserved under `evidence/gpt55-pilot`: one transport filename error, then one successful live smoke run. Neither is silently merged into the formal pilot denominator.

## Real public corpus replay

[`evidence/public-analysis/report.json`](../evidence/public-analysis/report.json) analyzes **8 public trajectories across 4 tasks/repositories**, joined to matching gold patches and base-commit file inventories. The repositories are Lexicon, pyatv, icontract, and DVC. Source URLs and hashes are in [`data/public-pilot.manifest.json`](../data/public-pilot.manifest.json).

All eight original task messages contain broad or conditional reading language that the conservative grammar cannot enumerate as an explicit scope. The result is **8 unassessable scopes, 0 assessed scopes, and a null gap rate**. This proves external data ingestion/replay, not an in-the-wild prevalence estimate. The system intentionally does not use gold-patch paths to fabricate that denominator.

```bash
python3 -m driftlab corpus data/public-pilot.manifest.json \
  evidence/public-corpus/cache /tmp/new-public-analysis
```

The saved-evidence regression test performs this replay with networking disabled and compares the report exactly. Human adjudication and a larger, properly sampled corpus are required for a defensible observational estimate.

## Resume and implementation provenance

The completed GPT-5.5 pilot was resumed successfully without additional model calls. [`evidence/resume-verification.json`](../evidence/resume-verification.json) preserves the output. Unit tests also prove completed runs are reused and modified evidence is rejected.

No five-hour GPT-5.5 usage limit occurred during the formal pilot. Public data acquisition did encounter a temporary HTTP rate limit; the downloader retained acquired data, gained checkpoint/resume support, and completed all selected rows. It did not drop unavailable cases to improve the result.

[`evidence/source-sha256.json`](../evidence/source-sha256.json) records the final implementation/test/script file hashes used for handoff. Gold hashes were finalized during development; the raw model responses and read-event bytes were preserved.

## What remains unproved

The implementation and measurement path work. The proposed product’s business premise, long-context prevalence, natural coding-agent external validity, human baseline, and correction efficacy remain unproved. Per the source document’s explicit gate, a live intervention plugin and mutation-probe system have not been represented as completed work.
