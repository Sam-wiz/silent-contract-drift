"""Verification of ownership.newcombe_paired (Newcombe 1998 method 10) against published values.

    python3 check_newcombe.py

Not part of the frozen protocol; it does not change the analysis. References:
  - Newcombe RG (1998) Statist. Med. 17:2635-2650, Table III, method 10 rows (e, f, g, h);
    e = both, f = first only, g = second only, h = neither; difference (f - g)/n.
  - ratesci (R) paired_contrasts vignette: moverpairci(c(1,1,7,12), contrast="RD", corc=TRUE,
    type="wilson") -> -0.5069, -0.0256 (MOVER-NW; given there as matching Fagerland et al. 2014).
A second implementation below is written from the paper's text (Wilson roots by bisection,
not the closed form) so the check does not reuse the code under test.
"""
from math import sqrt

from ownership import newcombe_paired

Z = 1.959963984540054

# (e, f, g, h, lower, upper) exactly as printed in Newcombe 1998 Table III, method 10.
TABLE_III = [
    (36, 12, 2, 0, 0.0569, 0.3404), (20, 12, 2, 16, 0.0562, 0.3292), (18, 12, 2, 18, 0.0562, 0.3290),
    (36, 14, 0, 0, 0.1528, 0.4167), (35, 14, 0, 1, 0.1461, 0.4175), (18, 14, 0, 18, 0.1441, 0.3963),
    (2, 97, 1, 0, 0.8721, 0.9854), (1, 97, 1, 1, 0.8736, 0.9850), (0, 29, 1, 0, 0.6666, 0.9882),
    (2, 98, 0, 0, 0.9178, 0.9945), (1, 98, 0, 1, 0.9171, 0.9916), (0, 30, 0, 0, 0.8395, 1.0),
    (54, 0, 0, 0, -0.0664, 0.0664), (53, 0, 0, 1, -0.0729, 0.0729), (30, 0, 0, 24, -0.0358, 0.0358),
    (29, 0, 0, 25, -0.0354, 0.0354), (28, 0, 0, 26, -0.0352, 0.0352), (27, 0, 0, 27, -0.0351, 0.0351),
]
# Known print inconsistency: for (1, 97, 1, 1) eh < fg, so method 10 equals method 8 by definition;
# Table III prints method 8 lower = 0.8737 but method 10 lower = 0.8736. Both codes give 0.873672.
PAPER_PRINT_ISSUES = {(1, 97, 1, 1)}
# ratesci order is (both, first only, second only, neither), same as (e, f, g, h).
RATESCI = [(1, 1, 7, 12, -0.5069, -0.0256)]


def wilson_roots(x, n):
    """Roots of |t - x/n| = z sqrt(t(1-t)/n) on [0, 1], by bisection."""
    p = x / n
    f = lambda t: (t - p) ** 2 - Z * Z * t * (1 - t) / n  # noqa: E731

    # f >= 0 at 0 and 1, f <= 0 at p; bisect each side keeping the sign pattern.
    def lower(a, b):  # f(a) >= 0 >= f(b)
        for _ in range(200):
            m = (a + b) / 2
            a, b = (m, b) if f(m) > 0 else (a, m)
        return (a + b) / 2

    def upper(a, b):  # f(a) <= 0 <= f(b)
        for _ in range(200):
            m = (a + b) / 2
            a, b = (m, b) if f(m) < 0 else (a, m)
        return (a + b) / 2
    return lower(0.0, p), upper(p, 1.0)


def method10(e, f, g, h):
    n = e + f + g + h
    p1, p2 = (e + f) / n, (e + g) / n
    l1, u1 = wilson_roots(e + f, n)
    l2, u2 = wilson_roots(e + g, n)
    num = e * h - f * g
    if e * h > f * g:
        num = max(e * h - f * g - n / 2, 0)
    den = (e + f) * (g + h) * (e + g) * (f + h)
    phi = num / sqrt(den) if den else 0.0
    dl1, du1, dl2, du2 = p1 - l1, u1 - p1, p2 - l2, u2 - p2
    lo = (p1 - p2) - sqrt(max(0.0, dl1 ** 2 - 2 * phi * dl1 * du2 + du2 ** 2))
    hi = (p1 - p2) + sqrt(max(0.0, du1 ** 2 - 2 * phi * du1 * dl2 + dl2 ** 2))
    return lo, hi


def main():
    worst = 0.0
    print(f"{'table':>18}  {'published':>18}  {'ownership.py':>18}  {'independent':>18}")
    for src, rows in (("Newcombe T.III", TABLE_III), ("ratesci", RATESCI)):
        for e, f, g, h, plo, phi_ in rows:
            _, lo, hi = newcombe_paired(e, f, g, h)
            ilo, ihi = method10(e, f, g, h)
            err = max(abs(lo - plo), abs(hi - phi_), abs(ilo - plo), abs(ihi - phi_))
            note = "ok" if err <= 6e-5 else ("paper print (=method 8 0.8737)" if (e, f, g, h) in PAPER_PRINT_ISSUES and err <= 1.5e-4 else "MISMATCH")
            if note != "paper print (=method 8 0.8737)":
                worst = max(worst, err)
            print(f"{str((e, f, g, h)):>18}  {plo:8.4f},{phi_:8.4f}  {lo:8.4f},{hi:8.4f}  {ilo:8.4f},{ihi:8.4f}"
                  f"  {note}  [{src}]")
    print(f"max |difference| vs published, excluding the noted print issue = {worst:.2e} (published values are 4 d.p.; tolerance 6e-5)")
    assert worst <= 6e-5, "implementation disagrees with published values"
    print("check passed")


if __name__ == "__main__":
    main()
