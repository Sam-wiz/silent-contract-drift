# Statistics provenance (rc11b)

Every p-value printed in `paper/main.tex` (and the REPORT values it mirrors) can be rebuilt from the scored result files with one command:

    python3 -E -s paper/tools/rebuild_stats.py

It reads the result files only and writes `paper/tools/STATS_REBUILD.txt`, which lists each per-stratum table, the test used, the rebuilt p and the printed p. The final line must read `Mismatches: none`.

Tests (as stated in the Methods paragraph): unpaired comparisons use the two-sided exact conditional test stratified by model and environment (`agent-evals/prose/analysis_stats.exact_stratified`); paired comparisons use the two-sided exact McNemar test. Sign tests per conversation start use the same two-sided binomial formula.

## Values changed in rc11b (old -> new)

| Where | Comparison | Old | New | Reason |
|---|---|---|---|---|
| main.tex §4 (C4) | read-lease vs silent, 29:0 discordant | one-sided McNemar 1.9e-9 | two-sided McNemar 4e-9 | Methods line names two-sided tests |
| main.tex App. (leak) | Sonnet clean 0/6 vs leaked 6/6 | 0.002 | 0.005 | Stratified by environment instead of pooled Fisher |
| main.tex App. (leak ablation) | generic note 12/12 vs neutral 0/12 | 7e-7 | 1e-5 | Stratified by environment instead of pooled Fisher |
| main.tex line 135 | Hook guard vs Control | p unchanged (1e-8) | adds that the test runs over the 6 cells where Hook guard ran (Control 3/21 there; 6/30 pooled) | Counts printed next to p came from a wider pool |
| main.tex §judge | Sonnet 5.5 judge | no note | footnote: model id not recorded, version inferred from run dates (Dec 5-10) | Requested by reviewer |
| REPORT §delegable | twins 12/12 vs 1/12 | 1e-5 | 5e-5 | Stratified by model x environment |
| REPORT §delegable | retention 6/6 vs 0/6 | 0.002 | 0.005 | Stratified by model |
| REPORT §leak | Sonnet clean vs withdrawn | 0.002 | 0.005 | as main.tex |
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
| line 317 sign-off | trust_plain vs watch 10:1 | McNemar | 0.012 | 0.012 |
| line 323 review | fresh reviewer vs author 29:0 | McNemar | 4e-9 | 3.7e-9 |
| phase 6 | 27/32 vs 6/32 and churn keys | as in results6 | as printed | match (see STATS_REBUILD.txt block 13) |
| open models | Gemma-12B 0/6 -> 6/6, per start | sign test | as printed | match (block 15) |
| open models | Qwen 8B / 32B 12/12, per start | sign test | as printed | match (block 15) |
| cue timing | after vs before 11:2 | McNemar | 0.022 | 0.022 |
| cue timing | named vs generic 4:0 | McNemar | 0.125 | 0.125 |
| cue timing | early cue vs silence 9:0 per trunk | McNemar | 0.004 | 0.0039 |
| line 166 | upstream 12/12 vs 6/36 | stratified | 2e-6 | 2.1e-6 |
| line 168 | wz_pbkdf2 + bottle_hsts timely 8/8 vs 3/24 | stratified | 9e-5 | 9.2e-5 |
| line 433 | twins 12/12 vs 1/12 | stratified | 5e-5 | 5e-5 |
| line 434 | Bottle 12/12 vs 5/12 | stratified | 0.0025 | 0.0025 |
| line 436/709 | Antigravity 14/21 vs Claude Code 6/21 | stratified | 0.0025 | 0.0025 |
| line 711 | Antigravity vs Claude Code + restart 7/21 | stratified | 0.026 | 0.026 |
| line 581 | timely by arm | stratified, Holm | as printed | match |
| line 670 | Holm family | stratified, Holm | <=0.0011; 1e-13 | match |

Earlier rc11 corrections are listed in `STATS_PROVENANCE_rc11.txt`.
