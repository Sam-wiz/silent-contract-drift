# Pointer-head replication on Qwen3-32B: protocol

Written 2026-12-17, before any Qwen3-32B patching result. One connectivity probe ("Hello") had been run. Script: `route_any.py`.

**Question.** Does a small set of attention heads carry the file named in the change notice into the read decision, as in Qwen3-8B (REPORT §18.6)?

**Setup.** Same histories, forced `read_file` prefix and metric as the 8B study. LD = logit(contract's first path token) − logit(edited file's first path token). Last position only.

**Histories.** The 16 billing and 13 retention histories used for the 8B. The first two billing histories are for selection. The other 14 billing and all 13 retention histories are held out.

**Gate.** On the two selection histories, LD(g) > 0 > LD(e). If not, stop and report that the behaviour differs. Held-out histories that fail this check are counted and reported; recovered fractions use only those with LD(g) > LD(e).

**Selection (two histories only).**
1. Patch each layer's attention output g → e, all 64 layers. Residual stream every 4th layer, for description only.
2. Keep the layers with absolute mean recovery of at least 5%, at most 8, largest first.
3. Patch every head in those layers. `top10` and `top20` are the heads with the largest mean recovery. `attn` is the whole attention output at the kept layers with positive recovery.
4. `rand10` is 10 heads drawn with seed 0 from the same layers, excluding top20.
The choice is written to `results/route-q32-selection.json` and not changed afterwards.

**Held-out tests.**
- Sufficiency: patch each set g → e. Report recovered fraction and flips to the contract.
- Necessity: patch each set e → g. Report lost fraction and flips to the edited file.
- Pointer: patch top10 from g and from n (README named) into e. Metric: logit(contract) − logit(README).

**What counts as replication** (each environment separately).
- Pointer: from g moves up and from n moves down, both in at least 80% of histories.
- Specificity: top10 recovers more than rand10 in at least 80% of histories.
- Both hold: replicated. One holds: partial. Neither: not replicated.
Flip counts and fractions are reported whatever they are. MLP outputs are not swept.

## Amendment 1 (2026-12-17, before the layer sweep and any head selection)

- **Packed forwards.** Batches of 4 ran out of GPU memory. Every patch is at the last token, so that token is repeated once per patch in one prompt. Each copy keeps the original position id and attends only to the shared history and itself. `route_any.py check` on the first history: 25 unpatched copies equal the plain run (−7.5); six patched copies match separate runs within 0.25, the bf16 logit step at this size.
- **Precision.** LD is computed in float32 from the final hidden state and the output-matrix rows of the tokens involved (read from the Hub; NDIF returns zeros for the weight itself), not from bf16 logits (steps of 0.125–0.25 against a gap of about 12). Baselines are re-measured the same way.
- Results seen at this point: the eight selection-history baselines (gate passed) and the check's patches at layers 40, 44, 50 and 63 on the first history. The selection rule and criteria are unchanged.

## Amendment 2 (2026-12-17, after the held-out results)

- **Two selection processes overlapped.** A stopped launch had left its child process running, so 832 head rows were written twice, with identical values. Both processes wrote a selection file, 9 seconds apart. They differ only in the tenth head: L58H60 in the first, L54H62 in the second, which is the file on disk. The first ranked heads while some rows were doubled for only one history, which weighted the two histories unevenly. With every row counted once, the rule gives L54H62.
- **The held-out tests used the file on disk.** They started after it was written. Re-running three held-out histories with each candidate reproduces the stored values exactly with L54H62 and not with L58H60 (`route_any.py which`).
- The duplicate rows were removed and loading now keeps one row per key. The report is identical before and after.
