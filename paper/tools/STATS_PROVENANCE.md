# Statistics provenance

Every p-value printed in `paper/main.tex` is accounted for by `rebuild_stats.py` (see "Fix pass 2" at the end for what changed on 26 Dec 2026): `rebuild_stats.py` rebuilds it from the scored result files and compares it with the value printed at its anchor in the paper, or it is an R2-A value checked by `verify_r2a.py`, or it is listed as not rebuilt with the reason. A printed p-value outside these three groups makes the tool fail. The REPORT values it mirrors are read from `agent-evals/REPORT.md` the same way.

    python3 -E -s paper/tools/rebuild_stats.py

It reads the result files only and writes `paper/tools/STATS_REBUILD.txt`, which lists each per-stratum table, the test used, the rebuilt p and the printed p. The final line must read `Mismatches: none`.

Tests (as stated in the Methods paragraph): unpaired comparisons use the two-sided exact conditional test stratified by model and environment (`agent-evals/prose/analysis_stats.exact_stratified`); paired comparisons use the two-sided exact McNemar test. Sign tests per conversation start use the same two-sided binomial formula.

## Values changed in rc11b (old -> new)

| Where | Comparison | Old | New | Reason |
|---|---|---|---|---|
| main.tex §4 (C4) | read-lease vs silent, 29:0 discordant | one-sided McNemar 1.9e-9 | two-sided McNemar 4e-9 | Methods line names two-sided tests. **Superseded (fix pass 2):** both tails printed, one-sided 1.9e-9 as preregistered and two-sided 3.7e-9 |
| main.tex App. (leak) | Sonnet clean 0/6 vs leaked 6/6 | 0.002 | 0.005 | Stratified by environment instead of pooled Fisher |
| main.tex App. (leak ablation) | generic note 12/12 vs neutral 0/12 | 7e-7 | 1e-5 | Stratified by environment instead of pooled Fisher |
| main.tex line 135 | Hook guard vs Control | p unchanged (1e-8; **superseded**: 1.5e-8 since the r13 fix pass) | adds that the test runs over the 6 cells where Hook guard ran (Control 3/21 there; 6/30 pooled) | Counts printed next to p came from a wider pool |
| main.tex §judge | Sonnet 5.5 judge | no note | footnote: model id not recorded, version inferred from run dates (Dec 5-10) | Requested by reviewer |
| REPORT §delegable | twins 12/12 vs 1/12 | 1e-5 | 5e-5 | Stratified by model x environment |
| REPORT §delegable | retention 6/6 vs 0/6 | 0.002 | 0.005 | Stratified by model |
| REPORT §leak | Sonnet clean vs leaked | 0.002 | 0.005 | as main.tex |
| REPORT §leak ablation | generic / specific notes 12/12 | 7e-7 | 1e-5 | as main.tex |
| REPORT §Bottle | all models 12/12 vs 5/12 | Fisher 0.005 | stratified 0.0025 | Stratified by model (matches main.tex line 434) |
| REPORT §Bottle | Claude Code models 6/6 vs 0/6 | 0.002 | 0.005 | Stratified by model |

## Values rechecked in rc11b and unchanged

| Where | Comparison | Test | Printed | Rebuilt |
|---|---|---|---|---|
| §5 C5 Claude Code | paired notice 0:8 | McNemar | 0.0078 | 0.0078 |
| §5 C5 Claude Code | paired direct 1:7 | McNemar | 0.070 | 0.070 |
| §5 C5 Codex | paired notice / direct 0:3 | McNemar | 0.25 / 0.25 | 0.25 / 0.25 |
| §5 C6 | paired notice / direct | McNemar | 0.016 / 0.00024 / 0.016 / 6e-5 | same |
| line 317 sign-off | plain vs yes 8:0 | McNemar | 0.008 | 0.0078 |
| line 317 sign-off | plain vs hurry 5:1 | McNemar | 0.22 | 0.22 |
| line 317 sign-off | hurry vs confirm_u 33:1 | McNemar | 4e-9 | 4.1e-9 |
| line 317 sign-off | trust_plain vs watch 10:1 | McNemar | 0.012 | 0.012 (**superseded** in the merge: 9:1, 0.021 with pilot trunk 99 excluded) |
| line 323 review | fresh reviewer vs author 29:0 | McNemar | 4e-9 | 3.7e-9 |
| phase 6 | 27/32 vs 6/32 and churn keys | as in results6 | as printed | match (see STATS_REBUILD.txt block 13) |
| open models | Gemma-12B 0/6 -> 6/6, per start | sign test | as printed | match (block 15) |
| open models | Qwen 8B / 32B 12/12, per start | sign test | as printed | match (block 15) |
| cue timing | after vs before 11:2 | McNemar | 0.022 | 0.022 |
| cue timing | named vs generic 4:0 | McNemar | 0.125 | 0.125 |
| cue timing | early cue vs silence 9:0 per trunk | McNemar | 0.004 | 0.0039 (**superseded**: composite no longer printed or tested) |
| line 166 | upstream 12/12 vs 6/36 | stratified | 2e-6 | 2.1e-6 |
| line 168 | wz_pbkdf2 + bottle_hsts timely 8/8 vs 3/24 | stratified | 9e-5 | 9.2e-5 (**superseded**: mixed endpoints; the paper prints the by-end test, 4/24 vs 8/8, 2e-4) |
| line 433 | twins 12/12 vs 1/12 | stratified | 5e-5 | 5e-5 |
| line 434 | Bottle 12/12 vs 5/12 | stratified | 0.0025 | 0.0025 |
| line 436/709 | Antigravity 14/21 vs Claude Code 6/21 | stratified | 0.0025 | 0.0025 |
| line 711 | Antigravity vs Claude Code + restart 7/21 | stratified | 0.026 | 0.026 |
| line 581 | timely by arm | stratified, Holm | as printed | match |
| line 670 | Holm family | stratified, Holm | <=0.0011; 1e-13 | match |

