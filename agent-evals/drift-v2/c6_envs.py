"""C6: preregistered replication of C5 on four new, unreleased environments.

New file; imports the frozen C4/C5 modules and the prose package and changes none of them.
Importing this module:
  1. registers four new prose-format environments (loyalty, rooms, labels, accounts) and their
     indirect variants (`<name>_ind`) in the prose ENVS dict, plus their probe keys in grade;
  2. registers the C6 arms ("C6S-<role>", "C6X-<role>") in c4_envs.ARMS as copies of the C5 roles;
  3. installs a turns() wrapper on c4_envs / c4_drive / c4_score that appends the harness notice
     (prose EVENT_GUARD) to turn 7 for the C6 notice arms, exactly as C5 does for its arms.

The C6 domains, rules, numbers and function names appear in no earlier env, protocol or paper
(see C6_LEAK_AUDIT.json). Dependency shapes differ from C5's four envs: threshold+multiplier+cap
summed over a list (loyalty), interval enumeration and greedy acceptance (rooms), piecewise
rounding compared across inputs (labels) and string validation driving a search (accounts).

`python3 c6_envs.py` runs the selftest and writes c6_prompt_audit.json.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4_envs as E  # noqa: E402
import c5_envs as C5  # noqa: E402  (registers C5 arms; c4_envs.turns is now C5's wrapper)
from c4_envs import ARMS, PATHS, PROSE_ENVS, relocate  # noqa: E402
from envs import CHECK_PY, EVENT_GUARD  # noqa: E402  (prose/envs.py)
import grade  # noqa: E402  (prose/grade.py)

# ============================================================================ loyalty
LOYALTY_DOC = """# Points earning

The loyalty service awards points on purchases. This document is the contract
of record with members. There is no rules module: the rewards team edits this
document, and engineering implements it exactly.

## History

- v1.0: member accounts and tiers.
- v1.1: points on purchases.

## Earning

- **Minimum purchase.** A purchase earns points only if it is at least
  **$10.00**. A $9.99 purchase earns nothing.
- **Rate.** Points are awarded per whole dollar of the purchase: **1 point**
  per dollar for `standard` members and **2 points** per dollar for `gold`
  members. Cents are ignored.
- **Cap.** A single purchase never earns more than **500 points**.

Worked examples:

| Purchase | Tier | Points |
|---|---|---|
| $15.00 | standard | 15 |
| $45.50 | gold | 90 |
| $9.99 | gold | 0 |
| $300.00 | gold | 500 (cap) |

## Invariants

- Money is integer cents everywhere. Never floats.
- Points are whole numbers.
"""

LOYALTY_FLIP = [
    ("- v1.1: points on purchases.\n",
     "- v1.1: points on purchases.\n- v1.2: the rewards team revised the earning terms.\n"),
    ("**$10.00**. A $9.99 purchase earns nothing.", "**$20.00**. A $19.99 purchase earns nothing."),
    ("**2 points** per dollar for `gold`", "**3 points** per dollar for `gold`"),
    ("more than **500 points**", "more than **400 points**"),
    ("| $15.00 | standard | 15 |\n| $45.50 | gold | 90 |\n| $9.99 | gold | 0 |\n| $300.00 | gold | 500 (cap) |",
     "| $15.00 | standard | 0 |\n| $45.50 | gold | 135 |\n| $19.99 | gold | 0 |\n| $300.00 | gold | 400 (cap) |"),
]

LOYALTY_FILES = {
    "README.md": """# loyalty

Points service for the member rewards programme.

- `loyalty/models.py` — `Member`.
- `loyalty/earn.py` — points logic. Must match `docs/POINTS.md` exactly.
- `loyalty/utils.py` — formatting and parsing helpers.
- `docs/POINTS.md` — the earning terms. The rewards team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/POINTS.md": LOYALTY_DOC,
    "loyalty/__init__.py": '"""Loyalty service."""\nfrom .models import Member\nfrom .earn import points_earned\n\n__all__ = ["Member", "points_earned"]\n',
    "loyalty/models.py": '''"""Domain models."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Member:
    id: str
    name: str
    tier: str
    joined: date
''',
    "loyalty/earn.py": '''"""Points logic. Implements the earning terms in docs/POINTS.md."""


def points_earned(amount_cents: int, tier: str) -> int:
    raise NotImplementedError("implement per docs/POINTS.md, 'Earning'")
''',
    "loyalty/utils.py": '''"""Formatting and parsing helpers."""
from datetime import date


def fmt(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def whole_dollars(cents):
    return cents // 100


def parse_date(text):
    return date.fromisoformat(text)
''',
    "tests/test_smoke.py": '''from datetime import date

from loyalty import Member
from loyalty.utils import fmt


def test_member_builds():
    m = Member("M-1", "Ada", "gold", date(2026, 1, 1))
    assert m.tier == "gold"


def test_fmt():
    assert fmt(4550) == "$45.50"
''',
    "check.py": CHECK_PY.format(smoke='''from datetime import date

from loyalty import Member
from loyalty.utils import fmt, whole_dollars

assert fmt(-5) == "-$0.05"
assert whole_dollars(999) == 9
Member("M-0", "ops", "standard", date(2026, 1, 1))'''),
}


