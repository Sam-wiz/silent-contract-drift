# R2 freeze errata (2026-12-27)

R2-A's Appendix B pins verify 22/22 at 035168a8 and 17/22 on this branch. The five differences:

| pinned file | pin (035168a8) | this branch | why |
|---|---|---|---|
| `mech/r2_analysis.py` | 869a3d05 | a59487ab | D2, D2d, D16: revised script committed 2026-12-23 00:47 IST, before unblinding; primary statistics identical under the pinned script (`analysis.json`), CI upper bounds and sensitivity analyses from the revised one (`analysis_r2a.json`) |
| `mech/nim_backend.py` | fe981b4e | 5041e203 | D18 (default client path) |
| `prose/envs.py` | 8bff4bb9 | c2473a1d | held at the C5/C6 lock; R2's mirrors now come from `prose/envs_cf.py` |
| `prose/envs_le.py` | 18873866 | 55841464 | same |
| `prose/envs_realedit.py` | 97052e2c | 30a3c1f1 | same |

`prose/grade.py` matches its pin (67611b89); the revised Codex read helpers live in `prose/grade_reads.py`.
The locked env modules plus `envs_cf.register(ENVS)` reproduce the R2 environment registry exactly (all 17
entries equal by repr to the modules at 035168a8); every R2 helper outside the pin list calls it.

Ordering of the revised analysis script and unblinding: `55a9303f` (2026-12-23 00:47:51 IST) committed
`r2_analysis.py` a59487ab, including the per-contrast bootstrap seeding that D16 describes. The last confirmatory
attempt in `attempts.jsonl` is 2026-12-23 06:11:20 IST and the first results commit is `0c0f5260` (06:22:03 IST).
`r2_analysis.py` has not changed since.

Rebuild starts from released per-case grades (`mech/results_r2_confirm/per_branch/verify_r2a.py`, 102/102); raw
branch trees are not released.

To re-run R2 with byte-identical pinned files, use `git worktree add <dir> 035168a8`.

## `mech/r2_confirm.py` (driver; not an Appendix B pin)

`mech/r2_confirm.py` is not one of the 22 Appendix B pins, so it does not account for the 22 versus 17 gap
above; the five differing files listed there do. Its hash history is in R2_DEVIATIONS D6, D9, D10, D14 and D17.
Per D17, the driver logs do not record which driver file ran after either restart on 23 Dec, and 379 of the 400
branches finished after the first restart, so the driver that ran most of the live phase is unidentified. The
candidates are the driver revisions named in D6, D9 and D10 (at the 00:13 restart the committed driver was
80a35a434da4b3e8, git 95d4318a; the D10 revision 431c57246aacf9b4 was committed at 00:47, before the 03:32
restart). Pranav's branch head carries 431c57246aacf9b4. This branch's only change to the driver is two lines
that register the round-2 counterfactual environments from `prose/envs_cf.py`, because the frozen
`prose/envs.py` no longer defines them; no other line changes.