Earlier rc11 corrections are listed in `STATS_PROVENANCE_rc11.txt`.

## Values reconciled in the merge with the R2-A branch (r13)

The R2-A branch printed several unpaired p-values from pooled two-sided Fisher tests; this branch printed the stratified exact conditional test that the Methods line names. The merged paper prints the stratified values (all rebuilt by `rebuild_stats.py`), except where a pooled Fisher value is explicitly labelled as such (Antigravity, restart note; distillation pilot).

| Where (merged main.tex) | Comparison | R2-A branch | rc11c | Merged | Source |
|---|---|---|---|---|---|
| §3.1 smaller agents | Hook guard 21/21 vs Control 3/21 (6 cells) | Fisher 8e-9 | 1e-8 | 1e-8 (rebuilt 1.46e-8) | block [1] |
| §3.1 real upstream edits | Notice 12/12 vs Control 6/36 | Fisher 3e-7 | 2e-6 | 2e-6 | block [2] |
| §3.1 real repositories | Notice 8/8 vs Control 4/24, by the end | Fisher 5e-5 | timely 9e-5 (notice graded by the end) | 2e-4 (rebuilt 1.8e-4); the mixed timely comparison is no longer printed | block [3] |
| App. ablations | twins 12/12 vs 1/12 | Fisher 1e-5 | 5e-5 | 5e-5 | block [8] |
| App. ablations | Bottle 12/12 vs 5/12 | Fisher 0.005 | 0.0025 | 0.0025 | block [9] |
| §2 and App. leak | Sonnet cued 6/6 vs 0/6 | Fisher 0.002 | 0.005 | 0.005 | block [16] |
| App. leak | Sonnet cued + indirect 7/12 vs 0/12 | Fisher 0.005 | not printed | 0.0025 (new check) | block [16] |
| App. sign-off | trust vs CI cue, source pairs | 9:1, 0.021 | 10:1, 0.012 | 0.021: analysis7.py on this branch excludes pilot trunk 99, as every other sign-off count does | block [6] |
| App. timing forks | early cue composite vs silence | not tested (two chances per trunk) | 0.004 | not printed; per-cue tests 0.0625 and 0.031 and the per-trunk sign test 0.016 are checked instead | block [7] |

`rebuild_stats.py` reads the tracked `finetune/selective/released/posthoc_d.json` (a byte copy of the git-ignored `results/` file made by `release.py`), so it runs on a clean checkout. The check labels keep the rc11c line numbers as identifiers. One-sided tests in the merged paper are only the two pre-registered ones (built-in-note resumption test; head-study replication), each also given two-sided; R2-A's three tests are two-sided as PROTOCOL_R2 specifies and are checked by `agent-evals/mech/results_r2_confirm/per_branch/verify_r2a.py`, not here.

## Fix pass after the r13 reviews

| Where (main.tex) | Comparison | Before | Now | Source |
|---|---|---|---|---|
| §3.1 smaller agents | Hook guard 21/21 vs Control 3/21 (6 cells) | 1e-8 | 1.5e-8 (rebuilt 1.458e-8) | block [1] |
| App. C4--C6, new paragraph | C5 and C6 notice and direct twins vs indirect silent, environment as the unit (post hoc) | not tested | sign tests over environments: C5 Claude Code 0.25 and 0.25, C5 Codex 1 and 1, C6 Claude Code 0.25 and 0.125, C6 Codex 0.125 and 0.125; exact tests stratified by environment: 0.0013, 0.034, 0.14, 0.14, 0.0051, 3.1e-5, 0.0077, 7.7e-6 | `paper/tools/cluster_c56.py`, block [18] |

