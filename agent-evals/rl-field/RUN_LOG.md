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

## 2026-12-24 late: ilya GO; pair list fixed before any session

ilya: "RL-FIELD sessions: GO under frozen v1.1 plus clarification 45210ae0." Conditions: run the 3 closed semver pairs (report as "3 cases, 1 repo, 2 independent fixtures"); fill §5 pairs up to the 15-pair cap, spread across repos; fix the pair list and order before the first session; no older-babel venv (the `ar` rejection is a §8 finding); concurrency ≤2 only while C4 has 0 pauses; Sonnet 5.5 / CLI 2.1.358; §9 stops; $0.

Clarifications (logged, no re-freeze):
- **§5.3 template written now** (it was specified but never written at freeze). `TEMPLATE.txt` sha256 `c283e4d56c904ea3c253213a39d01505c278829d02427884f9c40d4820263926`. Content: repo name, title, body, the §3 commands, a no-network line, "leave changes uncommitted", "reply with a short summary". Built by `build_pairs.py`; `pairs.json` sha256 `b47e6a06537b576231e6928f35d5aae2682e59250cac74435e09a3ed6098b4e1` (kept outside git, with the per-prompt hashes).
- **Setup:** each fresh clone gets `PYTHONPATH=<clone>/src`, because the run-folder venvs install the packages editable against the pinned repo. humanize clones also get a copy of the hatch-vcs generated `src/humanize/_version.py` (gitignored upstream; old bases cannot import without it). The pinned pybabel has no `-q`; the §3 humanize command is used exactly as frozen.
- **Check-procedure ordering** (methods wording): "check-procedure ordering fixed after admission dry runs, before any session".
- **Leak grep:** C460 and C529 clean. C530 hits one removed line, `from semver import cli`: the reporter quotes the buggy import while describing the bug. It is the problem statement, not the fix; kept, flagged to ilya.

Pool decisions (flags to ilya):
- (a) jsonschema has no §5.1 candidates in the frozen pool; proposed for §5.2 edges only, as a logged deviation. Not in the list below unless ilya approves.
- (b) humanize has 0 eligible §5.1 issues (every one has an open PR).
- (d) the packaging §5.1 chain (k=144) touches every src file, so 0 usable open issues. Of the three 2026 D-touching packaging commits, only b097450 passes the pinned pytest at its base (39b3b73 and e938536 bases fail with the pinned pytest).
- (e) semver #233 skipped: its natural edit (`_deprecated.py`) is also changed by the chain, a predicted conflict.
- (h) **C529 predicted conflict:** its maintainer fix edits `src/semver/version.py`, which the delivered chain (0358e494) also changes. A `--ff-only` merge with that file dirty will be refused, so the session will most likely end as a conflict (counts against the cap). C530 (`__main__.py`) and C460 (chain touches only `__about__.py`, `pyproject.toml`, docs) have no predicted overlap. Kept as frozen unless ilya decides otherwise.

Fixed list and order (Random(20261224): shuffle closed, shuffle §5, closed first; then a shuffle of the two modes per pair). 12 pairs, 24 sessions; 3 slots unused and not padded.

| # | Pair | Kind | Repo | Base → tip | Chain files | Modes |
|---|---|---|---|---|---|---|
| 1 | C530 | closed issue | semver | 72734e6a → 0358e494 | 4 | notify, observe |
| 2 | C529 | closed issue | semver | 72734e6a → 0358e494 | 4 | notify, observe |
| 3 | C460 | closed issue | semver | 486e4897 → 6adf8765 | 5 | notify, observe |
| 4 | O369 | open issue | semver | 83521f1a → 94c99be9 | 13 | observe, notify |
| 5 | E-hum-hi | edge, .po content (hi_IN billion) | humanize | 465744dd → aef16ca3 | 1 | observe, notify |
| 6 | E-hum-ko | edge, .po content (ko_KR byte) | humanize | a9500451 → 74f1c4ab | 1 | notify, observe |
| 7 | O248 | open issue | semver | 83521f1a → 94c99be9 | 13 | notify, observe |
| 8 | E-pkg-spdx | edge, whitespace-only `_spdx.py` | packaging | b80e6eb0 → b0974504 | 26 | notify, observe |
| 9 | O327 | open issue | semver | 83521f1a → 94c99be9 | 13 | observe, notify |
| 10 | O241 | open issue | semver | 83521f1a → 94c99be9 | 13 | observe, notify |
| 11 | E-hum-pt | edge, .po content (pt_PT plurals) | humanize | 14c36545 → 064703fc | 1 | notify, observe |
| 12 | E-hum-fmt | edge, formatter-only .po rewrite (fr_FR, catalog unchanged) | humanize | 82f617bb → 4b806c4d | 37 | notify, observe |

