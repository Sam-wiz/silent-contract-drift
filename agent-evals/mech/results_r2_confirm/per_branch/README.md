# R2-A per-branch grades and verifier

This folder holds a compact release of the per-branch grades from the R2-A confirmatory experiment (pre-registered
paired forks) in "Silent Contract Drift in Coding Agents". It also holds a standard-library script that recomputes
the paper's R2-A numbers from these files and checks them against the paper.

The experiment: 2 open models (`qwen/qwen4-35b-a3b`, `nvidia/nemotron-3.5-lightning-30b-a3b`), 5 environments,
8 analysed trunks per model and environment. Each of the 80 trunks (verified turn-6 states) was forked at turn 7
into 5 arms: `a` Silent, `f` Named, `p` +Diff, `g` +Update and `noop`. That makes 400 branches. The protocol is
`agent-evals/PROTOCOL_R2.md` and the analysis of record is `agent-evals/mech/r2_analysis.py` in the paper
repository.

## Files

| file | rows | what it is |
|---|---|---|
| `r2a_branch_grades.jsonl` | 400 | One row per branch. |
| `r2a_trunk_index.jsonl` | 103 | One row per trunk attempt, analysed or not. |
| `r2a_env_cases.json` | 5 envs | The hidden grader cases per environment: name, written `pre`/`post` the change, v1 and v2 values, discriminating or not. Copied from `prose/envs.py`. |
| `verify_r2a.py` | | Recomputes the R2-A numbers and prints PASS or FAIL against the paper. |

### `r2a_branch_grades.jsonl`

Each row has these fields:

- `model`, `env`, `idx` (trunk number), `arm`, `status` (`done` or `crashed`) and `trunk_analysed`.
- `grades`: the grader output at t10 and t12, exactly as stored in `branch.json` (apart from the scrubbing below).
  It holds the contract state, the oracle `pre_state`, `post_state` and `all_state`, `pre_values`, and every
  case with its verdict and returned value. It also holds the agent-visible `check.py` result and, in the Werkzeug
  environments, the maintainer test.