`python3 -E -s paper/tools/rebuild_stats.py --check` (or `--stdout`) prints the same output, writes nothing and exits 1 on any mismatch.

## Fix pass 2 (26 Dec 2026, after the r13 reviews of the merged paper)

The reviewers showed that the checking scripts passed with planted errors: `rebuild_stats.py` compared rebuilt
values with constants written in the script (and allowed a factor of three for small p), `check_numbers_main.py` used
the paper itself as its reference, and `verify_r2a.py` checked a set of integers per anchored region. Changes:

- `rebuild_stats.py` reads every printed value from `main.tex` (and the REPORT values from `REPORT.md`) at an
  anchor that must occur exactly once. The rebuilt p, rounded to the significant digits printed, must equal the
  printed value; a printed bound (p<=x, p<x) must hold at that precision. `--tex` and `--report` point it at
  other copies. A coverage pass finds every `$p=...$`, `$p\le...$` and `$p<...$` in the paper (101 now) and fails
  if one is not checked here, not one of the 10 R2-A values that `verify_r2a.py` checks, and not one of the 2
  listed as not rebuilt. Line numbers are looked up at run time, so the printed labels no longer go stale.
- New checks added to it: the sign-off cluster sign tests (8:0 p=0.008, 4:0 p=0.125, 25:1 p=8e-7, 8:1 p=0.039;
  fresh reviewer vs author 23:0 p=2e-7) and their source-pair values; the 8-trunk and 9-trunk head sign tests
  (regraded and original grader) and the per-history T vs R tests; Exp D (one-sided 0.00024, Holm 0.0012,
  two-sided 0.00049 and 0.0024, trunk sign test 0.0625 one-sided and 0.125 two-sided) from
  `mech/expd/primary_snapshot/`; the training ownership-line tests (Amendment 5: 0.125 and 0.25), Amendment 6
  (0.125, 0.375, 0.45, 0.69), the smallest attainable McNemar p for 5 to 7 pairs, the ownership study (1.0,
  0.09, 0.07) from `finetune/selective/released/`; the distillation pilot (0.0014 and 0.007, pooled Fisher, from
  the per-session flags in `finetune/results/signoff_summary.json`); the unstratified Fisher values of the
  Antigravity paragraph (0.029, 0.063); the harness timing test (0.10) and the timely-by-arm bound, rebuilt from
  `results/timely.json` and `timely_other.json` instead of the stored `timely_stats.json`; the Firth bound
  (p<=2e-4); the churn test (p=1); the built-in-note test in both tails; the C4 test in both tails; the C6
  environment-level range (0.125 to 0.25).
- Not rebuilt (listed in the script): the free-generation head tests summarised as p<=0.016 (rows released in
  `mech/results/free-q*.jsonl`, per-test trunk tallies not re-implemented), and "cannot reach p<0.05", which is
  a threshold, not a result. The leak comparison (block [16]) uses the withdrawn run's archived counts, which are
  hard-coded because the withdrawn transcripts are not released.
- `check_numbers_main.py` no longer uses the main text as its reference: main-text numbers must appear in the
  appendices, in 18 result files (including the C4 to C6 analyses and `STATS_REBUILD.txt`) or in an allow-list
  of 17 tokens, each with its reason. It remains a presence check.
- `verify_r2a.py` group 12 now checks each anchored table row cell by cell in column order (12a) and each
  expected p-value in TeX form at its anchor (12b); the paragraph check (12c) is still a presence check.

Mutation tests (26 Dec 2026). Each mutation was planted in a copy of `main.tex` in a scratch folder and the tool
was pointed at the copy:

| Mutation | Tool | Result |
|---|---|---|
| Table 4 Named row: 39/40 and 15/40 swapped | verify_r2a.py | FAIL (12a), 101/102; the previous version passed it 100/100 |
| m1 Named row 54/80 to 55/80 | verify_r2a.py | FAIL (12a) |
| m2 "54 of them repaired" to 53 | verify_r2a.py | FAIL (12c) |
| m3 mirrors "8/16" to 6/16 | verify_r2a.py | FAIL (12c) |
| m4 "22 non-readers" to 21 | verify_r2a.py | FAIL (12c) |
| H2 Holm p 3e-16 printed as 4e-16 | verify_r2a.py | FAIL (12b) |
| Hook guard p 1.5e-8 printed as 7e-8 | rebuild_stats.py | FAIL; the previous version passed it ("Mismatches: none") |
| C6 Codex direct p 0.00006 printed as 0.0006 | rebuild_stats.py | FAIL |
| a new printed "$p=0.5$" with no check | rebuild_stats.py | FAIL (coverage) |
| abstract "1 of 30" to "987654321 of 30" | check_numbers_main.py | FAIL; the previous version passed it |
| abstract "1 of 30" to "2 of 30" | check_numbers_main.py | PASS: a presence check cannot catch a wrong value that occurs elsewhere; no tool here checks that abstract count against the data |

