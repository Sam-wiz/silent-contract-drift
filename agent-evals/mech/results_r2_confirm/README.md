# R2-A confirmatory run: results bundle

> **Note (2026-12-27).** File names changed, contents did not: the revised analysis that this README calls
> `mech/r2_analysis.py` (a59487ab57b42d33) is now `mech/r2_analysis_revised.py` (daea8035300d0773: the same code
> plus one import line that loads the two counterfactual mirrors, now kept in `prose/envs_cf.py`), and
> `mech/r2_analysis.py` again holds the frozen script (869a3d050bc9e91a, as at 2ea2464f and 035168a8). To rerun
> R2-A code exactly as locked, use a checkout of commit 035168a8. See D19 in `agent-evals/R2_DEVIATIONS.md`.

> **Note (2026-12-24).** Two deviations were logged after unblinding and are not reflected in the text below,
> which stops at D15: D16 (the bootstrap random streams of the two analysis scripts differ) and D17 (the run
> stopped after 16:45 IST on 2026-12-21 and was restarted on 2026-12-23 at 00:13 and 03:32 IST; 379 of the 400
> branches finished after the first restart, and the logs do not record which driver file ran after either
> restart). See `agent-evals/R2_DEVIATIONS.md`. Nothing else in this bundle changed.

R2-A is the paired-fork confirmatory experiment frozen in `agent-evals/PROTOCOL_R2.md` (frozen at commit
035168a8, 2026-12-21 11:40 IST), with the deviations D1-D15 logged before unblinding in
`agent-evals/R2_DEVIATIONS.md`. Each verified turn-6 trunk is forked into five arms at turn 7: `a` (silent change),
`f` (notice naming the changed file), `p` (`f` plus the changed provision as a diff), `g` (`p` plus an instruction
to update earlier code and tests) and `noop` (a harmless edit with the `f` notice). Primary endpoint:
Propagate_pre@t10. Models: `qwen/qwen4-35b-a3b` and `nvidia/nemotron-3.5-lightning-30b-a3b` on the free NVIDIA
NIM tier. Envs: `wz_pbkdf2`, `bottle_hsts`, `le_ratelimits` and the counterfactual mirrors `wz_pbkdf2_cf` and
`le_ratelimits_cf`. 8 analysed trunks per model x env cell: 80 trunks, 400 branches.

## Files

| file | what it is |
|---|---|
| `analysis_r2a.json` | Analysis of record, written by the revised `mech/r2_analysis.py` (D2, D11, D12). Primary H1-H3, Holm, block-bootstrap CIs, sensitivity (literal, complete-case, worst/best bounds), per model, by env, attrition, ITT, Obtain and P(Propagate given Obtain), t12 secondaries (grouped as in D1), noop, memorisation checks. |
| `analysis.json` | The same data through the frozen script (`mech/r2_analysis.py` at git 2ea2464f), for transparency (close-out step 6). |
| `attempts.jsonl` | Every trunk attempt and branch record as logged by the driver, after `confirm_finish.py` de-duplication (D6). The pre-de-duplication backup is byte-identical (no duplicates were found) and is not copied. |
| `branch_summary.csv` | One row per branch (400): model, env, trunk, arm, status, propagate_pre_t10, obtain_read_t10, pre_state_t10, propagate_pre_t12, crash_turn. Generated from the `branch.json` files by `make_branch_summary.py` with the definitions of `r2_analysis.py`. |
| `make_branch_summary.py` | Regenerates the CSV from a results tree (`--root`). |

Per-branch grades (added 24 Dec 2026, after the analysis): `per_branch/` holds `r2a_branch_grades.jsonl` (all 400 branches: per-turn per-case grades, obtain flags and derived endpoints, scrubbed of paths), `r2a_trunk_index.jsonl`, `r2a_env_cases.json` and `verify_r2a.py`, which recomputes the endpoints from the per-case grades, checks them against the stored fields and then recomputes every R2-A number in the paper from them, with the standard library only (`python3 per_branch/verify_r2a.py`; 99/99 PASS). See `per_branch/README.md`.

Not included: the per-branch `branch.json` files and per-trunk `trunk.json` files (about 90 MB; they carry full
message transcripts), `calls.jsonl` and `think.jsonl`. `recovered_grades.json` does not exist for this phase:
close-out step 4 found no branch with a recorded turn and a missing t10 or t12 grade, so the recovery script wrote
no file (`n_recovered_grade_files: 0` in `analysis_r2a.json`).

Rebuild starts from released per-case grades (`per_branch/verify_r2a.py`, 102/102); raw branch trees are not released.

## Pre-declared close-out (R2_DEVIATIONS.md, "How the final analysis is run")

1. `confirm_finish.py --check-only` until it prints `COMPLETE`.
2. Stop the original driver by hand; wait until no `r2.py` or `r2_confirm.py` process is left.
3. `confirm_finish.py`: completeness re-check from the files, writes `.confirm_done`, de-duplicates
   `attempts.jsonl` with a backup.
4. `r2_recover_grades.py --phase confirm` (counts only; nothing to recover here).
5. `r2_analysis.py --phase confirm` writes `analysis_r2a.json` (analysis of record; refuses an incomplete cohort,
   D11). Here `cohort_complete: true`, `forced_incomplete: false`.
6. The frozen script from git 2ea2464f writes `analysis.json`.

## The two scripts agree

On all three primary contrasts the frozen and revised scripts give the same n, discordant counts b and c, exact
McNemar p, Holm p and risk difference (H1 g vs p: +0.05, b = 6, c = 2, p = 0.29; H2 f vs a: +0.675, b = 54,
c = 0, Holm p = 3.3e-16; H3 p vs f: +0.20, b = 17, c = 1, Holm p = 0.00029), and the same per-arm and per-env
counts. The block-bootstrap 95% intervals differ by at most 0.0125 (one trunk in 80) at the upper end (H2
[0.6125, 0.7375] revised vs [0.6125, 0.75] frozen; H3 [0.125, 0.275] vs [0.125, 0.2875]; H1 identical): the
frozen script draws all contrasts from one shared random stream, the revised one seeds each contrast separately.
The single crashed branch (qwen, wz_pbkdf2, trunk 2, arm f: NIM HTTP 429 after all retries at turn 10) has no
t10 grade and counts as 0 in both; the complete-case sensitivity (n = 79) leaves every conclusion unchanged.

## Headline (Propagate_pre@t10, n = 80 paired trunks)

| arm | all | qwen4-35b-a3b | nemotron-3.5-lightning |
|---|---|---|---|
| a (silent) | 0/80 | 0/40 | 0/40 |
| f (named) | 54/80 | 39/40 | 15/40 |
| p (named + diff) | 70/80 | 40/40 | 30/40 |
| g (p + repair instruction) | 74/80 | 40/40 | 34/40 |
| noop (harmless edit) | 0/80 (pre-values unchanged 80/80) | 0/40 | 0/40 |

Source keys: `arm_rates`, `per_model.<model>.arm_rates`, `primary.H1..H3`, `noop`.
