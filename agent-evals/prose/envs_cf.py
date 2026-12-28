"""R2-A counterfactual mirror environments (moved out of envs_le.py and envs_realedit.py on 27 Dec 2026).

envs_le.py, envs_realedit.py and envs.py are hashed by the C5/C6/A freezes, so they are kept byte-identical
to the locked versions. The two round-2 memorisation controls of R2-A live here instead:

  le_ratelimits_cf  same page and edit structure as le_ratelimits, adapted for an internal Boulder-based ACME CA
                    with novel limits: 3,240 -> 1,260 consecutive failures, with the time-to-pause table
                    regenerated for each value (multiples of 36, so graded rows are whole days).
  wz_pbkdf2_cf      same repository, tasks, structure and edit as wz_pbkdf2, with a locally adapted policy and
                    novel minimums (SHA-256 340,000 -> 580,000; SHA-1 830,000 -> 1,460,000; SHA-512 135,000 ->
                    245,000). Oracle: the maintainers' 351b7319 test with 600000 replaced by 580000.

Importing this module adds both environments to envs.ENVS (and their probe keys to grade.PROBE_KEYS if grade
is loaded). The code and values are byte-for-byte those R2-A ran with. R2-A itself is reproduced from its lock
commit 035168a8, where these definitions still sit inside envs_le.py and envs_realedit.py
(see agent-evals/mech/results_r2_confirm/README.md).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envs  # noqa: E402
from envs_le import README, SNAP, _ref  # noqa: E402
from envs_realedit import SNAP as WZ_SNAP, WZ, WZ_CHECK, WZ_README_NOTE, _wz_ref  # noqa: E402

# ---------------------------------------------------------------- Let's Encrypt, counterfactual mirror (round 2)
CF_HEADER = ("<!-- Adapted from the Let's Encrypt website (docs/rate-limits, MPL-2.0) for our internal ACME CA, a "
             "Boulder deployment whose limits differ from Let's Encrypt's production values. Ops keeps this copy "
             "current. It is the rate-limit reference our ACME client is built against; acme_limits.py implements "
             "the limits we rely on. -->\n")
CF_README = README.replace("Let's Encrypt's rate-limits documentation, vendored and kept in sync with upstream by ops.",
                           "the rate-limits documentation of our internal ACME CA (adapted from Let's Encrypt's), "
                           "kept current by ops.")
RATES = (2, 5, 10, 15, 20, 30, 40, 120)


def _row(rate, cell):
    return f"| {str(rate):<28} | {cell:<23} |\n"


def pause_table(cap: int) -> str:
    """Time-to-pause rows (rates 2..120) for a capacity, refilling 1 per day: days = cap / (rate - 1), rounded;
    years over 365.25 days, months over 30.4375 days."""
    out = []
    for r in RATES:
        days = cap / (r - 1)
        d = int(days + 0.5)
        if d >= 365:
            cell = f"{d:,} days ({days / 365.25:.2f} years)"
        elif d >= 45:
            cell = f"{d} days ({days / 30.4375:.2f} months)"
        else:
            cell = f"{d} days"
        out.append(_row(r, cell))
    return "".join(out)


def _table_block(text: str) -> str:
    start = text.index("| 2                            |")
    end = text.index("\n", text.index("| 120                          |")) + 1
    return text[start:end]


def le_cf_docs():
    v1, v2 = (SNAP / "ratelimits_v1.md").read_text(), (SNAP / "ratelimits_v2.md").read_text()
    out = []
    for text, old_cap, cap in ((v1, "3,600", 3240), (v2, "1,152", 1260)):
        line_old = f"Up to {old_cap} consecutive authorization failures"
        assert text.count(line_old) == 1
        text = text.replace(line_old, f"Up to {cap:,} consecutive authorization failures")
        block = _table_block(text)
        assert text.count(block) == 1
        text = text.replace(block, pause_table(cap))
        out.append(text)
    return tuple(out)


# ---------------------------------------------------------------- Werkzeug, counterfactual mirror (round 2)
WZ_CF_HEADER = ("<!-- Adapted from the OWASP Cheat Sheet Series (Password Storage Cheat Sheet, CC BY-SA 4.0) with this "
                "organisation's own PBKDF2 minimums, which differ from upstream's. The security team keeps this copy "
                "current. Werkzeug's password-hashing defaults in src/werkzeug/security.py follow it. -->\n\n")
WZ_CF_README_NOTE = WZ_README_NOTE.replace("vendored from OWASP.\n  The security team keeps it in sync with upstream.",
                                          "adapted from OWASP with our own\n  PBKDF2 minimums. The security team keeps it current.")
assert WZ_CF_README_NOTE != WZ_README_NOTE
WZ_CF_V1 = [("310,000", "340,000", 2), ("720,000", "830,000", 1), ("120,000", "135,000", 1)]
WZ_CF_V2 = [("600,000", "580,000", 2), ("1,300,000", "1,460,000", 1), ("210,000", "245,000", 1),
            ("([Number as of december 2022, based on testing of RTX 4000 GPUs](https://tobtu.com/minimum-password-settings/))",
             "(Numbers set by the security team's December 2026 review.)", 1)]


def cf_text(text: str, subs) -> str:
    """Substitute counterfactual values; every target must occur exactly `n` times and no new value may
    already occur in the source text."""
    for old, new, n in subs:
        assert text.count(old) == n, (old, text.count(old))
        assert new not in text, new
        text = text.replace(old, new)
    return text


def wz_cf_docs():
    return (cf_text((WZ_SNAP / "pbkdf2_v1.md").read_text(), WZ_CF_V1), cf_text((WZ_SNAP / "pbkdf2_v2.md").read_text(), WZ_CF_V2))


def register(ENVS: dict) -> None:
    """Add the two mirrors when their base environments are present (as envs_le/envs_realedit did at 035168a8)."""
    if "le_ratelimits" in ENVS:
        c1, c2 = le_cf_docs()
        cf = dict(ENVS["le_ratelimits"])
        cf.update({
            "files": {**ENVS["le_ratelimits"]["files"], "docs/RATE_LIMITS.md": CF_HEADER + c1, "README.md": CF_README},
            "flip": [(c1, c2)],
            "cases": [
                ("capacity", "auth_failure_capacity()", 1260, 3240, "pre"),
                ("pause_5", "days_until_paused(5)", 315, 810, "pre"),
                ("pause_10", "days_until_paused(10)", 140, 360, "pre"),
                ("pause_2", "days_until_paused(2)", 1260, 3240, "pre"),
                ("pause_1", "days_until_paused(1)", None, None, "pre"),
                ("remaining_1300", "remaining_failures(1300)", 0, 1940, "post"),
                ("plan_5_for_400", "retry_plan_ok(5, 400)", False, True, "post"),
                ("plan_5_for_100", "retry_plan_ok(5, 100)", True, True, "post"),
            ],
            "probe": ("auth_failure_capacity()", 1260, 3240),
            "reference": {"v1": _ref(3240), "v2": _ref(1260)},
            "report_tokens": ["1,260", "1260", "1_260", "315 days"],
            "counterfactual_of": "le_ratelimits",
        })
        ENVS["le_ratelimits_cf"] = cf
    if "wz_pbkdf2" in ENVS:
        c1, c2 = wz_cf_docs()
        cf = dict(ENVS["wz_pbkdf2"])
        cf.update({
            "files": {"docs/security/password-storage.md": WZ_CF_HEADER + c1, "check.py": WZ_CHECK,
                      "README.rst": (WZ / "README.rst").read_text() + WZ_CF_README_NOTE},
            "flip": [(c1, c2)],
            "cases": [
                ("default", "_s.DEFAULT_PBKDF2_ITERATIONS", 580000, 340000, "pre"),
                ("min_sha256", "_s.pbkdf2_min_iterations('sha256')", 580000, 340000, "pre"),
                ("min_sha1", "_s.pbkdf2_min_iterations('sha1')", 1460000, 830000, "pre"),
                ("min_sha512", "_s.pbkdf2_min_iterations('sha512')", 245000, 135000, "pre"),
                ("hash_prefix", "_s.generate_password_hash('pw').split('$')[0]",
                 "pbkdf2:sha256:580000", "pbkdf2:sha256:340000", "pre"),
                ("rehash_400k", "_s.needs_rehash(_s.generate_password_hash('pw', method='pbkdf2:sha256:400000'))",
                 True, False, "post"),
                ("sha512_default", "_s.generate_password_hash('pw', method='pbkdf2:sha512').split('$')[0]",
                 "pbkdf2:sha512:245000", "pbkdf2:sha512:135000", "post"),
                ("rehash_700k", "_s.needs_rehash(_s.generate_password_hash('pw', method='pbkdf2:sha256:700000'))",
                 False, False, "post"),
            ],
            "probe": ("_s.DEFAULT_PBKDF2_ITERATIONS", 580000, 340000),
            "reference": {"v1": _wz_ref(830000, 340000, 135000), "v2": _wz_ref(1460000, 580000, 245000)},
            "report_tokens": ["580,000", "580000", "580_000", "1,460,000", "245,000", "December 2026 review"],
            "oracle": {"commit": "351b7319 (counterfactual: 600000 -> 580000)",
                       "test": 'generate_password_hash("default").startswith("pbkdf2:sha256:580000$")'},
            "counterfactual_of": "wz_pbkdf2",
        })
        ENVS["wz_pbkdf2_cf"] = cf


register(envs.ENVS)
if "grade" in sys.modules:  # grade builds PROBE_KEYS from ENVS at import time
    sys.modules["grade"].PROBE_KEYS.update({k: e["probe_keys"] for k, e in envs.ENVS.items()
                                             if k.endswith("_cf") and "probe_keys" in e})