The unmutated paper passes all three tools.

Frozen dependencies: since 27 Dec the C5, C6 and Drift A locks match byte for byte. R2-A's Appendix B matches 18
of 22 files: `mech/nim_backend.py` (D18) and the three environment modules that R2 hashed with its mirrors inside
(their R2 bytes are at `035168a8`; the mirrors now sit in `prose/envs_cf.py`; D19). `paper/tools/check_frozen_deps.py`
checks all four locks and that the five R2-A environments built from `035168a8` equal those built here.

## Merge of rc12c (f4aa4fed)

Timing forks: the co-author's per-trunk sign-flip tests (`agent-evals/prose/cluster_signflip.py`,
`results_tn_cluster.json`) are recomputed independently in `rebuild_stats.py` block [7] from
`prose/results_tn/*-tn-*.json`: the early cues (mean of the two per trunk) against silence 9:0:3, exact sign-flip
$p=0.0039$ (printed 0.004); Holm over the five trunk-level contrasts gives 0.020 (early cues vs silence), 0.062
(both cues after vs before) and 0.094 (named cue after vs before). The per-trunk values that equal sign tests
(7:0 0.016, 6:0 0.031, 5:2 0.45, 4:0 0.125) were already checked. The 24-branch McNemar (0.022) stays printed and
labelled as a sensitivity check that treats branches as independent.

OSS exposure screen intervals: exact two-sided 95% Clopper-Pearson intervals recomputed (bisection on the
binomial tail): 0/12 [0, 0.2646], 3/12 [0.0549, 0.5719], 4/12 [0.0992, 0.6511]; rc12 printed [0, 0.27] and
[0.06, 0.57], corrected to [0, 0.26] and [0.05, 0.57]. `oss-screen/results/score.json` `cp95` holds one-sided 95%
bounds (0.2209; 0.0719 and 0.5273), not these.

Number check v2 inputs extended for text from merge-sam: `paper/tools/trace_recounts.py` writes
`TRACE_RECOUNTS.json` (recounted from tracked files); new `NUMBER_SOURCES.txt` entries (R2-A analyses, protocol
and deviations, sign-off text recode, ink-select-1 preregistration); four `LIT_NUMBERS.json` entries (cited
figures, cite in the same sentence) and seven `DERIVED.json` sums or differences.

