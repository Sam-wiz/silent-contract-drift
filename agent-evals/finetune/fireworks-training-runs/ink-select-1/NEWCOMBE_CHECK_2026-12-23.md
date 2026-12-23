# Newcombe method-10 cross-check (2026-12-23)

Verification note, not an amendment. `OWNERSHIP_PROTOCOL.md` (e2735720) and `selective/ownership.py` (bdf66dad) are unchanged; both hashes re-verified after the check.

**What was checked.** `ownership.newcombe_paired(a, b, c, d)`, the paired 95% CI used for the primary own-vs-attr analysis, against:

1. Newcombe RG (1998), *Statist. Med.* 17:2635–2650, Table III, method 10: all 18 published (e, f, g, h) tables.
2. The R package ratesci, `paired_contrasts` vignette: `moverpairci(c(1,1,7,12), contrast="RD", corc=TRUE, type="wilson")` gives −0.5069, −0.0256 (MOVER-NW, which is Newcombe's Wilson interval with his correlation correction).

`selective/check_newcombe.py` also contains a second implementation written from the paper's text. It finds the Wilson roots by bisection rather than the closed form, so the check doesn't reuse the code under test. Run with `python3 check_newcombe.py`.

**Result.**
- 18 of 19 tables: both implementations match the published limits to 4 decimals (max difference 4.9e-5).
- (1, 97, 1, 1): both give a lower limit of 0.87367, but Table III prints 0.8736 for method 10. Here eh < fg, so the phi correction doesn't apply and method 10 must equal method 8, which the same table prints as 0.8737. This is a print inconsistency in the paper, not a code error.

Selected rows (published | ownership.py | independent):

| table (e, f, g, h) | published | ownership.py | independent |
|---|---|---|---|
| (36, 12, 2, 0) | 0.0569, 0.3404 | 0.0569, 0.3404 | 0.0569, 0.3404 |
| (35, 14, 0, 1) | 0.1461, 0.4175 | 0.1461, 0.4175 | 0.1461, 0.4175 |
| (53, 0, 0, 1) | −0.0729, 0.0729 | −0.0729, 0.0729 | −0.0729, 0.0729 |
| (1, 1, 7, 12) ratesci | −0.5069, −0.0256 | −0.5069, −0.0256 | −0.5069, −0.0256 |

These four rows exercise the phi correction (35, 14, 0, 1 and 53, 0, 0, 1), a zero discordant cell, and an uncorrected negative phi. The full output prints all 19 rows.

**Conclusion.** No code fix needed. The protocol is unchanged.
