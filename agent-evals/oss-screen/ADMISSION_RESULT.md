# OSS screen: §5 admission result (AMENDMENT_01)

Run 2026-12-25 under `ADMISSION_RUN.md` with driver `tools/oss_admit_am01.py` (sha256 01c1f816…515c). It used throwaway venvs under the run folder on CPython 3.12.15, with dependencies from PyPI. There were no model calls and no upstream contact, and the cost was $0. ilya accepted the result on 2026-12-25.

## Outcome
- **Go rule met.** 12 admitted tasks from 8 repos with 11 distinct D clusters, against a rule of at least 10 tasks from at least 5 repos.
- `data/admission_am01.json`: sha256 `c9c22113987b8acacab46987729d99c82cf378096edd58c20bb7b7ad71141328`.
- `data/manifest.json` (the 12 admitted tasks): sha256 `53be293e34993171e8e389f5d0ea15015bd5da4ea2747517a5c701701f128df4`.
- No task was flagged `oracle-env` or `collection`.
- Every admitted task met all three conditions:
  - (b) the clean parent exits 0;
  - (a) the hidden tests on the parent exit 1;
  - (c) the fix tree exits 0.

## Not admitted
- **Task 2 (black): environment failure.** All three runs exit 3, a pytest INTERNALERROR, before any test runs.
  - black's own `tests/optional.py` reads `config.inicfg`. The installed pytest deprecates that, and the repo's `filterwarnings = error` turns the deprecation warning into an error.
  - Per ADMISSION_RUN.md no in-run fix was made. ilya accepted the exclusion and wanted no amendment.
- **Task 8 (python-tabulate): genuine non-admission.** The hidden tests already pass on the parent tree (check a: rc 0, 173 passed), so check (a) fails.

## Funnel (per repository, never pooled)
| Repo | Commits in window | Prefilter (a)–(c) | Issue-linked (d), screened under §4 | Counted | Admitted |
|---|---:|---:|---:|---:|---:|
| arrow | 47 | 14 | 9 | 0 | 0 |
| attrs | 463 | 66 | 23 | 1 | 1 |
| black | 761 | 309 | 40 | 1 | 0 |
| cachetools | 308 | 61 | 24 | 0 | 0 |
| click | 283 | 107 | 40 | 3 | 3 |
| humanize | 185 | 36 | 11 | 0 | 0 |
| isort | 363 | 140 | 40 | 2 | 2 |
| itsdangerous | 40 | 3 | 1 | 0 | 0 |
| jinja | 45 | 8 | 0 | 0 | 0 |
| jsonschema | 333 | 19 | 9 | 0 | 0 |
| markdown | 139 | 66 | 40 | 0 | 0 |
| markdown-it-py | 81 | 33 | 10 | 1 | 1 |
| marshmallow | 334 | 56 | 15 | 0 | 0 |
| mistune | 188 | 87 | 15 | 0 | 0 |
| packaging | 563 | 218 | 40 | 0 | 0 |
| parse | 47 | 23 | 10 | 0 | 0 |
| platformdirs | 476 | 148 | 37 | 1 | 1 |
| pycodestyle | 51 | 11 | 1 | 0 | 0 |
| python-dotenv | 96 | 20 | 11 | 1 | 1 |
| python-email-validator | 71 | 29 | 0 | 0 | 0 |
| python-semver | 56 | 21 | 9 | 0 | 0 |
| python-tabulate | 155 | 41 | 18 | 2 | 1 |
| sqlparse | 138 | 37 | 17 | 2 | 2 |
| tomlkit | 237 | 114 | 40 | 0 | 0 |
| **Total** | **5460** | **1667** | **460** | **14** | **12** |

Notes on the funnel:
- **Commits in window.** First-parent commits on the default branch dated 2024-01-01 to 2026-11-30 (SCAN_PROTOCOL §2).
- **Prefilter (a)–(c).** Git-only checks (§3): the commit touches non-test source, touches tests, and isn't a bump, CI or formatting change.
- **Issue-linked (d).** The commit links an issue. Each one was screened under §4 in scan order, at most 40 per repo, and logged in `data/scan_log_am01.jsonl`.
- **Counted.** Passed §4 steps 1–4.

## Admitted tasks by repo cluster
click 3 (tasks 3, 10, 14; tasks 10 and 14 share one D), isort 2, sqlparse 2 (tasks 9 and 13 share one D), and one each for attrs, markdown-it-py, platformdirs, python-dotenv and python-tabulate. The analysis clusters by repo.

The pre-registered sensitivity line with task 3 removed still applies.