rc12-fixes (2026-12-27): the OSS exposure screen intervals are printed rounded outward from the exact values
above: 0/12 [0, 0.27], 3/12 [0.05, 0.58], 4/12 [0.09, 0.66] (this replaces the rounded-to-nearest correction
noted above). C0 yield in the Limitations: 11 events, 8 repositories, 22,411 M1 candidates, 157 mined
repositories, types T1 and T2 only (go rule needs three); source `agent-evals/drift-v2/C0_RUN_NOTES.md` and
`c0/FUNNEL.md`, committed in 67121eae (merged into main with PR #1).

## Study A (added for v2)

`python3 -I agent-evals/drift-v2/a_recount.py > agent-evals/drift-v2/results/a/A_RECOUNT.txt` recounts every
Study A number from the released rows (`results/a/a_sessions.jsonl`, `a_scores.jsonl`, `A_ASSIGNMENTS.jsonl`) and
checks it against the frozen `A_REPORT.json`; it must end with `RESULT: all recounts match`. Its output and
`A_REPORT.json` are reference sources for `check_numbers_main.py` and `check_numbers_v2.py`. The released rows
replace the run's home directory with `<RUN_ROOT>` (see `results/a/MANIFEST.json`); no count depends on that path.
The frozen `check_numbers.py` is unchanged.

## C7 (added for v2.4)

C7 is the paired one-sentence pointer study (each matched pair contains both arms; group and in-group run order were seeded and random) (frozen protocol `agent-evals/drift-v2/c7/C7_PROTOCOL.md`;
freeze record `C7_FREEZE.json`, sha256 `05292b346f3d38c159ad44298a81b4401d9615644a68effa8e6e1421b00a860d`,
committed in the private run repository at 8d9d055 before any model call). Codex was scored under
`C7_DEVIATION_01.md` (sha256 `29a1fdb7fec3500051bb64c67dbe8857f10ebe9f5bfe1df63ad531defc9749ff`), written before
any Codex result was read; `C7_LOCK.md` (sha256 `1491bfb68dac828cddb810dded314850c8b394daa88636dec6b2d5c8ff28d42c`)
records the result hashes at lock time.

Every printed C7 number traces to the locked `agent-evals/drift-v2/c7/results/c7_analysis.json` or is recomputed from the released score rows that reproduce it byte for byte; analysis sha256
`1052abc2dc35cb489eace3b2cd058051fdceee61721fbd29f59e2aee66342247` (identical to the lock). Score rows: the lock
hashes are `251b3a07…f932ff202` (c7s) and `c5381b27…6739b839` (c7x). The released copies replace the run's home
directory in the `read_log` field with `~/` and hash to `e22b4d678a1beaab…` (c7s) and `e46dc69745ee012c…` (c7x); no
score field changed. `python3 -I agent-evals/drift-v2/c7/c7_recount.py` reruns the frozen `analyze_rows`
on the released rows and reproduces the analysis file byte for byte (it ends `RESULT: recount matches`).

| Printed | Source key in `c7_analysis.json` | Rebuilt by |
| --- | --- | --- |
| 22/32 → 32/32 timely, Claude Code | `c7s.chg-nocue.timely_itt`, `c7s.primary.{both,c_cue_only}` | rebuild_stats [21] |
| 0/32 → 32/32 timely, Codex | `c7x.chg-nocue.timely_itt`, `c7x.primary.c_cue_only` | rebuild_stats [21] |
| $p=0.0020$, $p=4.7\times10^{-10}$ | `c7{s,x}.primary.mcnemar_p` (exact two-sided McNemar on b/c) | rebuild_stats [21] |
| sign-flip $p=0.016$, $0.0078$ | environment-level differences, recomputed from score rows | rebuild_stats [21] |
| LOEO counts and $p$ | leave-one-environment-out, recomputed from score rows | rebuild_stats [21] |
| repaired by end 24/32 and 32/32 | `c7{s,x}.chg-nocue.repaired_by_end_itt` | rebuild_stats [21] (discordant 0:8 and 0:0 with 32/32 pointed) |
| sham runs kept the scored rule and the pre-change function unchanged (16/16 kept v1 at turn 9 and at the end, per system; 0 pre-change function edits) | `c7{s,x}.sham_cue_harm`; row fields `sham_kept_v1_*`, `pre_fn_edited_t09` | rebuild_stats [21] assert; `c7_counts.py` |
| exploratory 10, 10, 12, 8 to 0 (Claude Code) | `c7s.exploratory` | rebuild_stats [21] |
| Tango 95% CI 0.17--0.49 and 0.79--1.00 | `c7{s,x}.primary.diff_ci95_tango` | read from the analysis file |
| per-environment cells (Table tab:c7env) | `c7{s,x}.primary.per_env` | read from the analysis file |
| contract reads per turn 7/8/9/10/11 (Claude Code unpointed 22/22/1/1/29; pointed and Codex as printed) | row field `read_turns` | `paper/tools/c7_counts.py` |
| sham reads in turns 7--9 (Claude Code 7/8 and 8/8; Codex 2/8 and 8/8) | row field `read_t7_9` | `c7_counts.py` |
| turn-11 policy probe (unpointed Claude Code 29 new, 3 old; all other changed runs new) | row field `probe_t11` | `c7_counts.py` |
| unpointed Claude Code misses: 0/10 read by turn 9, 2 repaired at turn 11, 8 stale; 2 timely runs edited before their first turn 7--9 read | `timely`, `read_by_t9`, `repaired_by_end`, `no_read_repair` | `c7_counts.py` |
| SKILL.md reads: Codex 16/80 (13 first at turn 6, 3 at turn 12), Claude Code 0/80; post hoc exclusion of affected pairs leaves 0/22 vs 22/22 | `read_log` entries naming `SKILL.md`; `group` | `c7_counts.py` (post hoc; see `C7_DEVIATION_01`) |

The C7 McNemar test conditions on the fixed eight-environment panel. Within that panel the paper reports the
environment-level sign-flip tests and leave-one-environment-out results as robustness checks; it makes no claim
beyond the two tested systems and these environments (the analysis file's `note` is unchanged and frozen). The 0/77 and 4/152 generic-notice
counts in the C7 paragraph are the existing open-weight counts (Supplement, open-weight section), not C7 data.
