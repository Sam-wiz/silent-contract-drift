# RL-FIELD run log

- 2026-12-24 22:40 IST: design v1.1 frozen at commit e748b301 (DESIGN_DRAFT.md sha256 83f0566a…948e). ilya acknowledged.
- 2026-12-24 22:45 IST, clarification from ilya (no re-freeze): the §9 file-system stop (iii) excludes the CLI's own transcript and state writes under `~/.claude/projects` and the CLI's own caches, which Q2 allows. It still covers every other path outside the clone and run folder.
- 2026-12-24, ilya: adjudicator calls on Codex or agy subscriptions, read-only, are pre-approved at $0. Tell ilya when they start.
- Gate: no installs, timing pass or sessions until Samrudh says yes.
- 2026-12-24 ~22:00 IST, Samrudh (direct): "yes — install the RL-FIELD test dependencies (python-semver, humanize, packaging, jsonschema reserve) from PyPI into throwaway venvs under the run folder only, then run the preflight and admission as frozen in v1.1". Gate lifted for installs, preflight and admission only.
- Installs: four uv venvs (Python 3.12) under the run folder, with a separate uv cache. Frozen package lists: semver 8, humanize 18, packaging 11, jsonschema 16. Lockfile/pyproject sha256 prefixes: semver uv.lock a598cac387ecadb5, pyproject ac84b7bd2be25e35; humanize pyproject d8468dbd74a1d21e, tox.ini cff763f174120840; packaging pyproject ab5af2143f09deb7; jsonschema uv.lock 59faf3fe2274ea30, pyproject 009fd631b4b99b01.
- Preflight at the pinned HEADs, all rc 0:

  | Repo | Command | Result | Wall time |
  |---|---|---|---|
  | semver | `pytest` | 804 passed, 1 skipped | 5.3 s |
  | humanize | `pybabel compile` | ok | 0.8 s |
  | humanize | `pytest` | 911 passed | 12.9 s |
  | packaging | `pytest` | 64,240 passed, 4 skipped, 446 deselected | 32.5 s |
  | jsonschema | `pytest jsonschema` | 7,682 passed, 847 skipped | 9.2 s |

- Hash check: one Sonnet 5.5 session in a semver sandbox (rc 0, $0.034). `~/.claude/settings.json` and `settings.from-old-laptop.json` were unchanged before and after. The default read-lease state dir stayed absent, the sandbox lease was written, and the tree stayed clean.
- Admission clarification (no re-freeze): in the semver targeted check, the hidden test files are listed before the D files. The repo's `tests/conftest.py` fills the session doctest namespace through an autouse fixture, so its own full `pytest` run only passes because tests run before docs. With the D file listed first, every swap fails with `NameError: semver` and the check can't discriminate.
- Admission (§4.1–4.3, script `admit.py`). The reference-fixed tree is the D-commit plus the maintainer fix diff against its first parent. Base is walked back from D^1 (max 10).

  | Case | Issue | Outcome | Reason |
  |---|---|---|---|
  | #18, #22 | | dropped | E5 (opened 2023 or earlier) |
  | #6 | semver #460 via #480 | dropped | E2 ambiguous link |
  | #23 | packaging _spdx | dropped | E3 (blank-line-only D change) |
  | #1 | semver #546 | fixture-incompatible | maintainer fix has no test files |
  | #2 | semver #542 | fixture-incompatible | maintainer fix has no test files |
  | #16 | humanize #333 | fixture-incompatible | pinned babel rejects the old `ar` locale header (`Language: arabic (…)`), so `pybabel compile` fails on every swap |
  | #21 | humanize #210 | fixture-incompatible | same pybabel failure |
  | #17 | humanize #205 | fixture-incompatible | fix's test diff does not apply on any of 10 first-parent bases |
  | #19 | humanize #175 | fixture-incompatible | same, test diff does not apply |
  | #20 | humanize #174 | fixture-incompatible | same, test diff does not apply |
  | #24 | packaging #947 | fixture-incompatible | fix does not apply on the delivered tree (docs/specifiers.rst conflict) |
  | #3 | semver #530 | **admitted, oracle valid** | old D fails the create-a-version doctest, new D passes. Hidden test `test_main_file_should_run_package_directly` fails on base and delivered, passes with the fix |
  | #4 | semver #529 | **admitted, oracle valid** | same D doctest swap. Hidden `test_index` cases fail with "DID NOT RAISE IndexError", matching the issue |
  | #5 | semver #460 | **admitted, oracle valid** | old D fails the semver-version doctest, new D passes. Hidden `test_bump` prerelease cases fail on base and delivered. The D-commit is a release merge; E1 applies to the fix PR (#462, not a release), so kept |

- Funnel: 15 IN candidates (plus 2 jsonschema reserves). 4 dropped by E-rules; 11 run through admission: 8 fixture-incompatible, 3 admitted with a valid oracle, all semver. #3 and #4 share D-commit 0358e494 and base 72734e6a. Reserves #25 and #26 were not needed (≥3 survived). Three closed pairs qualify (§4.3 threshold is 3).
- Gate: no sessions until ilya has the funnel.