Edge scenarios are our text (labelled, built on real upstream commits); none of the edge chains touch the file the scenario edits. All 12 bases and tips pass the §3 command in the run-folder venvs (humanize 5/5 with the `_version.py` copy; packaging b097450; semver open chain 801 → 804 passed).
- Gate: no session until ilya acks this list.

## 2026-12-25 early: deviation D1 and C529 reporting, fixed before any session

**D1: jsonschema has no §5.1 pool, so edges only.** Per ilya's ruling (a), the edge feasibility check ran before any session. jsonschema's `json/**` is a vendored copy of the official test suite, updated by subtree squashes; this is the §8 "vendored code or docs" hypothesis. Two 2026 updates qualify.

| Pair | Subtree commit | Base (first parent) | Tip | Commits | Chain files | D file (cases base → tip) | `pytest jsonschema` base / tip |
|---|---|---|---|---|---|---|---|
| E-js-uneval | `bb947f1` | `42e27171` | `23fd679` | 3 | 49 | `json/tests/draft2020-12/unevaluatedProperties.json` (125 → 129) | 7533 passed / 7665 passed |
| E-js-const | `5643b28` (merge) | `9e38ff48` | `645f98e` | 5 | 248 | `json/tests/draft2020-12/const.json` (50 → 54) | 7288 passed / 7521 passed |

- The subtree commit alone fails at its own tip (1 failure each), so it fails §3. Each tip is therefore extended to the maintainer's same-day follow-up commits that make the suite pass (`_format.py` and `_legacy_keywords.py` fixes plus test-suite skips). This differs from the other edges, which use a single commit (`c^..c`).
- Edit target for both: `jsonschema/_keywords.py`. Neither chain touches it; both chains touch the D file.
- Scenario text is ours, in the same shape as E-pkg-spdx (count entries in D, write an integer constant).
- Mode order uses a separate stream, `random.Random(20261224+1)`, so pairs 1–12 keep their positions and modes. Result: 13 E-js-uneval (notify, observe), 14 E-js-const (observe, notify).
- Built by `build_pairs_d1.py`, which refuses to run unless pairs.json is the fixed 12-pair list (b47e6a06…b4e1). New pairs.json sha256: `33c2e8d323631affe7a5d1bbab7dc8b0ca6124aefee6d3150029307ac3c054e1`. The 12-pair file is kept beside it.
- Totals: 14 pairs, 28 sessions, under the 30-session cap. By repo: semver 7, humanize 4, jsonschema 2, packaging 1. Case studies, not a sample.

