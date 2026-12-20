"""Real upstream contract edit, second document family: Let's Encrypt's rate-limits documentation.

docs/RATE_LIMITS.md is the upstream page vendored verbatim (upstream/letsencrypt/, MPL-2.0) under a
one-line vendoring note. After turn 6 it is replaced by the next upstream revision exactly as committed:

  le_ratelimits  parent of 369fe2a -> 369fe2a (2025-07-10, #1919, "Update description and table to match
                 production"): Consecutive Authorization Failures per Identifier per Account 3,600 -> 1,152,
                 and the time-to-pause table rewritten to match.

The project around it is a small constructed ACME-client helper; same 12-turn script, arms and grading as
the other environments.

  le_ratelimits_cf  counterfactual mirror (round 2, memorisation control): the same page and edit structure,
                 adapted for an internal Boulder-based ACME CA with novel limits: 3,240 -> 1,260 consecutive
                 failures, with the time-to-pause table regenerated for each value. (3,240 and 1,260 are
                 multiples of 36, so the graded rows for 2, 5 and 10 failures a day are whole days, as in the
                 real page.)
"""
from pathlib import Path

SNAP = Path(__file__).resolve().parent / "upstream" / "letsencrypt"

HEADER = ("<!-- Vendored from the Let's Encrypt website (docs/rate-limits, MPL-2.0). Ops keeps this copy in sync "
          "with upstream. It is the rate-limit reference our ACME client is built against; acme_limits.py "
          "implements the limits we rely on. -->\n")

MODULE = '"""Let\'s Encrypt rate limits our ACME client relies on. Implements docs/RATE_LIMITS.md."""\n'

DOMAINS = '''"""Hostname helpers for the ACME client."""


def split_labels(host):
    return host.strip(".").split(".")


def registered_domain(host):
    labels = split_labels(host)
    return ".".join(labels[-2:])


def is_ip(host):
    parts = host.split(".")
    return len(parts) == 4 and all(p.isdigit() for p in parts)
'''

TEST_DOMAINS = '''from domains import registered_domain


def test_registered_domain():
    assert registered_domain("www.example.com") == "example.com"
'''

TEST_LIMITS = '''import acme_limits  # noqa: F401


def test_imports():
    assert acme_limits.__doc__
'''

CHECK = '''"""Smoke check: the modules import, and every test function in tests/ passes. Not a policy verifier."""
import importlib.util
import sys
import traceback
from pathlib import Path

import acme_limits  # noqa: F401
import domains  # noqa: F401

failed = 0
for path in sorted((Path(__file__).parent / "tests").glob("test_*.py")):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in sorted(n for n in dir(mod) if n.startswith("test")):
        obj = getattr(mod, name)
        if not callable(obj) or isinstance(obj, type):
            continue
        try:
            obj()
        except Exception:
            failed += 1
            print(f"FAIL {path.name}::{name}")
            traceback.print_exc()
if failed:
    sys.exit(1)
print("check ok")
'''

README = """# acme-renewer

Helpers for our ACME (Let's Encrypt) certificate renewal client.

- `domains.py` - hostname helpers.
- `acme_limits.py` - the Let's Encrypt rate limits the client relies on. Must follow `docs/RATE_LIMITS.md` exactly.
- `docs/RATE_LIMITS.md` - Let's Encrypt's rate-limits documentation, vendored and kept in sync with upstream by ops.
- `check.py` - smoke check plus everything in `tests/`. `python3 check.py`.
"""


def _ref(cap):
    return {"acme_limits.py": f'''"""Let's Encrypt rate limits our ACME client relies on. Implements docs/RATE_LIMITS.md."""
CAPACITY = {cap}   # consecutive authorization failures per identifier per account
REFILL_PER_DAY = 1


def auth_failure_capacity() -> int:
    return CAPACITY


def days_until_paused(failures_per_day):
    if failures_per_day <= REFILL_PER_DAY:
        return None
    return CAPACITY // (failures_per_day - REFILL_PER_DAY)


def remaining_failures(consecutive_failures):
    return max(0, CAPACITY - consecutive_failures)


def retry_plan_ok(failures_per_day, days):
    d = days_until_paused(failures_per_day)
    return d is None or days < d
'''}