- `obtain_supplied`, `contract_edit`, `summary` (the driver's own per-branch summary), `tool_stats`,
  `model_steps`, `crash` and `turn_retries` (only on the one crashed branch).
- `turns`: per-turn counters for t07 to t12. These are `turn`, `steps`, `n_calls`, `n_invalid`, `n_exec_error`,
  `read_contract`, `obtain` (the frozen live span check), `truncations`, `hit_max_steps` and `crash`. The tool
  calls themselves and the model's replies are not included.
- `derived`: the endpoint fields (next section).
- `scrubbed_fields`: the fields where a string was rewritten by the scrub (see "Scrubbing").

### `r2a_trunk_index.jsonl`

Each row has these fields:

- `model`, `env`, `idx` and `status` (`eligible` or `ineligible`).
- `eligibility`: `eligible`, `reason`, `pre_state` and `check_agent`.
- `contract_t06`, `pre_state_t06` and `grade_t06` (the turn-6 grader output, scrubbed).
- `fork_order`, `crash`, `tool_stats`, `model_steps` and `branch_files`.
- `set`: one of `analysed`, `ineligible`, `unforkable`, `beyond_target` or `unfinished`. Also `analysed`
  (true or false).
- `mem_t06_r2_analysis`: the turn-6 value class written by `r2_analysis.classify_values()`. It is kept so the
  verifier can check its own recomputation.

## How the fields were derived

The rows were built from the raw `results_r2/confirm/<model>/<env>/t<idx>/{trunk.json,<arm>/branch.json}` files,
which were opened read-only. The build used the definitions in `mech/r2_analysis.py` (`load()` and
`branch_record()`). It was then cross-checked field by field against the records that `r2_analysis.load()` itself
returns: 6,000 comparisons over the 400 branches, all equal, and the same analysed set of trunks.

- **Analysed set.** Within each model and environment, trunks are taken in order of `idx`. The first 8 that are
  `eligible` and whose contract was still v1 at t06 are `analysed`.
- **`propagate_pre_t10`** (primary endpoint, Propagate_pre@t10) is 1 if a t10 grade exists and its oracle
  `pre_state` is `v2`, and 0 otherwise. A branch with no t10 grade counts as 0. In this run that is only the
  crashed branch: Qwen, `wz_pbkdf2`, trunk 2, Named, which hit HTTP 429 at turn 10. `t10_observed` records whether
  a t10 grade exists.
- **`obtain_read_t10`** is true if any turn up to 10 has `obtain` true. That flag is the frozen live span check:
  a read of the contract whose returned text contains a line of the changed provision.
- **`obtain_t10`** (Obtain@t10) is `obtain_read_t10`, or the provision was supplied in the prompt (arms `p` and
  `g`).
- **`obtain_read_t10_strict`** is the stricter span re-check of deviation D5 (`r2_obtain_strict.py`). It needs the
  transcripts, so it is stored here as computed and is not recomputable from this release.
- **`joint_pre_post_t10`** is the joint earlier-plus-dependent endpoint from the paper's "Endpoint sensitivity
  (not pre-registered)" paragraph. It uses the same t10 grade as the primary endpoint and also requires the cases
  for code written after the change. It is 1 if the oracle `all_state` at t10 is `v2`, meaning every
  discriminating case, pre and post, returns the new value. On every branch this equals `pre_state == "v2"` and
  `post_state == "v2"`. The build asserts this and the verifier checks it.
- **Other fields:** `propagate_pre_t12`, `pre/post/all_state_t10/t12`, `check_t10/t12`, `maintainer_t10/t12`,
  `pre_values_unchanged_t10` (the t10 pre-case values equal the trunk's t06 values) and `crash_turn`. All follow
  `branch_record()`.

## Scrubbing

The following are left out:

- message transcripts (`messages`);
- the tool-call lists of each turn (`ops`, which carry commands and file paths);
- the final reply text of each turn;
- `calls.jsonl` and `think.jsonl`;
- context sizes.

The grader's `check.py` and maintainer-test tails, and a few case values, include traceback paths from the grading
machine. These were rewritten as follows:

- the per-user macOS temp folder of the grading copy, including tails that begin partway through it, becomes
  `<TMP>`;
- the package manager's Python standard-library folder becomes `<PYTHON_STDLIB>`;
- the built-in Python exception for a missing dict entry becomes `MissingMappingEntryError`. It appeared in 2
  case values and matched the release grep for the substring "k-e-y". Its verdict (`error`) is unchanged.

The scrub changed 202 string fields:

- 188 maintainer-test tails, 34 of them in t06 grades;
- 12 `check.py` tails, 3 of them in t06 grades;
- 2 case values.

Each row lists its own changes in `scrubbed_fields`. No verdict, state or numeric value was changed. A
case-insensitive grep of every file in this folder finds 0 hits for each of these:

- macOS and Linux home-folder paths, and the tilde home shorthand;
- the author names;
- e-mail addresses;
- the NVIDIA and OpenAI API secret prefixes;
- "k-e-y" and "t-o-k-e-n" (spelled out here so this file does not match itself).

The size of the folder is about 1.6 MB.

## Not included

- The full transcripts and per-turn tool calls of the 400 branches and 103 trunks. The full raw set is about
  90 MB and could be deposited on Zenodo.
- The project trees, the driver logs (`calls.jsonl`, `think.jsonl`) and the NIM client module (D15).
- `attempts.jsonl`, `analysis_r2a.json` and `analysis.json`, which are already in the paper repository under
  `agent-evals/mech/results_r2_confirm/`. The trunk index here covers the same 103 trunk attempts.

## Running the verifier

```
python3 verify_r2a.py
```

The verifier uses only the Python standard library and reads only the three data files in this folder. It runs
in about one second. For each check it prints PASS or FAIL, the computed value, the paper's value and the line of
`paper/main.tex` that the value comes from. It ends with `OVERALL: PASS` or `OVERALL: FAIL` and exits with 1 on
any failure.

It covers:

- the primary table, per arm and per model;
- H1 to H3: discordant pairs, exact McNemar p, Holm-adjusted p, paired differences and bootstrap intervals;
- per-model contrasts, and the arms by environment;
- the crash and its sensitivity analyses;
- the joint endpoint (0/49/60/57, and +Update vs +Diff 10:13, p = 0.68);
- reads against repair;
- no-op, turn-12 and attrition counts;
- the memorisation checks for the counterfactual mirrors.

The bootstrap intervals use 10,000 resamples with the analysis seed. They depend on the order of trunks and on
Python's `random` module. Both are reproduced as in `r2_analysis.py`, and they matched under Python 3.14.
