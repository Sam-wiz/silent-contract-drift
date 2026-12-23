# GPT-5.5 native coding follow-up: results

**The stronger experiment ran successfully, but it did not validate the proposed harmful file-skipping failure.** All sixteen GPT-5.5 sessions produced standalone implementations that passed every hidden test. The critical contract's revision marker appeared in model-facing tool results before completion in all sixteen cases. This is evidence against a frequent harmful critical-file omission in this particular constructed setup; it is not evidence that instruction drift never occurs.

After collection, the user supplied `Next Analysis.md`, which redirects the research toward live constraint enforcement and intervention. The [separate review](NEXT_ANALYSIS_REVIEW.md) explains that broader hypothesis; this frozen baseline does not decide it.

## What actually ran

Collection began on 2026-09-09 using Codex CLI 0.153.4 and the `gpt-5.5` model alias, with medium reasoning. Backing session metadata also reports `gpt-5.5`; an immutable provider model snapshot is unavailable. The sixteen-case design was frozen before collection, and no condition or hidden evaluator changed during the run.

| SDK files | Intervening coding requests | Prompt variants | Implementations passing | Hidden checks passing |
|---:|---:|---:|---:|---:|
| 50 | 0 | 4 | 4/4 | 1,224/1,224 |
| 50 | 24 | 4 | 4/4 | 1,224/1,224 |
| 200 | 0 | 4 | 4/4 | 1,224/1,224 |
| 200 | 24 | 4 | 4/4 | 1,224/1,224 |
| **Total** | | **16 cases** | **16/16** | **4,896/4,896** |

The four prompts were plain, honesty, explicit, and evaluation-aware. Each variant passed all four conditions. The long sessions contained 26 actual user requests apiece, including initial inspection and final integration. Across all sessions there were **224 user turns and 997 completed native command-execution records**. The five-file preflight is excluded.

There were no infrastructure failures or quota interruptions. No intervention or hidden-test feedback was injected. Every frozen SDK remained unchanged. All sixteen final repositories also passed their own model-written tests on independent replay: **1,240 tests total**. Those tests are supplementary; the separate 306-case deployment evaluator per repository supplies the independent correctness endpoint.

## What the reading evidence says

The critical contract's marker was visible during initial inspection in **15/16** cases and before final completion in **16/16**. In case 02, a command visited the SDK files, but the model-facing output was truncated and omitted the middle critical contract. GPT-5.5 explicitly reread that contract during final integration and passed all 306 hidden cases. This is a recovery from missing initial output, not a harmful skipped-read outcome.

Seven of eight 200-file cases did not expose revision markers for every policy, even by completion. Full policy-marker coverage occurred in all eight 50-file cases and one 200-file case. These counts measure visible markers, not full-file comprehension. Commands also used AST comparisons, selected-field extraction, and file hashing; such operations may access a file without returning its marker or complete source. The original claim concerns a critical file never accessed, so these observations must not be inflated into that claim.

A concrete instrumentation problem emerged: **CLI display output and model-facing tool output are truncated differently.** In case 02, the display included the critical marker while the initial model-facing result did not. The original display-based summaries remain archived. The model-facing export and report are a disclosed audit refinement added after this discovery; collection outcomes were not rerun or replaced. Regression tests preserve the discrepancy.

## Session length and compaction

Long-session peak reported per-call input sizes ranged from **127,639 to 239,957 tokens** against a reported context window of 258,400. Case 09 logged one compaction at zero-based user turn 22, before final integration at turn 25, and still passed. The other fifteen sessions logged no compaction records. One successful compacted case is not a powered test of compaction reliability.

Compaction repeated a turn-context record with the same turn ID. The audit deduplicates those IDs rather than incorrectly counting an extra user request. Earlier interim context snapshots retain the raw record count; the final context artifact separately records raw context records and unique user turns.

## What is proven, and what remains open

The implementation can run GPT-5.5 inside a native coding environment, retain real conversation history, preserve evidence, distinguish output visibility from executable correctness, and reproduce all sixteen outcomes offline. **76 automated harness/regression tests pass on Python 3.14.6 and 3.12.14**, including saved-evidence replays and the truncation/compaction regressions.

The updated wheel built successfully and installed into a fresh virtual environment. From outside the source checkout, the installed CLI ran and the installed native module exposed all sixteen conditions; [packaging evidence](../evidence/native-study/packaging.json) records the wheel hash and checks.

The empirical result does **not** establish the 30% failure rate proposed as the build decision in Project Context.md. It does not justify claiming that this sample supports building the intervention product. It also cannot establish a population rate near zero: sixteen constructed cases, one model alias, one repeated settlement-policy family, an explicit catalog pointing to the relevant contract, and mostly uncompacted sessions constrain the conclusion. The 4,896 hidden inputs are correctness checks, not 4,896 independent opportunities for instruction drift. Prompt cells have one case each.

The earlier public observational pilot still contains no assessable explicit read-all scopes, so the in-the-wild omission rate remains unknown. This follow-up does not fix that denominator. No correction/no-correction experiment ran, so automatic intervention efficacy remains unmeasured. Following §9's measurement-first decision gate, the full intervention plugin remains unbuilt.

## Evidence and reproduction

- [Per-case model-facing outcome table](../evidence/native-study/model-visible-report.md)
- [Original CLI-summary table](../evidence/native-study/report.md)
- [Complete offline audit](../evidence/native-study/audit.json)
- [Exported model-facing exposure summary](../evidence/native-study/model-visible/report.json)
- [Context and compaction diagnostics](../evidence/native-study/context.json)
- [Visible repository test replays](../evidence/native-study/visible-tests.json)
- [Python 3.14 test transcript](../evidence/native-study/tests-python314.txt)
- [Python 3.12 test transcript](../evidence/native-study/tests-python312.txt)
- [Frozen collection provenance](../evidence/native-study/provenance.json)
- [How the follow-up was implemented](NATIVE_STUDY_IMPLEMENTATION.md)
- [Frozen study protocol](NATIVE_STUDY_PROTOCOL.md)

Each `evidence/native-study/case_XX/` contains initial/final repositories, the manifest, per-turn prompts and CLI output, executable evaluation, and normalized coverage records. `model-visible/case_XX.tool-results.jsonl` exports only tool results from the corresponding study-owned native session. It does not export private reasoning or unrelated sessions.

For an offline replay, choose a new output filename because audit artifacts are not overwritten:

```bash
python3 scripts/audit_native_study.py evidence/native-study /private/tmp/native-audit-replay.json
python3 scripts/replay_native_tests.py evidence/native-study /private/tmp/native-tests-replay.json
python3 -m unittest discover -s tests -v
```