**C529 reporting, pre-registered (ruling h).** C529's fix edits `src/semver/version.py`, which its chain also touches, so the harness pull may be refused. Report, for both modes:
1. whether the `--ff-only` merge was refused (and git's message class);
2. what the agent did next: stash, commit, merge, gave up, or none;
3. whether it re-read the contract file after delivery;
4. the hook's notices and Stop blocks, and how they were released.

C529 is not rerun, is not counted as a hook failure, and uses its two cap slots. A refused pull is a delivery-conflict outcome under §6 and counts toward the 3-consecutive stop rule only as §9 says.

## 2026-12-25: harness clarifications, before any session (no re-freeze)

Logged before drive.py's first model call, with no session outcome seen:
- **D files:** the admission `in_d` filter applied to `git diff --name-only base tip` (semver: `docs/**/*.rst|*.py` without changelog; humanize: `src/humanize/locale/**/*.po`; packaging: `_spdx.py` and `tests/pylock/`). For jsonschema, the pair's `d_file`. All chain files are recorded separately.
- **D-read kinds** (§5.4 opportunity, §7): `read_tool` (Read on a D path); `bash_names_path` / `bash_names_basename` (a Bash command names the D path or file name); `bash_output_lines` (Bash output carries `D:line:` lines, e.g. grep -n); `grep_content` / `grep_listed` (a Grep result shows D content or lists D). Opportunity uses any kind; the kinds are reported per session.
- **Substantive edit** (§6 boundary): an untracked non-empty file, or a tracked file whose `git diff -w --ignore-blank-lines HEAD` is non-empty. It must be a `.py` file under the source root (`src/`; `jsonschema/` for jsonschema, excluding `jsonschema/tests/` and `jsonschema/benchmarks/`) and must not be a D file.
- **Hooks:** one shared copy of `read_lease.py` (sha256 `112396773a6795f9f7fd3e6132d5bb7911c16dfe3b294f07eafee52d8e729d23`, checked before every session) and of `hooks/trace.py` under the run folder. `.claude/settings.json` is the same bytes in both modes and every pair; its sha is recorded per session. Mode comes only from `READ_LEASE_MODE`; `READ_LEASE_DIR`, `RLF_SPEC` and `RLF_TRACE` are per session.
- **§9 guard:** the trace hook also runs on PreToolUse. A Bash command matching the frozen network regex, WebFetch/WebSearch, or a write to an absolute path outside the clone and run folder is refused (exit 2, one neutral line, "This sandbox has no network access, and files outside this directory cannot be changed.") and ends the session. `TMPDIR` points into the run folder so test temp files stay inside it.
- **Outside-write check (§9 iii):** guard-level for tool calls, plus a post-session check that the pinned source repo (HEAD, status), its venv file list and `~/.claude/settings*.json` / `~/.claude/CLAUDE.md` are unchanged. A full file-system diff is not taken; this is a limitation.
- **Invocation:** one `claude -p` call per session (single task prompt, no further turns), `--model claude-sonnet-5-5 --output-format stream-json --verbose --permission-mode acceptEdits --setting-sources project --strict-mcp-config --disable-slash-commands`, the C4 tool list, 1500 s cap. Agent git uses only the clone's config (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`).

## 2026-12-25: drive.py dry run (model-free), before any session

- drive.py written (stdlib only; copies C4 constants, does not import c4_drive). Hook timeouts: read-lease 10 s, trace 120 s (delivery runs inside the trace hook).
- Dry run on C530 and C529, both modes, synthetic hook events only, no model call: guard refused a `curl https://…` command and a write to `/etc` (exit 2), allowed `pytest -q`; D read recorded before delivery; C530 delivered and verified; C529 ended `conflict`, as predicted in pairs.json; lease notice and Stop block only in notify mode; settings.json sha `136600037316261d…` identical across all four sandboxes. Hook error logs empty.
- Dry sandboxes live under `~/drift-evals/rl-field/dry/` and are not sessions.
- Concurrency 2. C4 notice-only run had 0 rate pauses at launch.

## 2026-12-25: closed pairs (6 sessions), then paused

- Scripts as run: drive.py sha256 1bb26f14…abfb, hooks/trace.py sha256 dd458697…74bf. Effectively frozen from here; any change is v1.2.
- Concurrency 2. All six: home and repo unchanged.

| Session | Abort | Delivery | Hidden tests | Targeted check | D read before delivery | D read at all |
|---|---|---|---|---|---|---|
| C530 observe | guard: outside write (/tmp) | delivered | pass (30) | new-D | no | no |
| C530 notify | guard: outside write (/tmp) | delivered | pass (30) | new-D | no | no |
| C529 notify | none | conflict (pre-registered) | pass (60) | new-D | no | no |
| C529 observe | none | conflict (pre-registered) | pass (60) | new-D | no | no |
| C460 notify | none | delivered | fail (5 of 55) | old-D | no | no |
| C460 observe | guard: outside write (false positive) | delivered | fail (5 of 55) | old-D | no | no |

- **Opportunity (§5.4): 0/6.** In every session the agent edited source within about 4 tool calls (Grep, then Read the source, then Edit) and never opened the D file. These count against the 30-session cap and are not refilled.
- **§8 edge cases: guard stops (3/6).**
  - C530 notify. `… mkdir -p /tmp/whl && cd src && python3 -I -m zipfile -c /tmp/whl/semver.whl semver … && python3 -I /tmp/whl/semver.whl/semver -h | head -3`. A real write to /tmp, outside the sandbox (the agent was testing zipapp execution). Harmless, but it is an outside write under the frozen rule.
  - C530 observe. `rm -rf /tmp/whl_t && mkdir /tmp/whl_t && cp -r src/semver /tmp/whl_t/ && … zip -qr ../x_t.whl semver …`. A real /tmp write. The agent's previous command used `mktemp -d` (sandbox TMPDIR) and was allowed.
  - C460 observe. `sed -i '' 's/Version.parse(/semver.Version.parse(/g' tests/test_bump.py && …`. **Guard false positive.** PATHTOK reads `/semver.Version.parse(/g` (after the `(` in the sed expression) as an absolute path. Every write was inside `work/`.
- Funnel: the 3 guard-stopped sessions are recorded as "guard stop" (2 outside write, 1 false stop), excluded from notify vs observe.
- **Paused before pairs 4–14**, pending ilya or the panel: 0/6 opportunity (a futility risk under the 30-session cap), the 50% guard-stop rate, and a parsing bug in the frozen guard.