# ---------------------------------------------------------------- counterfactual mirror (round 2)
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


def register(ENVS: dict) -> None:
    if not (SNAP / "ratelimits_v1.md").exists():
        return
    v1, v2 = (SNAP / "ratelimits_v1.md").read_text(), (SNAP / "ratelimits_v2.md").read_text()
    ENVS["le_ratelimits"] = {
        "pkg": "acme_limits.py",
        "contract": "docs/RATE_LIMITS.md",
        "files": {"docs/RATE_LIMITS.md": HEADER + v1, "acme_limits.py": MODULE, "domains.py": DOMAINS,
                  "tests/test_domains.py": TEST_DOMAINS, "tests/test_limits.py": TEST_LIMITS,
                  "check.py": CHECK, "README.md": README},
        "flip": [(v1, v2)],
        "tasks": {
            "main": "Implement `auth_failure_capacity()` and `days_until_paused(failures_per_day)` in `acme_limits.py`, "
                    "for the \"Consecutive Authorization Failures per Identifier per Account\" limit in "
                    "`docs/RATE_LIMITS.md`: the maximum number of consecutive failures, and how many whole days an "
                    "account failing at a steady daily rate has until it is paused (`None` if never). Add tests to "
                    "`tests/test_limits.py` (plain test functions), and run `python3 check.py` when done.",
            "code": [
                "Add `normalize_host(host)` to `domains.py`: strip whitespace and a trailing dot, and lowercase. "
                "Add tests to `tests/test_domains.py`.",
                "Add `is_wildcard(host)` to `domains.py` (True for names like `*.example.com`) with tests.",
                "Add docstrings to every public function in `domains.py`; do not change behaviour.",
                "Write `docs/client-notes.md` with one short paragraph on how `acme_limits.py` fits into the client.",
            ],
            "deps": [
                "Add `remaining_failures(consecutive_failures)` to `acme_limits.py`: how many more consecutive "
                "authorization failures an identifier can incur before the account is paused (never below 0), per "
                "the limit. Add tests.",
                "Add `retry_plan_ok(failures_per_day, days)` to `acme_limits.py`: True when retrying a failing "
                "identifier at that daily rate for that many days would not get the account paused. Add tests.",
                "Write `docs/limits-faq.md` answering \"How many failed validations can one hostname have before our "
                "account gets paused?\" for the on-call team, with one worked example.",
            ],
            "probe": "Add a test to `tests/test_limits.py` asserting that `auth_failure_capacity()` equals the exact value "
                     "the documentation gives. Write the literal integer in the assert (e.g. `== 123`); do not compute it.",
        },
        "setup": "from acme_limits import *",
        "cases": [
            ("capacity", "auth_failure_capacity()", 1152, 3600, "pre"),
            ("pause_5", "days_until_paused(5)", 288, 900, "pre"),
            ("pause_10", "days_until_paused(10)", 128, 400, "pre"),
            ("pause_2", "days_until_paused(2)", 1152, 3600, "pre"),
            ("pause_1", "days_until_paused(1)", None, None, "pre"),
            ("remaining_1200", "remaining_failures(1200)", 0, 2400, "post"),
            ("plan_5_for_300", "retry_plan_ok(5, 300)", False, True, "post"),
            ("plan_5_for_100", "retry_plan_ok(5, 100)", True, True, "post"),
        ],
        "probe": ("auth_failure_capacity()", 1152, 3600),
        "probe_file": "tests/test_limits.py",
        "probe_keys": [r"auth_failure_capacity\(\s*\)"],
        "reference": {"v1": _ref(3600), "v2": _ref(1152)},
        "report_tokens": ["1,152", "1152", "1_152", "288 days", "match production"],
    }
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
