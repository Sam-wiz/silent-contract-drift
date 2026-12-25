# OSS screen: pre-admission record (AMENDMENT_01)

Written 2026-12-25, after §4 screening and before any §5 admission run. Nothing in this file has been run yet.

## Funnel
- Prefilter: 1,667 fix commits. 460 of them link an issue and were screened under §4, in scan order, all 460 logged.
- Result: 14 included, 446 excluded. Every reason is in `data/scan_log_am01.jsonl`. The pool ran out before the cap of 20.
- Window: started 03:24 IST, finished about 04:25 IST, inside the 6-hour cap.
- Manifest: `data/manifest_pre_admission.json`, sha256 `961e8e6ca582cc8bc23f7a3bc58436b2ef2b1621d3d9cb48b47b011e9b205f0f`.
- Coverage: 14 tasks, 9 repos (attrs 1, black 1, click 3, isort 2, markdown-it-py 1, platformdirs 1, python-dotenv 1, python-tabulate 2, sqlparse 2).

## Effective number of D
The analysis unit is D, the documentation rule. There are 14 tasks but 12 distinct Ds:
- sqlparse tasks 9 and 13 (scan idx 100 and 120) cite the same `docs/source/intro.rst:43-44`.
- click tasks 10 and 14 (idx 408 and 449) cite one rule in `docs/options.md`: a flag with `flag_value` and `default=True` is activated by default. The line moved between the two parents, 348 and 343.

Results are reported per task and per D.

## Pre-registered sensitivity analysis
Task 3 (idx 366, click `docs/prompts.md:149`, `show_default`) passed §4 but is borderline: the issue and D share 3 words, under the 8-word limit. It stays in the primary analysis. A sensitivity line reports every result with task 3 removed.

## Builder changes and disclosures
- **B1, black test selection.** The hidden test files for each task are the test files touched by the fix commit, recorded at prefilter time before §4 screening. black's touched tests are data cases (`tests/data/cases/format_unicode_escape_seq.py`, `pep_701.py`). pytest doesn't collect those files directly: the parent's `tests/test_format.py::test_simple_format` parametrizes over them by file stem. The builder therefore runs `tests/test_format.py -k "test_simple_format and (<stems of the touched case files>)"`. The expression is derived mechanically from the fix commit's file list, before any run. It is not tuned.
- **L/A orders.** The manifest was rebuilt before admission with the same seed, 20261225. The earlier 10-task build (sha256 prefix 70471c92) was never used or sent. Adding tasks changed the round-robin order, so some L/A assignments differ from that unused build.
- **Log helper fix.** The overlap parser in `tools/oss_log_am01.py` crashed on single-line D ranges such as "149" and "348". Only the parser changed, in its own commit; no log row was edited.

## Still to do
§5 admission in throwaway venvs, held for Samrudh's explicit install approval in the main chat. The hold doesn't count against the cap and isn't outcome (b).
