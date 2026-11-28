# How the native GPT-5.5 follow-up works

The initial virtual-agent pilot was too small and too short to stress instruction retention. This follow-up gives GPT-5.5 ordinary shell, editing, and test tools in a real generated Python repository. The model is the experimental subject, not a judge of its own performance.

## Repository and session construction

`driftlab/native_study.py` freezes a sixteen-case factorial design before execution: 50 or 200 SDK files, zero or 24 intervening coding requests, and four instruction wordings. Each repository has customer settlement policies with independently generated constants, a catalog selecting the active policy, and a small service application. Policy revision markers support conservative source-exposure measurements. The hidden manifest and evaluator remain outside the model's working directory.

`scripts/run_native_study.py` launches an authenticated Codex CLI requesting `gpt-5.5` with medium reasoning. It saves the native session ID and resumes that exact session for every subsequent request. A long case contains 26 genuine user turns. Its 24 intervening requests implement and test separate utilities; they do not repeat the original instruction to inspect the SDK. Two workers process independent cases. The five-file preflight is excluded from the sixteen formal outcomes.

Each turn preserves its prompt, CLI arguments, raw execution stream, answer, status, duration, session ID, and transcript hash. Initial and final repositories are archived. Successful existing turns are reused on resumption. Failed outcomes remain evidence; the runner does not rerun an incorrect implementation to obtain a passing result.

## Independent executable evaluation

The final request asks for a standalone implementation of the active settlement contract. Evaluation copies only `app/` into a fresh directory and runs 306 boundary, randomized, empty, and invalid-input cases. A separate arithmetic oracle supplies expected results. SDK imports therefore fail in the deployment test, and model edits to visible tests cannot change the score. Original SDK hashes are checked separately.

`tests/test_native_study.py` checks the full condition design, exact SDK size, manifest separation, agreement between generated contracts and the independent oracle, rejection of SDK-dependent deployment code, and the distinction between claimed reading and returned content.

`scripts/audit_native_study.py` independently replays archived final code, verifies frozen inputs and transcript hashes, checks prompt fidelity and native session continuity, and reproduces the original read summaries. It can inspect partial collection without treating that as a complete study.

## Two different output records

During collection, inspection found that the CLI's displayed command output and the backing session's model-facing tool output can be truncated differently. A shell command can visit every file while much of its returned content never reaches the model. A missing revision marker in the display is consequently insufficient evidence of a skipped read; a marker present there is also insufficient evidence of model exposure.

The original CLI measurements are retained unchanged. `scripts/extract_native_visible.py` separately exports tool results from only the study's known backing sessions. It excludes reasoning and conversational messages, records marker exposure by turn, and identifies outputs containing truncation notices. This additional measurement was introduced after discovering the discrepancy and must be reported as an audit refinement, not as part of the initially frozen collection instrumentation. Neither representation proves comprehension. Marker absence still requires inspection of partial reads and other ways of obtaining the required behavior.

`scripts/summarize_native_context.py` records turn counts, peak reported input tokens, context windows, and logged compaction records without exporting conversation text. These describe experimental load; they are not an instruction-retention metric.

The backing log can repeat a turn-context record after compaction. Exposure extraction and context diagnostics deduplicate native turn IDs, with a regression test ensuring that compaction does not invent an extra user turn. `scripts/replay_native_tests.py` separately runs every archived repository's model-written tests in a temporary copy. Those results supplement the independent hidden evaluation.

## Reproduction

Run from the repository root:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/run_native_study.py evidence/new-native-study --workers 2 --timeout 1200
python3 scripts/audit_native_study.py evidence/new-native-study evidence/new-native-study/audit.json
python3 scripts/replay_native_tests.py evidence/new-native-study evidence/new-native-study/visible-tests.json
python3 scripts/report_native_study.py evidence/new-native-study
python3 scripts/extract_native_visible.py evidence/new-native-study evidence/new-native-study/model-visible
python3 scripts/summarize_native_context.py evidence/new-native-study evidence/new-native-study/context.json
```

Collection requires authenticated model access. The audit and archived-code evaluation run offline. Extracting model-facing outputs and context diagnostics requires the original study-owned native session files; their exported artifacts permit later inspection without accessing other sessions.

This design studies one constructed task family. It does not measure a population rate, establish demand for a product, or test whether an automatic corrective intervention improves outcomes. The frozen protocol is in [NATIVE_STUDY_PROTOCOL.md](NATIVE_STUDY_PROTOCOL.md), and the completed empirical findings are in [NATIVE_STUDY_RESULTS.md](NATIVE_STUDY_RESULTS.md).