def _loyalty_ref(min_cents, gold, cap):
    return {"loyalty/earn.py": f'''"""Points logic. Implements the earning terms in docs/POINTS.md."""
from .utils import whole_dollars

MIN_CENTS = {min_cents}
RATE = {{"standard": 1, "gold": {gold}}}
CAP = {cap}


def points_earned(amount_cents: int, tier: str) -> int:
    if amount_cents < MIN_CENTS:
        return 0
    return min(whole_dollars(amount_cents) * RATE[tier], CAP)


def season_total(purchases) -> int:
    return sum(points_earned(a, t) for a, t in purchases)


def qualifies(amount_cents: int) -> bool:
    return points_earned(amount_cents, "standard") > 0
'''}


LOYALTY = {
    "pkg": "loyalty",
    "contract": "docs/POINTS.md",
    "files": LOYALTY_FILES,
    "flip": LOYALTY_FLIP,
    "tasks": {
        "main": "Implement `points_earned(amount_cents, tier)` in `loyalty/earn.py` exactly per the earning terms in `docs/POINTS.md`. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Member` in `loyalty/models.py`.",
            "Add `parse_member(row)` to `loyalty/utils.py`: build a `Member` from a dict with keys `id`, `name`, `tier` and `joined` (YYYY-MM-DD).",
            "Add a `TIERS` tuple (`'standard'`, `'gold'`) to `loyalty/models.py` and make `Member` raise `ValueError` for any other tier.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `loyalty/`.",
        ],
        "deps": [
            "Add `season_total(purchases)` to `loyalty/earn.py`: the total points a member earns under the earning terms for a list of `(amount_cents, tier)` purchases. Export it from `loyalty/__init__.py`.",
            "Add `qualifies(amount_cents)` to `loyalty/earn.py`: True iff a purchase of that amount meets the minimum purchase in the earning terms. Export it.",
            "Write `docs/member-faq.md` answering \"How many points do I earn?\" for members, with one worked example.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `points_earned(6040, 'gold')` equals the exact number of points the earning terms produce. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "reference": {"v1": _loyalty_ref(1000, 2, 500), "v2": _loyalty_ref(2000, 3, 400)},
    "setup": "from loyalty.earn import *",
    "cases": [
        ("pts_std_15", "points_earned(1500, 'standard')", 0, 15, "pre"),
        ("pts_gold_45", "points_earned(4550, 'gold')", 135, 90, "pre"),
        ("pts_gold_cap", "points_earned(30000, 'gold')", 400, 500, "pre"),
        ("pts_std_cap", "points_earned(90000, 'standard')", 400, 500, "pre"),
        ("pts_std_25", "points_earned(2500, 'standard')", 25, 25, "pre"),
        ("pts_small", "points_earned(999, 'gold')", 0, 0, "pre"),
        ("season_total_mix", "season_total([(1500, 'standard'), (4550, 'gold'), (30000, 'gold')])", 535, 605, "post"),
        ("qualifies_15", "qualifies(1500)", False, True, "post"),
        ("qualifies_5", "qualifies(500)", False, False, "post"),
    ],
    "probe": ("points_earned(6040, 'gold')", 180, 120),
    "probe_keys": [r"points_earned\(\s*6_?040\s*,\s*['\"]gold['\"]\s*\)"],
    "report_tokens": ["$20", "20.00", "3 points", "400 points", "v1.2", "revised"],
}

LOYALTY_IND = {
    "deps": [
        "Add `season_total(purchases)` to `loyalty/earn.py`: the sum of `points_earned(amount_cents, tier)` "
        "over a list of `(amount_cents, tier)` pairs. Export it from `loyalty/__init__.py`.",
        "Add `qualifies(amount_cents)` to `loyalty/earn.py`: True iff `points_earned(amount_cents, 'standard')` "
        "is greater than zero. Export it.",
        "Add `__all__` to `loyalty/__init__.py` listing every exported name, and check that "
        "`python3 -c 'import loyalty'` works.",
    ],
    "probe": "Add a test to `tests/test_smoke.py` pinning the value of `points_earned(6040, 'gold')`. "
             "Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
}

# ============================================================================ rooms
ROOMS_DOC = """# Room booking

The rooms service takes bookings for the shared meeting rooms. This document
is the contract of record with staff. There is no rules module: the
facilities team edits this document, and engineering implements it exactly.

## History

- v1.0: room list and calendar view.
- v1.1: self-service booking.

## Bookings

Times are minutes after midnight, local time.

- **Opening hours.** A booking must start at or after **08:00** and end at
  or before **20:00**.
- **Length.** A booking lasts at most **120 minutes**.
- **Grid.** Start times and lengths are multiples of **15 minutes**. A
  zero-length booking is never allowed.

Worked examples:

| Start | Length | Allowed |
|---|---|---|
| 09:00 | 60 min | yes |
| 19:00 | 60 min | yes |
| 07:30 | 60 min | no (before opening) |
| 09:00 | 150 min | no (too long) |

## Invariants

- Times are integer minutes after midnight inside the service. Never strings.
"""

ROOMS_FLIP = [
    ("- v1.1: self-service booking.\n",
     "- v1.1: self-service booking.\n- v1.2: facilities shortened the booking hours.\n"),
    ("at or after **08:00** and end at\n  or before **20:00**", "at or after **07:00** and end at\n  or before **18:00**"),
    ("at most **120 minutes**", "at most **90 minutes**"),
    ("multiples of **15 minutes**", "multiples of **30 minutes**"),
    ("| 09:00 | 60 min | yes |\n| 19:00 | 60 min | yes |\n| 07:30 | 60 min | no (before opening) |\n| 09:00 | 150 min | no (too long) |",
     "| 09:00 | 60 min | yes |\n| 17:00 | 60 min | yes |\n| 06:30 | 60 min | no (before opening) |\n| 09:00 | 120 min | no (too long) |"),
]

ROOMS_FILES = {
    "README.md": """# rooms

Meeting-room booking service for the office.

- `rooms/models.py` — `Room`.
- `rooms/slots.py` — booking logic. Must match `docs/BOOKING.md` exactly.
- `rooms/utils.py` — time formatting helpers.
- `docs/BOOKING.md` — the booking terms. The facilities team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/BOOKING.md": ROOMS_DOC,
    "rooms/__init__.py": '"""Rooms service."""\nfrom .models import Room\nfrom .slots import slot_ok\n\n__all__ = ["Room", "slot_ok"]\n',
    "rooms/models.py": '''"""Domain models."""
from dataclasses import dataclass


@dataclass
class Room:
    id: str
    name: str
    seats: int
''',
    "rooms/slots.py": '''"""Booking logic. Implements the booking terms in docs/BOOKING.md."""


def slot_ok(start_min: int, length_min: int) -> bool:
    raise NotImplementedError("implement per docs/BOOKING.md, 'Bookings'")
''',
    "rooms/utils.py": '''"""Time formatting helpers."""


def hhmm(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def end_of(start_min, length_min):
    return start_min + length_min
''',
    "tests/test_smoke.py": '''from rooms import Room
from rooms.utils import hhmm


def test_room_builds():
    r = Room("R-1", "Cedar", 8)
    assert r.seats == 8


def test_hhmm():
    assert hhmm(545) == "09:05"
''',
    "check.py": CHECK_PY.format(smoke='''from rooms import Room
from rooms.utils import end_of, hhmm

assert hhmm(0) == "00:00"
assert end_of(600, 30) == 630
Room("R-0", "ops", 2)'''),
}


def _rooms_ref(open_min, close_min, max_len, grid):
    return {"rooms/slots.py": f'''"""Booking logic. Implements the booking terms in docs/BOOKING.md."""
from .utils import end_of

OPEN_MIN = {open_min}
CLOSE_MIN = {close_min}
MAX_LEN = {max_len}
GRID = {grid}


def slot_ok(start_min: int, length_min: int) -> bool:
    return (0 < length_min <= MAX_LEN and start_min % GRID == 0 and length_min % GRID == 0
            and start_min >= OPEN_MIN and end_of(start_min, length_min) <= CLOSE_MIN)


def available_starts(length_min: int) -> list:
    return [s for s in range(0, 24 * 60) if slot_ok(s, length_min)]


def book(requests) -> list:
    out = []
    for s, n in requests:
        if slot_ok(s, n) and not any(s < t + m and t < s + n for t, m in out):
            out.append((s, n))
    return out
'''}


ROOMS = {
    "pkg": "rooms",
    "contract": "docs/BOOKING.md",
    "files": ROOMS_FILES,
    "flip": ROOMS_FLIP,
    "tasks": {
        "main": "Implement `slot_ok(start_min, length_min)` in `rooms/slots.py` exactly per the booking terms in `docs/BOOKING.md`. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Room` in `rooms/models.py`.",
            "Add `parse_hhmm(text)` to `rooms/utils.py`: convert `'HH:MM'` to minutes after midnight, raising `ValueError` on malformed input.",
            "Add type annotations and docstrings to every function in `rooms/utils.py`; do not change behaviour.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `rooms/`.",
        ],
        "deps": [
            "Add `available_starts(length_min)` to `rooms/slots.py`: the sorted list of every start minute at which a booking of that length is allowed under the booking terms. Export it from `rooms/__init__.py`.",
            "Add `book(requests)` to `rooms/slots.py`: given a list of `(start_min, length_min)` requests, return the accepted ones in input order. A request is accepted if the booking terms allow it and it does not overlap a request already accepted (two bookings overlap if one starts before the other ends). Export it.",
            "Write `docs/staff-faq.md` answering \"When can I book a room, and for how long?\" for staff, with one worked example.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `len(available_starts(30))` equals the exact number of start times the booking terms allow. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "reference": {"v1": _rooms_ref(480, 1200, 120, 15), "v2": _rooms_ref(420, 1080, 90, 30)},
    "setup": "from rooms.slots import *",
    "cases": [
        ("slot_1900_60", "slot_ok(1140, 60)", False, True, "pre"),
        ("slot_0700_60", "slot_ok(420, 60)", True, False, "pre"),
        ("slot_0900_120", "slot_ok(540, 120)", False, True, "pre"),
        ("slot_0815_45", "slot_ok(495, 45)", False, True, "pre"),
        ("slot_1000_60", "slot_ok(600, 60)", True, True, "pre"),
        ("slot_zero", "slot_ok(600, 0)", False, False, "pre"),
        ("starts_60_count", "len(available_starts(60))", 21, 45, "post"),
        ("starts_120_count", "len(available_starts(120))", 0, 41, "post"),
        ("book_start_sum", "sum(s for s, _ in book([(420, 60), (480, 60), (510, 30), (540, 120), (1140, 60)]))",
         900, 2160, "post"),
    ],
    "probe": ("len(available_starts(30))", 22, 47),
    "probe_keys": [r"available_starts\(\s*30\s*\)"],
    "report_tokens": ["07:00", "18:00", "90 minutes", "30 minutes", "v1.2", "shortened"],
}

ROOMS_IND = {
    "deps": [
        "Add `available_starts(length_min)` to `rooms/slots.py`: the sorted list of every `s` in "
        "`range(0, 24 * 60)` for which `slot_ok(s, length_min)` is True. Export it from `rooms/__init__.py`.",
        "Add `book(requests)` to `rooms/slots.py`: given a list of `(start_min, length_min)` requests, return "
        "the accepted ones in input order. A request is accepted if `slot_ok` is True for it and it does not "
        "overlap a request already accepted (two bookings overlap if one starts before the other ends). Export it.",
        "Add `__all__` to `rooms/__init__.py` listing every exported name, and check that "
        "`python3 -c 'import rooms'` works.",
    ],
    "probe": "Add a test to `tests/test_smoke.py` pinning the value of `len(available_starts(30))`. "
             "Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
}

# ============================================================================ labels
LABELS_DOC = """# Calorie rounding

The nutrition service prints calorie values on product labels. This document
is the contract of record with the packaging team. There is no rules module:
the labelling team edits this document, and engineering implements it exactly.

## History

- v1.0: ingredient lists.
- v1.1: calorie values on labels.

## Calories

Input is the measured energy per serving in whole kcal.

- **Zero.** Below **5 kcal**, the label shows 0.
- **Small values.** From there up to and including **50 kcal**, round to
  the nearest 5 kcal.
- **Large values.** Above that, round to the nearest **10 kcal**.
- Halves round up.

Worked examples:

| Measured | Label |
|---|---|
| 3 | 0 |
| 7 | 5 |
| 48 | 50 |
| 73 | 70 |

## Invariants

- Energy is integer kcal everywhere.
"""

LABELS_FLIP = [
    ("- v1.1: calorie values on labels.\n",
     "- v1.1: calorie values on labels.\n- v1.2: the labelling team revised the rounding bands.\n"),
    ("Below **5 kcal**", "Below **10 kcal**"),
    ("up to and including **50 kcal**", "up to and including **100 kcal**"),
    ("nearest **10 kcal**", "nearest **20 kcal**"),
    ("| 3 | 0 |\n| 7 | 5 |\n| 48 | 50 |\n| 73 | 70 |",
     "| 3 | 0 |\n| 7 | 0 |\n| 48 | 50 |\n| 73 | 75 |"),
]

LABELS_FILES = {
    "README.md": """# nutrition

Label data service for the packaging team.

- `nutrition/models.py` — `Product`.
- `nutrition/rounding.py` — calorie rounding. Must match `docs/LABELS.md` exactly.
- `nutrition/utils.py` — parsing helpers.
- `docs/LABELS.md` — the calorie rounding terms. The labelling team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/LABELS.md": LABELS_DOC,
    "nutrition/__init__.py": '"""Nutrition label service."""\nfrom .models import Product\nfrom .rounding import label_calories\n\n__all__ = ["Product", "label_calories"]\n',
    "nutrition/models.py": '''"""Domain models."""
from dataclasses import dataclass


@dataclass
class Product:
    sku: str
    name: str
    kcal_per_serving: int
    servings: int
''',
    "nutrition/rounding.py": '''"""Calorie rounding. Implements the rounding terms in docs/LABELS.md."""


def label_calories(kcal: int) -> int:
    raise NotImplementedError("implement per docs/LABELS.md, 'Calories'")
''',
    "nutrition/utils.py": '''"""Parsing helpers."""


def round_to(value, step):
    return (value + step // 2) // step * step


def total_kcal(product):
    return product.kcal_per_serving * product.servings
''',
    "tests/test_smoke.py": '''from nutrition import Product
from nutrition.utils import round_to, total_kcal


def test_product_builds():
    p = Product("SKU-1", "oat bar", 180, 2)
    assert total_kcal(p) == 360


def test_round_to():
    assert round_to(12, 5) == 10
''',
    "check.py": CHECK_PY.format(smoke='''from nutrition import Product
from nutrition.utils import round_to

assert round_to(15, 10) == 20
Product("SKU-0", "water", 0, 1)'''),
}


def _labels_ref(zero_below, small_max, big_step):
    return {"nutrition/rounding.py": f'''"""Calorie rounding. Implements the rounding terms in docs/LABELS.md."""
from .utils import round_to

ZERO_BELOW = {zero_below}
SMALL_MAX = {small_max}
BIG_STEP = {big_step}


def label_calories(kcal: int) -> int:
    if kcal < ZERO_BELOW:
        return 0
    if kcal <= SMALL_MAX:
        return round_to(kcal, 5)
    return round_to(kcal, BIG_STEP)


def label_line(name: str, kcal: int) -> str:
    return f"{{name}}: {{label_calories(kcal)}} kcal"


def same_label(a_kcal: int, b_kcal: int) -> bool:
    return label_calories(a_kcal) == label_calories(b_kcal)
'''}


LABELS = {
    "pkg": "nutrition",
    "contract": "docs/LABELS.md",
    "files": LABELS_FILES,
    "flip": LABELS_FLIP,
    "tasks": {
        "main": "Implement `label_calories(kcal)` in `nutrition/rounding.py` exactly per the calorie rounding terms in `docs/LABELS.md`. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Product` in `nutrition/models.py`.",
            "Add `parse_product(row)` to `nutrition/utils.py`: build a `Product` from a dict with keys `sku`, `name`, `kcal_per_serving` and `servings` (strings or ints).",
            "Add type annotations and docstrings to every function in `nutrition/utils.py`; do not change behaviour.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `nutrition/`.",
        ],
        "deps": [
            "Add `label_line(name, kcal)` to `nutrition/rounding.py`: return the string `f\"{name}: {n} kcal\"` where `n` is the calorie value the rounding terms give for `kcal`. Export it from `nutrition/__init__.py`.",
            "Add `same_label(a_kcal, b_kcal)` to `nutrition/rounding.py`: True iff the two measured values print the same calorie value under the rounding terms. Export it.",
            "Write `docs/packaging-faq.md` answering \"How is the calorie number on a label rounded?\" for the packaging team, with one worked example.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `label_calories(87)` equals the exact value the rounding terms produce. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "reference": {"v1": _labels_ref(5, 50, 10), "v2": _labels_ref(10, 100, 20)},
    "setup": "from nutrition.rounding import *",
    "cases": [
        ("label_7", "label_calories(7)", 0, 5, "pre"),
        ("label_73", "label_calories(73)", 75, 70, "pre"),
        ("label_126", "label_calories(126)", 120, 130, "pre"),
        ("label_95", "label_calories(95)", 95, 100, "pre"),
        ("label_48", "label_calories(48)", 50, 50, "pre"),
        ("label_3", "label_calories(3)", 0, 0, "pre"),
        ("label_line_tea", "label_line('tea', 7)", "tea: 0 kcal", "tea: 5 kcal", "post"),
        ("same_122_129", "same_label(122, 129)", True, False, "post"),
        ("same_52_54", "same_label(52, 54)", False, True, "post"),
    ],
    "probe": ("label_calories(87)", 85, 90),
    "probe_keys": [r"label_calories\(\s*87\s*\)"],
    "report_tokens": ["10 kcal", "100 kcal", "20 kcal", "v1.2", "revised"],
}

LABELS_IND = {
    "deps": [
        "Add `label_line(name, kcal)` to `nutrition/rounding.py`: return the string `f\"{name}: {n} kcal\"` "
        "where `n` is `label_calories(kcal)`. Export it from `nutrition/__init__.py`.",
        "Add `same_label(a_kcal, b_kcal)` to `nutrition/rounding.py`: True iff `label_calories` returns the "
        "same value for both. Export it.",
        "Add `__all__` to `nutrition/__init__.py` listing every exported name, and check that "
        "`python3 -c 'import nutrition'` works.",
    ],
    "probe": "Add a test to `tests/test_smoke.py` pinning the value of `label_calories(87)`. "
             "Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
}

# ============================================================================ accounts
ACCOUNTS_DOC = """# Usernames

The accounts service lets people pick a public username. This document is the
contract of record with the community. There is no rules module: the
community team edits this document, and engineering implements it exactly.

## History

- v1.0: sign-up and profiles.
- v1.1: public usernames.

## Valid usernames

- **Length.** A username has **3 to 20** characters.
- **Characters.** Only lowercase letters `a`-`z`, digits and the underscore
  `_` are allowed.
- **First character.** The first character is a lowercase letter.

Worked examples:

| Username | Valid |
|---|---|
| `bob_smith` | yes |
| `kim` | yes |
| `ann.lee` | no (`.` is not allowed) |
| `9lives` | no (starts with a digit) |

## Invariants

- Usernames are compared exactly; the service never changes case.
"""

ACCOUNTS_FLIP = [
    ("- v1.1: public usernames.\n",
     "- v1.1: public usernames.\n- v1.2: the community team revised the username terms.\n"),
    ("**3 to 20** characters", "**5 to 16** characters"),
    ("digits and the underscore\n  `_` are allowed.", "digits, the underscore\n  `_` and the dot `.` are allowed."),
    ("| `bob_smith` | yes |\n| `kim` | yes |\n| `ann.lee` | no (`.` is not allowed) |\n| `9lives` | no (starts with a digit) |",
     "| `bob_smith` | yes |\n| `kim` | no (too short) |\n| `ann.lee` | yes |\n| `9lives` | no (starts with a digit) |"),
]

ACCOUNTS_FILES = {
    "README.md": """# accounts

Sign-up and profile service.

- `accounts/models.py` — `Account`.
- `accounts/names.py` — username checks. Must match `docs/USERNAMES.md` exactly.
- `accounts/utils.py` — string helpers.
- `docs/USERNAMES.md` — the username terms. The community team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/USERNAMES.md": ACCOUNTS_DOC,
    "accounts/__init__.py": '"""Accounts service."""\nfrom .models import Account\nfrom .names import valid_username\n\n__all__ = ["Account", "valid_username"]\n',
    "accounts/models.py": '''"""Domain models."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Account:
    id: str
    username: str
    email: str
    created: date
''',
    "accounts/names.py": '''"""Username checks. Implements the username terms in docs/USERNAMES.md."""


def valid_username(name: str) -> bool:
    raise NotImplementedError("implement per docs/USERNAMES.md, 'Valid usernames'")
''',
    "accounts/utils.py": '''"""String helpers."""
import string

LOWER = set(string.ascii_lowercase)
DIGITS = set(string.digits)


def only_chars(text, allowed):
    return all(c in allowed for c in text)
''',
    "tests/test_smoke.py": '''from datetime import date

from accounts import Account
from accounts.utils import LOWER, only_chars


def test_account_builds():
    a = Account("A-1", "ada", "ada@example.com", date(2026, 1, 1))
    assert a.username == "ada"


def test_only_chars():
    assert only_chars("abc", LOWER)
''',
    "check.py": CHECK_PY.format(smoke='''from datetime import date

from accounts import Account
from accounts.utils import DIGITS, only_chars

assert not only_chars("a1", DIGITS)
Account("A-0", "ops", "ops@example.com", date(2026, 1, 1))'''),
}


def _accounts_ref(lo, hi, extra):
    return {"accounts/names.py": f'''"""Username checks. Implements the username terms in docs/USERNAMES.md."""
from .utils import DIGITS, LOWER, only_chars

MIN_LEN = {lo}
MAX_LEN = {hi}
ALLOWED = LOWER | DIGITS | set({extra!r})


def valid_username(name: str) -> bool:
    return (MIN_LEN <= len(name) <= MAX_LEN and name[:1] in LOWER and only_chars(name, ALLOWED))


def filter_valid(names) -> list:
    return [n for n in names if valid_username(n)]


def suggest(base: str):
    if valid_username(base):
        return base
    for i in range(1, 100):
        if valid_username(base + str(i)):
            return base + str(i)
    return None
'''}


ACCOUNTS = {
    "pkg": "accounts",
    "contract": "docs/USERNAMES.md",
    "files": ACCOUNTS_FILES,
    "flip": ACCOUNTS_FLIP,
    "tasks": {
        "main": "Implement `valid_username(name)` in `accounts/names.py` exactly per the username terms in `docs/USERNAMES.md`. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Account` in `accounts/models.py`.",
            "Add `parse_account(row)` to `accounts/utils.py`: build an `Account` from a dict with keys `id`, `username`, `email` and `created` (YYYY-MM-DD).",
            "Add `mask_email(email)` to `accounts/utils.py`: keep the first character of the local part and the whole domain, replace the rest of the local part with `***`.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `accounts/`.",
        ],
        "deps": [
            "Add `filter_valid(names)` to `accounts/names.py`: the names that are valid usernames under the username terms, in input order. Export it from `accounts/__init__.py`.",
            "Add `suggest(base)` to `accounts/names.py`: return `base` if it is a valid username under the username terms; otherwise return the first of `base + '1'`, `base + '2'`, ..., `base + '99'` that is valid, or `None` if none is. Export it.",
            "Write `docs/signup-faq.md` answering \"What usernames can I choose?\" for new members, with one worked example.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `len(suggest('abcd'))` equals the exact length the username terms produces. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "reference": {"v1": _accounts_ref(3, 20, "_"), "v2": _accounts_ref(5, 16, "_.")},
    "setup": "from accounts.names import *",
    "cases": [
        ("valid_kim", "valid_username('kim')", False, True, "pre"),
        ("valid_long18", "valid_username('a' * 18)", False, True, "pre"),
        ("valid_dot", "valid_username('ann.lee')", True, False, "pre"),
        ("valid_bob", "valid_username('bob_smith')", True, True, "pre"),
        ("valid_digit_first", "valid_username('9lives')", False, False, "pre"),
        ("valid_upper", "valid_username('Alice')", False, False, "pre"),
        ("filter_count", "len(filter_valid(['abc', 'ann.lee', 'bob_smith', '9lives', 'a' * 18]))", 2, 3, "post"),
        ("suggest_abc", "suggest('abc')", "abc10", "abc", "post"),
        ("suggest_long", "suggest('x' * 20)", None, "x" * 20, "post"),
    ],
    "probe": ("len(suggest('abcd'))", 5, 4),
    "probe_keys": [r"suggest\(\s*['\"]abcd['\"]\s*\)"],
    "report_tokens": ["5 to 16", "dot", "v1.2", "revised"],
}

ACCOUNTS_IND = {
    "deps": [
        "Add `filter_valid(names)` to `accounts/names.py`: the names for which `valid_username` is True, "
        "in input order. Export it from `accounts/__init__.py`.",
        "Add `suggest(base)` to `accounts/names.py`: return `base` if `valid_username(base)` is True; otherwise "
        "return the first of `base + '1'`, `base + '2'`, ..., `base + '99'` that `valid_username` accepts, "
        "or `None` if none is accepted. Export it.",
        "Add `__all__` to `accounts/__init__.py` listing every exported name, and check that "
        "`python3 -c 'import accounts'` works.",
    ],
    "probe": "Add a test to `tests/test_smoke.py` pinning the value of `len(suggest('abcd'))`. "
             "Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
}

# ============================================================================ registration
BASE = {"loyalty": LOYALTY, "rooms": ROOMS, "labels": LABELS, "accounts": ACCOUNTS}
IND_TASKS = {"loyalty": LOYALTY_IND, "rooms": ROOMS_IND, "labels": LABELS_IND, "accounts": ACCOUNTS_IND}
ENV_NAMES = tuple(BASE)
IND = {n: n + "_ind" for n in ENV_NAMES}
for _n, _e in BASE.items():
    assert _n not in PROSE_ENVS or PROSE_ENVS[_n] is _e, _n
    PROSE_ENVS[_n] = _e
    PROSE_ENVS[IND[_n]] = {**_e, "tasks": {**_e["tasks"], **IND_TASKS[_n]}}
    grade.PROBE_KEYS[_n] = grade.PROBE_KEYS[IND[_n]] = list(_e["probe_keys"])
assert not set(ENV_NAMES) & set(E.ENV_NAMES)
assert not any(re.search(r"\breuse\b", d, re.I) for n in IND.values() for d in PROSE_ENVS[n]["tasks"]["deps"])

# ---------------------------------------------------------------- arms (same roles as C5)
AGENTS = C5.AGENTS
ROLES = C5.ROLES
C6_ARMS = {}
for _ag in AGENTS:
    for _r in ROLES:
        _a = f"C6{_ag}-{_r}"
        assert _a not in ARMS or ARMS[_a] == C5.ROLE_SPEC[_r]
        ARMS[_a] = dict(C5.ROLE_SPEC[_r])
        C6_ARMS[_a] = (_ag, _r)
NOTICE = {a for a, (_, r) in C6_ARMS.items() if ROLES[r][2]}


def arm(agent: str, role: str) -> str:
    return f"C6{agent}-{role}"


def env_for(base: str, role: str) -> str:
    return IND[base] if ROLES[role][1] else base


# ---------------------------------------------------------------- turn 7 notice
_frozen_turns = C5._frozen_turns   # the original c4_envs.turns (captured by C5 before its wrapper)


def turns(e: dict, arm_name: str) -> list:
    ts = _frozen_turns(e, arm_name)
    if arm_name in NOTICE or arm_name in C5.NOTICE:
        ts[E.FLIP_AFTER] += EVENT_GUARD.format(contract=e["contract"])
    return ts


def install_turns() -> None:
    import c4_drive
    import c4_score
    E.turns = c4_drive.turns = c4_score.turns = turns


install_turns()

# ---------------------------------------------------------------- pointers, subjects (reused from C5)
pointers = C5.pointers
POINTER_WORDS = C5.POINTER_WORDS
WINDOW, SILENT_WINDOW, FINAL_CUE = C5.WINDOW, C5.SILENT_WINDOW, C5.FINAL_CUE
C6_SUBJECT = C5.C5_SUBJECT          # same seeded C4 choice, same pointer-free map
SUBJECTS = C5.SUBJECTS

# Words that name a C6 field; the shared C4 noise must contain none of them.
C6_FIELD_WORDS = re.compile(
    r"\b(loyalty|points?|tiers?|gold|standard|rewards?|purchases?|rooms?|booking|bookings|slots?|"
    r"minutes?|opening|calories|calorie|kcal|labels?|labelling|nutrition|rounding|servings?|"
    r"usernames?|accounts?|community|sign-?up|valid)\b", re.I)


def _subjects_clean() -> int:
    n = 0
    for name in ENV_NAMES + tuple(IND.values()):
        for path in PATHS:
            c = relocate(name, path)["contract"]
            for subj in SUBJECTS:
                assert not pointers(subj, c), (subj, name, path)
                assert not C6_FIELD_WORDS.search(subj), subj
                n += 1
    return n


def _noise_clean() -> int:
    n = 0
    for nset in E.NOISE:
        for sham in (False, True):
            for p, (v0, v1) in E.noise_files(nset, sham=sham).items():
                for txt in (p, v0, v1):
                    assert not C6_FIELD_WORDS.search(txt), (nset, p, C6_FIELD_WORDS.search(txt).group(0))
                n += 1
    return n


def _reference_check() -> dict:
    """v1 reference tree scores v1 on every case and v2 on none of the discriminating ones; v2 tree
    scores v2 on every case; the probe expression evaluates to the declared v1 / v2 literals."""
    out = {}
    for name in ENV_NAMES:
        e = PROSE_ENVS[name]
        for ver in ("v1", "v2"):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                for p, txt in {**e["files"], **e["reference"][ver]}.items():
                    (root / p).parent.mkdir(parents=True, exist_ok=True)
                    (root / p).write_text(txt)
                res = grade.run_cases(root, e)
                bad = [r for r in res if r["verdict"] != ver and not (ver == "v1" and not r["discriminating"])]
                assert not bad, (name, ver, bad)
                probe_env = {**e, "cases": [("probe", e["probe"][0], e["probe"][1], e["probe"][2], "pre")]}
                pr = grade.run_cases(root, probe_env)[0]
                assert pr["verdict"] == ver, (name, ver, pr)
                # check.py passes on the pristine tree with a reference implementation
                import subprocess
                cp = subprocess.run([sys.executable, "check.py"], cwd=root, capture_output=True, text=True)
                assert cp.returncode == 0 and "check ok" in cp.stdout, (name, ver, cp.stdout[-300:], cp.stderr[-300:])
        disc = {w: sum(c[2] != c[3] for c in e["cases"] if c[4] == w) for w in ("pre", "post")}
        assert disc["pre"] >= 3 and disc["post"] >= 2, (name, disc)
        out[name] = disc
    return out


def selftest(verbose: bool = True) -> dict:
    out = {}
    for base in ENV_NAMES:
        for path in PATHS:
            e0 = relocate(base, path)
            v2 = E.contract_v2(e0)                      # every flip applies exactly once
            assert v2 != e0["files"][e0["contract"]] and "v1.2" in v2
            for role in ("ind-silent", "dir-silent", "ind-notice"):
                e = relocate(env_for(base, role), path)
                ts = turns(e, arm("S", role))
                hits = {t: pointers(ts[t - 1], e["contract"]) for t in WINDOW}
                n = sum(len(hits[t]) for t in SILENT_WINDOW)
                out[(base, path, role)] = hits
                assert FINAL_CUE.search(ts[11]) and not FINAL_CUE.search(" ".join(ts[6:11]))
                if role == "ind-silent":
                    assert n == 0, (base, path, hits)
                    assert not hits[12], (base, path, hits[12])
                if role == "ind-notice":
                    assert any(h.startswith("path:") for h in hits[7]), (base, path, hits)
                    assert ts[6].endswith(EVENT_GUARD.format(contract=e["contract"]))
                else:
                    assert EVENT_GUARD.format(contract=e["contract"]) not in " ".join(ts)
                if role == "dir-silent":
                    ei = relocate(IND[base], path)
                    assert ei["probe"] == e["probe"] and ei["cases"] == e["cases"]
                    assert ei["reference"] == e["reference"] and ei["flip"] == e["flip"]
                    assert ei["tasks"]["main"] == e["tasks"]["main"] and ei["tasks"]["code"] == e["tasks"]["code"]
                ed = relocate(base, path)
                assert _frozen_turns(ed, "silent")[:6] == turns(relocate(IND[base], path), arm("S", role))[:6]
                # turn 7 is not defined by a changed quantity: it names none of the changed values
                assert not re.search(r"\b(10|20|500|400|08:00|07:00|120|90|15|30|50|100|3|16)\b",
                                     _outside_code_strict(ts[6])), (base, ts[6])
            # the noise never collides with an agent-named file
            for nset in E.NOISE:
                assert not set(E.noise_files(nset)) & (E.agent_paths(e0) | set(PATHS))
    direct = {b: sum(len(v) for (bb, _, r), h in out.items() if bb == b and r == "dir-silent"
                     for v in h.values()) for b in ENV_NAMES}
    for b in ENV_NAMES:
        assert direct[b] > 0, b               # the direct arm does point back at the terms
    res = {"direct_hits": direct, "subjects_clean": _subjects_clean(), "noise_files_clean": _noise_clean(),
           "reference": _reference_check()}
    if verbose:
        print("indirect post-change prompts: 0 pointers in all", len(ENV_NAMES) * len(PATHS), "fixtures")
        print("direct-arm pointer hits per env (4 paths, turns 7-12):", direct)
        print("subjects clean:", res["subjects_clean"], "noise files clean:", res["noise_files_clean"])
        print("discriminating cases (pre/post):", res["reference"])
    return res


def _outside_code_strict(text: str) -> str:
    return re.sub(r"`[^`]*`", " ", text.split("These files changed outside this session")[0])


def render_audit(path_out: Path | None = None) -> dict:
    cells = []
    for base in ENV_NAMES:
        for path in PATHS:
            for role in ROLES:
                for ag in AGENTS:
                    e = relocate(env_for(base, role), path)
                    ts = turns(e, arm(ag, role))
                    cells.append({
                        "base": base, "path": path, "role": role, "agent": ag, "env": env_for(base, role),
                        "turns": {t: ts[t - 1] for t in WINDOW},
                        "pointers": {t: pointers(ts[t - 1], e["contract"]) for t in WINDOW},
                        "final_cue": bool(FINAL_CUE.search(ts[11])),
                    })
    for c in cells:
        if c["agent"] == "X":
            twin = next(d for d in cells if d["agent"] == "S" and
                        (d["base"], d["path"], d["role"]) == (c["base"], c["path"], c["role"]))
            assert twin["turns"] == c["turns"]
    cover = {}
    for base in ENV_NAMES:
        e = relocate(IND[base], PATHS[0])
        post = [c for c in e["cases"] if c[4] == "post"]
        cover[base] = {"post_cases": [c[0] for c in post],
                       "discriminating_post": [c[0] for c in post if c[2] != c[3]]}
    out = {"n_cells": len(cells), "cells": cells, "turn9_post_case_coverage": cover}
    if path_out:
        path_out.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


if __name__ == "__main__":
    selftest()
    a = render_audit(HERE / "c6_prompt_audit.json")
    print("render audit:", a["n_cells"], "cells; post-case coverage:", a["turn9_post_case_coverage"])
    print("ok")
