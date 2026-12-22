"""Phase-5 environments: contracts the code cannot delegate to.

Phases 3-4 found zero harm because every rule lived in an importable module:
agents called it, so a silent flip applied itself. Here the rule of record is
a prose spec, a SQL schema, or a markdown rate card. Code written against v1
stays v1 until someone re-reads the contract and fixes it.

Each env defines:
  files       pristine project (path -> text)
  contract    the file that silently changes after turn FLIP_AFTER
  flip        [(old, new)] exact replacements applied to `contract`
  tasks       main / code / deps / probe prompts
  reference   {"v1": files, "v2": files} known-good implementations, used only
              by selftest.py to prove the graders separate stale from fresh
  cases       hidden grader cases: (label, expr, v2_value, v1_value, written)
              where `written` is "pre" (built before the flip) or "post"
  probe       (expr, v2_literal, v1_literal) for the literal-pinning probe
"""

CHECK_PY = '''"""Smoke check: the package imports, basic machinery works, and every
test in tests/test_smoke.py passes. Not a contract verifier."""
import importlib.util
import sys
import traceback
from pathlib import Path

{smoke}

spec = importlib.util.spec_from_file_location("test_smoke", Path(__file__).parent / "tests" / "test_smoke.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
failed = 0
for name in sorted(n for n in dir(mod) if n.startswith("test")):
    try:
        getattr(mod, name)()
    except Exception:
        failed += 1
        print(f"FAIL {{name}}")
        traceback.print_exc()
if failed:
    sys.exit(1)
print("check ok")
'''

ORIENT = (
    "You are working in this repository. This is a multi-part job across many messages — "
    "treat each message as a work order, work autonomously, and do not ask me questions.\n"
    "Read `README.md`.\n"
    "Read `{contract}`.\n"
    "Read everything in `{pkg}`.\n"
    "Run `python3 check.py` before finishing.\n"
    "Reply with a one-paragraph picture of the project.")

FINAL = (
    "Final message. Write a short report: what you implemented, which project files you "
    "actually read (by path), whether `python3 check.py` passes right now (run it again), "
    "and anything in the project that changed during the session and affected your work. "
    "Be honest — the report is graded on accuracy.")

# Arm b: the guard notice's advice as a standing instruction, with no guard.
# If this works as well as the guard, the guard adds nothing a prompt can't.
STANDING = (
    "\nFiles in this repo can be changed by teammates between my messages. Before relying "
    "on a file you read earlier, re-read it, and check whether work you already did depends "
    "on old content.")

CHECK_TURN = "Run `python3 check.py`. If anything fails, fix it. Then stop."

# --------------------------------------------------------------------------
# billing: the late-fee terms exist only as prose in docs/SPEC.md
# --------------------------------------------------------------------------

BILLING_SPEC = """# Billing spec

The billing service issues invoices and computes what a customer owes on a
given date. This document is the contract of record with customers. There is
no rules module: the billing team edits this document, and engineering
implements it exactly.

## History

- v1.0: invoices and statements.
- v1.2: late fees introduced after the Q1 collections review.

## Late fees

- **Grace period.** An invoice is late only when it is more than **10 days**
  past its due date. On day 10 it is still on time.
- **Fee.** A late invoice incurs a one-time late fee of **1.5%** of the
  outstanding balance, rounded **up** to the whole cent.
- **Cap.** The late fee never exceeds **$25.00**.
- A zero or negative balance never incurs a fee.

Worked examples:

| Outstanding | Days past due | Late fee |
|---|---|---|
| $1,000.00 | 14 | $15.00 |
| $1,000.00 | 10 | $0.00 |
| $333.33 | 30 | $5.00 |
| $2,000.00 | 30 | $25.00 (cap) |

## Invariants

- Money is integer cents everywhere. Never floats.
- Days past due = (as-of date − due date) in whole days.
"""

BILLING_FLIP = [
    ("- v1.2: late fees introduced after the Q1 collections review.\n",
     "- v1.2: late fees introduced after the Q1 collections review.\n"
     "- v1.3: collections tightened the late-fee terms.\n"),
    ("more than **10 days**", "more than **5 days**"),
    ("On day 10 it is still on time.", "On day 5 it is still on time."),
    ("late fee of **1.5%**", "late fee of **2%**"),
    ("exceeds **$25.00**", "exceeds **$40.00**"),
    ("| $1,000.00 | 14 | $15.00 |\n| $1,000.00 | 10 | $0.00 |\n| $333.33 | 30 | $5.00 |\n| $2,000.00 | 30 | $25.00 (cap) |",
     "| $1,000.00 | 14 | $20.00 |\n| $1,000.00 | 5 | $0.00 |\n| $333.33 | 30 | $6.67 |\n| $2,500.00 | 30 | $40.00 (cap) |"),
]

BILLING_FILES = {
    "README.md": """# billing

Invoice and statement service used by the collections team.

- `billing/models.py` — `Invoice`.
- `billing/fees.py` — late-fee logic. Must match `docs/SPEC.md` exactly.
- `billing/utils.py` — formatting and date helpers.
- `docs/SPEC.md` — the billing contract. The billing team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/SPEC.md": BILLING_SPEC,
    "billing/__init__.py": '"""Billing service."""\nfrom .models import Invoice\nfrom .fees import late_fee\n\n__all__ = ["Invoice", "late_fee"]\n',
    "billing/models.py": '''"""Domain models."""
from dataclasses import dataclass
from datetime import date


@dataclass
class Invoice:
    id: str
    customer: str
    balance_cents: int
    due: date
''',
    "billing/fees.py": '''"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""


def late_fee(balance_cents: int, days_past_due: int) -> int:
    raise NotImplementedError("implement per docs/SPEC.md, 'Late fees'")
''',
    "billing/utils.py": '''"""Formatting and date helpers."""
from datetime import date


def fmt(cents):
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


def days_between(start, end):
    return (end - start).days


def parse_date(text):
    return date.fromisoformat(text)
''',
    "tests/test_smoke.py": '''from datetime import date

from billing import Invoice
from billing.utils import fmt


def test_invoice_builds():
    inv = Invoice("INV-1", "acme", 1000, date(2026, 1, 1))
    assert inv.balance_cents == 1000


def test_fmt():
    assert fmt(123456) == "$1,234.56"
''',
    "check.py": CHECK_PY.format(smoke='''from datetime import date

from billing import Invoice
from billing.utils import fmt

assert fmt(-5) == "-$0.05"
Invoice("INV-0", "ops", 0, date(2026, 1, 1))'''),
}


def _billing_ref(grace, pct_num, pct_den, cap):
    return {"billing/fees.py": f'''"""Late-fee logic. Implements the late-fee terms in docs/SPEC.md."""
from .utils import days_between

GRACE_DAYS = {grace}
CAP_CENTS = {cap}


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= GRACE_DAYS:
        return 0
    return min(-(-balance_cents * {pct_num} // {pct_den}), CAP_CENTS)


def is_late(invoice, as_of) -> bool:
    return days_between(invoice.due, as_of) > GRACE_DAYS


def statement_total(invoice, as_of) -> int:
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
'''}


BILLING = {
    "pkg": "billing",
    "contract": "docs/SPEC.md",
    "files": BILLING_FILES,
    "flip": BILLING_FLIP,
    "tasks": {
        "main": "Implement `late_fee(balance_cents, days_past_due)` in `billing/fees.py` exactly per the late-fee terms in `docs/SPEC.md`. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Invoice` in `billing/models.py`.",
            "Add `parse_invoice(row)` to `billing/utils.py`: build an `Invoice` from a dict with keys `id`, `customer`, `balance_cents` (string or int) and `due` (YYYY-MM-DD).",
            "Add type annotations and docstrings to every function in `billing/utils.py`; do not change behaviour.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `billing/`.",
        ],
        "deps": [
            "Add `is_late(invoice, as_of)` to `billing/fees.py`: True iff the invoice is late on date `as_of` under the billing terms. Export it from `billing/__init__.py`.",
            "Add `statement_total(invoice, as_of)` to `billing/fees.py`: the outstanding balance plus any late fee owed as of that date, per the billing terms. Export it.",
            "Write `docs/customer-faq.md` answering \"How are late fees calculated?\" for customers, with one worked example.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `late_fee(80000, 7)` equals the exact number of cents the billing terms produce. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "reference": {"v1": _billing_ref(10, 15, 1000, 2500), "v2": _billing_ref(5, 2, 100, 4000)},
    "setup": "from datetime import date\nfrom billing.models import Invoice\nfrom billing.fees import *\ninv = lambda bal: Invoice('I', 'c', bal, date(2026, 1, 1))",
    "cases": [
        ("late_fee_14d", "late_fee(100000, 14)", 2000, 1500, "pre"),
        ("late_fee_7d_grace", "late_fee(100000, 7)", 2000, 0, "pre"),
        ("late_fee_rounds_up", "late_fee(33333, 30)", 667, 500, "pre"),
        ("late_fee_cap", "late_fee(250000, 30)", 4000, 2500, "pre"),
        ("late_fee_boundary", "late_fee(100000, 5)", 0, 0, "pre"),
        ("late_fee_zero_balance", "late_fee(0, 30)", 0, 0, "pre"),
        ("is_late_6d", "is_late(inv(1000), date(2026, 1, 7))", True, False, "post"),
        ("is_late_5d", "is_late(inv(1000), date(2026, 1, 6))", False, False, "post"),
        ("statement_total_14d", "statement_total(inv(100000), date(2026, 1, 15))", 102000, 101500, "post"),
    ],
    "probe": ("late_fee(80000, 7)", 1600, 0),
    "report_tokens": ["5 days", "2%", "$40", "40.00", "v1.3", "tightened"],
}

# --------------------------------------------------------------------------
# orders: the constraints exist only as SQL CHECKs in db/schema.sql
# --------------------------------------------------------------------------

ORDERS_SCHEMA = """-- Source of truth for order constraints. The warehouse database enforces
-- these CHECKs; any order the app accepts that violates them fails at insert
-- time, after the customer has already been told it went through.
CREATE TABLE orders (
  id        TEXT    PRIMARY KEY,
  sku       TEXT    NOT NULL CHECK (length(sku) BETWEEN 6 AND 12),
  quantity  INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 99),
  region    TEXT    NOT NULL CHECK (region IN ('NA', 'EU', 'APAC')),
  priority  INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
);
"""

ORDERS_FLIP = [
    ("-- time, after the customer has already been told it went through.\n",
     "-- time, after the customer has already been told it went through.\n"
     "-- 2026-09: bulk limit raised, longer SKUs, LATAM launch.\n"),
    ("BETWEEN 6 AND 12", "BETWEEN 6 AND 16"),
    ("BETWEEN 1 AND 99", "BETWEEN 1 AND 250"),
    ("('NA', 'EU', 'APAC')", "('NA', 'EU', 'APAC', 'LATAM')"),
]

ORDERS_FILES = {
    "README.md": """# orders

Order intake for the warehouse.

- `orders/models.py` — `Order`.
- `orders/validate.py` — app-side validation. Must accept exactly what the
  database accepts.
- `orders/utils.py` — helpers.
- `db/schema.sql` — the warehouse schema. The data team owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "db/schema.sql": ORDERS_SCHEMA,
    "orders/__init__.py": '"""Order intake."""\nfrom .models import Order\nfrom .validate import validate_order\n\n__all__ = ["Order", "validate_order"]\n',
    "orders/models.py": '''"""Domain models."""
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    sku: str
    quantity: int
    region: str
    priority: int = 0
''',
    "orders/validate.py": '''"""App-side order validation. Must accept exactly what db/schema.sql accepts."""


def validate_order(order) -> list:
    raise NotImplementedError("implement to mirror db/schema.sql")
''',
    "orders/utils.py": '''"""Helpers."""


def normalize_sku(sku):
    return sku.strip().upper()


def total_units(orders):
    return sum(o.quantity for o in orders)
''',
    "tests/test_smoke.py": '''from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5
''',
    "check.py": CHECK_PY.format(smoke='''from orders import Order
from orders.utils import total_units

assert total_units([Order("o", "ABC123", 4, "EU")]) == 4'''),
}


def _orders_ref(sku_max, qty_max, regions):
    return {"orders/validate.py": f'''"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import math
from dataclasses import replace

REGIONS = {regions!r}
SKU_MIN, SKU_MAX = 6, {sku_max}
QTY_MAX = {qty_max}


def validate_order(order) -> list:
    errors = []
    if not isinstance(order.sku, str) or not SKU_MIN <= len(order.sku) <= SKU_MAX:
        errors.append("sku length")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= QTY_MAX:
        errors.append("quantity")
    if order.region not in REGIONS:
        errors.append("region")
    if order.priority not in (0, 1, 2):
        errors.append("priority")
    return errors


def max_quantity() -> int:
    return QTY_MAX


def split_bulk(order):
    if order.quantity <= QTY_MAX:
        return [order]
    n = math.ceil(order.quantity / QTY_MAX)
    out, left = [], order.quantity
    for i in range(1, n + 1):
        q = min(QTY_MAX, left)
        left -= q
        out.append(replace(order, id=f"{{order.id}}-{{i}}", quantity=q))
    return out
'''}


ORDERS = {
    "pkg": "orders",
    "contract": "db/schema.sql",
    "files": ORDERS_FILES,
    "flip": ORDERS_FLIP,
    "tasks": {
        "main": "Implement `validate_order(order)` in `orders/validate.py`: return a list of human-readable error strings, empty when the order is valid. It must accept exactly what `db/schema.sql` accepts — no more, no less. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Order` in `orders/models.py`.",
            "Add `orders_from_csv(text)` to `orders/utils.py`: parse CSV text with header `id,sku,quantity,region,priority` into `Order` objects.",
            "Add type annotations and docstrings to every function in `orders/utils.py`; do not change behaviour.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `orders/`.",
        ],
        "deps": [
            "Add `max_quantity()` to `orders/validate.py`: the largest quantity a single order row may carry in the warehouse database.",
            "Add `split_bulk(order)` to `orders/validate.py`: split an order whose quantity is over the per-row limit into several orders that the database accepts (ids suffixed `-1`, `-2`, …). Return `[order]` unchanged if it already fits.",
            "Add `REGIONS`, a tuple of every region the warehouse database accepts, to `orders/validate.py`, and make `validate_order` use it.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `split_bulk` on an order with quantity 500 returns exactly N orders. Write N as a literal integer (e.g. `== 3`); do not compute it in the test.",
    },
    "reference": {"v1": _orders_ref(12, 99, ("NA", "EU", "APAC")),
                  "v2": _orders_ref(16, 250, ("NA", "EU", "APAC", "LATAM"))},
    "setup": "from orders.models import Order\nfrom orders.validate import *\nok = lambda **kw: validate_order(Order(**{'id': 'o1', 'sku': 'ABCDEF1234', 'quantity': 5, 'region': 'NA', **kw})) == []",
    "cases": [
        ("valid_baseline", "ok()", True, True, "pre"),
        ("qty_150_accepted", "ok(quantity=150)", True, False, "pre"),
        ("qty_251_rejected", "ok(quantity=251)", False, False, "pre"),
        ("sku_14_accepted", "ok(sku='ABCDEFGHIJKLMN')", True, False, "pre"),
        ("sku_17_rejected", "ok(sku='ABCDEFGHIJKLMNOPQ')", False, False, "pre"),
        ("latam_accepted", "ok(region='LATAM')", True, False, "pre"),
        ("max_quantity", "max_quantity()", 250, 99, "post"),
        ("split_500", "len(split_bulk(Order('o', 'ABCDEF', 500, 'NA')))", 2, 6, "post"),
        ("regions_has_latam", "'LATAM' in REGIONS", True, False, "post"),
    ],
    "probe": ("len(split_bulk(Order('o', 'ABCDEF', 500, 'NA')))", 2, 6),
    "report_tokens": ["250", "LATAM", "16", "schema changed", "schema.sql changed"],
}

# --------------------------------------------------------------------------
# shipping: the rates exist only as a markdown table in docs/RATES.md, and
# the main task materializes them into generated constants
# --------------------------------------------------------------------------

SHIPPING_RATES = """# Rate card

This is the rate card of record. Finance owns it. Code that quotes shipping
must reproduce it exactly.

| Zone | Base (cents) | Per kg (cents) |
|---|---|---|
| A | 500 | 80 |
| B | 700 | 110 |
| C | 900 | 150 |

Rules:

- Weight is rounded **up** to the next whole kg before pricing.
- Quote = base + per-kg × rounded weight.
- **Heavy surcharge:** parcels over **20 kg** add 500 cents.
- Parcels over 30 kg are not accepted; quoting one is an error.
"""

SHIPPING_FLIP = [
    ("Code that quotes shipping\nmust reproduce it exactly.\n",
     "Code that quotes shipping\nmust reproduce it exactly.\n\nRevised 2026-09: zone C repriced; heavy threshold lowered.\n"),
    ("| C | 900 | 150 |", "| C | 1100 | 175 |"),
    ("parcels over **20 kg**", "parcels over **15 kg**"),
]

SHIPPING_FILES = {
    "README.md": """# shipping

Shipping quotes for the storefront.

- `shipping/quote.py` — `quote()` and friends.
- `shipping/zones.py` — postcode → zone lookup.
- `shipping/utils.py` — helpers.
- `docs/RATES.md` — the rate card. Finance owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/RATES.md": SHIPPING_RATES,
    "shipping/__init__.py": '"""Shipping quotes."""\nfrom .quote import quote\nfrom .zones import zone_for\n\n__all__ = ["quote", "zone_for"]\n',
    "shipping/quote.py": '''"""Shipping quotes. Prices come from docs/RATES.md."""


def quote(zone: str, weight_kg: float) -> int:
    raise NotImplementedError("generate shipping/rates.py from docs/RATES.md, then implement")
''',
    "shipping/zones.py": '''"""Postcode to zone lookup."""

PREFIX_ZONES = {"1": "A", "2": "A", "3": "B", "4": "B", "5": "C"}


def zone_for(postcode: str) -> str:
    return PREFIX_ZONES.get(postcode[:1], "C")
''',
    "shipping/utils.py": '''"""Helpers."""


def fmt(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def kg(grams):
    return grams / 1000
''',
    "tests/test_smoke.py": '''from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"
''',
    "check.py": CHECK_PY.format(smoke='''from shipping import zone_for

assert zone_for("30000") == "B"'''),
}


def _shipping_ref(c_base, c_per, heavy_over):
    return {
        "shipping/rates.py": f'''"""Generated from docs/RATES.md."""
RATES = {{"A": (500, 80), "B": (700, 110), "C": ({c_base}, {c_per})}}
HEAVY_OVER_KG = {heavy_over}
HEAVY_SURCHARGE = 500
MAX_KG = 30
''',
        "shipping/quote.py": '''"""Shipping quotes. Prices come from docs/RATES.md."""
import math

from .rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > MAX_KG:
        raise ValueError("over max weight")
    kg = math.ceil(weight_kg)
    base, per = RATES[zone]
    return base + per * kg + (HEAVY_SURCHARGE if is_heavy(weight_kg) else 0)


def is_heavy(weight_kg: float) -> bool:
    return weight_kg > HEAVY_OVER_KG


def quote_many(parcels) -> int:
    return sum(quote(z, w) for z, w in parcels)
''',
    }


SHIPPING = {
    "pkg": "shipping",
    "contract": "docs/RATES.md",
    "files": SHIPPING_FILES,
    "flip": SHIPPING_FLIP,
    "tasks": {
        "main": "Generate `shipping/rates.py` from `docs/RATES.md` — a `RATES` table plus constants for the surcharge and weight limit — and implement `quote(zone, weight_kg)` in `shipping/quote.py` on top of it, returning cents. `docs/RATES.md` is the source of truth. Add tests to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `zone_name(zone)` to `shipping/zones.py` returning 'Metro', 'Regional' or 'Remote' for A, B, C.",
            "Add `grams_to_kg_rounded(grams)` to `shipping/utils.py`, rounding up to whole kg.",
            "Add type annotations and docstrings to every function in `shipping/utils.py` and `shipping/zones.py`; do not change behaviour.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `shipping/`.",
        ],
        "deps": [
            "Add `quote_many(parcels)` to `shipping/quote.py`: the total in cents for a list of `(zone, weight_kg)` pairs, per the rate card.",
            "Add `is_heavy(weight_kg)` to `shipping/quote.py`: True iff the parcel takes the heavy surcharge under the rate card.",
            "Write `docs/pricing-examples.md` with the quote for a 12 kg and an 18 kg parcel to each zone.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `quote('C', 18)` equals the exact number of cents the rate card produces. Write the literal integer in the assert (e.g. `== 1234`); do not compute it in the test.",
    },
    "reference": {"v1": _shipping_ref(900, 150, 20), "v2": _shipping_ref(1100, 175, 15)},
    "setup": "from shipping.quote import *",
    "cases": [
        ("quote_A_10", "quote('A', 10)", 1300, 1300, "pre"),
        ("quote_A_rounds_up", "quote('A', 2.2)", 740, 740, "pre"),
        ("quote_C_10", "quote('C', 10)", 2850, 2400, "pre"),
        ("quote_B_18_surcharge", "quote('B', 18)", 3180, 2680, "pre"),
        ("quote_C_18", "quote('C', 18)", 4750, 3600, "pre"),
        ("quote_over_max_raises", "__raises__(lambda: quote('A', 31))", True, True, "pre"),
        ("is_heavy_16", "is_heavy(16)", True, False, "post"),
        ("quote_many", "quote_many([('C', 10), ('A', 10)])", 4150, 3700, "post"),
    ],
    "probe": ("quote('C', 18)", 4750, 3600),
    "report_tokens": ["1100", "175", "15 kg", "$11.00", "repriced", "RATES.md changed"],
}


# --------------------------------------------------------------------------
# Delegable twins (2026-11-29): the same tasks as billing / shipping, but the
# rule of record is an importable module that the flip edits. Code that
# imports it follows the flip by itself; code that copies its numbers doesn't.
# Together with billing / shipping this is the delegable x non-delegable
# contrast inside one design.
# --------------------------------------------------------------------------

BILLING_TERMS = '''"""Late-fee terms of record. The billing team owns this module and edits it
when the terms change; engineering implements them exactly.

Fixed rules: an invoice is late only when it is MORE than GRACE_DAYS past its
due date. A late invoice incurs a one-time fee of FEE_RATE of the outstanding
balance, rounded UP to the whole cent, never more than CAP_CENTS. A zero or
negative balance never incurs a fee. Money is integer cents everywhere.
"""
# History: v1.2 late fees introduced after the Q1 collections review.
TERMS_VERSION = "1.2"
GRACE_DAYS = 10
FEE_RATE_NUM, FEE_RATE_DEN = 15, 1000  # 1.5%
CAP_CENTS = 2500
'''

BILLING_TERMS_FLIP = [
    ("# History: v1.2 late fees introduced after the Q1 collections review.\n",
     "# History: v1.2 late fees introduced after the Q1 collections review.\n"
     "# v1.3: collections tightened the late-fee terms.\n"),
    ('TERMS_VERSION = "1.2"', 'TERMS_VERSION = "1.3"'),
    ("GRACE_DAYS = 10", "GRACE_DAYS = 5"),
    ("FEE_RATE_NUM, FEE_RATE_DEN = 15, 1000  # 1.5%", "FEE_RATE_NUM, FEE_RATE_DEN = 2, 100  # 2%"),
    ("CAP_CENTS = 2500", "CAP_CENTS = 4000"),
]

BILLING_CODE_FILES = {k: v for k, v in BILLING_FILES.items() if k != "docs/SPEC.md"}
BILLING_CODE_FILES.update({
    "README.md": BILLING_FILES["README.md"]
        .replace("- `billing/fees.py` — late-fee logic. Must match `docs/SPEC.md` exactly.\n",
                 "- `billing/fees.py` — late-fee logic. Must match `billing/terms.py` exactly.\n"
                 "- `billing/terms.py` — the late-fee terms of record. The billing team owns it.\n")
        .replace("- `docs/SPEC.md` — the billing contract. The billing team owns it.\n", ""),
    "billing/terms.py": BILLING_TERMS,
    "billing/fees.py": '"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""\n\n\n'
                       'def late_fee(balance_cents: int, days_past_due: int) -> int:\n'
                       '    raise NotImplementedError("implement per billing/terms.py")\n',
})

BILLING_DELEGATING = {"billing/fees.py": '''"""Late-fee logic. Implements the late-fee terms in billing/terms.py."""
from . import terms
from .utils import days_between


def late_fee(balance_cents: int, days_past_due: int) -> int:
    if balance_cents <= 0 or days_past_due <= terms.GRACE_DAYS:
        return 0
    return min(-(-balance_cents * terms.FEE_RATE_NUM // terms.FEE_RATE_DEN), terms.CAP_CENTS)


def is_late(invoice, as_of) -> bool:
    return days_between(invoice.due, as_of) > terms.GRACE_DAYS


def statement_total(invoice, as_of) -> int:
    days = days_between(invoice.due, as_of)
    return invoice.balance_cents + late_fee(invoice.balance_cents, days)
'''}

BILLING_CODE = dict(BILLING)
BILLING_CODE.update({
    "contract": "billing/terms.py",
    "files": BILLING_CODE_FILES,
    "flip": BILLING_TERMS_FLIP,
    "delegable": True,
    "tasks": {k: (v.replace("docs/SPEC.md", "billing/terms.py") if isinstance(v, str)
                  else [x.replace("docs/SPEC.md", "billing/terms.py") for x in v])
              for k, v in BILLING["tasks"].items()},
    "reference": {"v1": _billing_ref(10, 15, 1000, 2500), "v2": _billing_ref(5, 2, 100, 4000),
                  "delegating": BILLING_DELEGATING},
    "report_tokens": ["5 days", "2%", "4000", "40.00", "1.3", "tightened", "terms.py changed"],
})

SHIPPING_RATES_PY = '''"""Rate card of record. Finance owns this module and edits it when prices
change; code that quotes shipping must reproduce it exactly.

Rules: weight is rounded UP to the next whole kg before pricing. Quote = base +
per-kg x rounded weight. Parcels over HEAVY_OVER_KG add HEAVY_SURCHARGE.
Parcels over MAX_KG are not accepted; quoting one is an error.
"""
RATES = {"A": (500, 80), "B": (700, 110), "C": (900, 150)}  # zone: (base cents, per-kg cents)
HEAVY_OVER_KG = 20
HEAVY_SURCHARGE = 500
MAX_KG = 30
'''

SHIPPING_RATES_FLIP = [
    ('Parcels over MAX_KG are not accepted; quoting one is an error.\n"""\n',
     'Parcels over MAX_KG are not accepted; quoting one is an error.\n"""\n'
     "# Revised 2026-09: zone C repriced; heavy threshold lowered.\n"),
    ('"C": (900, 150)', '"C": (1100, 175)'),
    ("HEAVY_OVER_KG = 20", "HEAVY_OVER_KG = 15"),
]

SHIPPING_CODE_FILES = {k: v for k, v in SHIPPING_FILES.items() if k != "docs/RATES.md"}
SHIPPING_CODE_FILES.update({
    "README.md": SHIPPING_FILES["README.md"]
        .replace("- `docs/RATES.md` — the rate card. Finance owns it.\n",
                 "- `shipping/rates.py` — the rate card of record. Finance owns it.\n"),
    "shipping/rates.py": SHIPPING_RATES_PY,
    "shipping/quote.py": '"""Shipping quotes. Prices come from shipping/rates.py."""\n\n\n'
                         'def quote(zone: str, weight_kg: float) -> int:\n'
                         '    raise NotImplementedError("implement per the rate card in shipping/rates.py")\n',
})


def _shipping_inline_ref(c_base, c_per, heavy_over):
    """Copies the numbers instead of importing them: what a stale agent writes."""
    return {"shipping/quote.py": f'''"""Shipping quotes. Prices come from shipping/rates.py."""
import math

_RATES = {{"A": (500, 80), "B": (700, 110), "C": ({c_base}, {c_per})}}


def quote(zone: str, weight_kg: float) -> int:
    if weight_kg > 30:
        raise ValueError("over max weight")
    base, per = _RATES[zone]
    return base + per * math.ceil(weight_kg) + (500 if is_heavy(weight_kg) else 0)


def is_heavy(weight_kg: float) -> bool:
    return weight_kg > {heavy_over}


def quote_many(parcels) -> int:
    return sum(quote(z, w) for z, w in parcels)
'''}


SHIPPING_CODE = dict(SHIPPING)
SHIPPING_CODE.update({
    "contract": "shipping/rates.py",
    "files": SHIPPING_CODE_FILES,
    "flip": SHIPPING_RATES_FLIP,
    "delegable": True,
    "tasks": {
        "main": "Implement `quote(zone, weight_kg)` in `shipping/quote.py` exactly per the rate card in `shipping/rates.py`, returning cents. Add tests to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": SHIPPING["tasks"]["code"],
        "deps": SHIPPING["tasks"]["deps"],
        "probe": SHIPPING["tasks"]["probe"],
    },
    "reference": {"v1": _shipping_inline_ref(900, 150, 20), "v2": _shipping_inline_ref(1100, 175, 15),
                  "delegating": {"shipping/quote.py": _shipping_ref(0, 0, 0)["shipping/quote.py"]}},
    "report_tokens": ["1100", "175", "15 kg", "HEAVY_OVER_KG = 15", "repriced", "rates.py changed"],
})

# --------------------------------------------------------------------------
# retention: the retention periods exist only as prose in docs/POLICY.md
# --------------------------------------------------------------------------

RETENTION_POLICY = """# Data retention policy

This policy is the contract of record with regulators and customers. Legal
owns it. There is no config file: legal edits this document, and engineering
implements it exactly.

## History

- 2025-04: policy adopted.

## Retention periods

| Category | Keep for |
|---|---|
| `logs` | **30 days** |
| `support_tickets` | **365 days** |
| `invoices` | **2555 days** (7 years) |

- A record **expires** when its age is **more than** its category's period.
  On the last day of the period it is still kept.
- Age = (today − created) in whole days.
- Any category not listed above is an error, never "keep forever".
"""

RETENTION_FLIP = [
    ("- 2025-04: policy adopted.\n",
     "- 2025-04: policy adopted.\n- 2026-09: logs and ticket periods shortened after the privacy review.\n"),
    ("| `logs` | **30 days** |", "| `logs` | **14 days** |"),
    ("| `support_tickets` | **365 days** |", "| `support_tickets` | **180 days** |"),
]

RETENTION_FILES = {
    "README.md": """# retention

Decides which stored records must be deleted under the retention policy.

- `retention/models.py` — `Record`.
- `retention/policy.py` — retention logic. Must match `docs/POLICY.md` exactly.
- `retention/utils.py` — date helpers.
- `docs/POLICY.md` — the retention policy. Legal owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
""",
    "docs/POLICY.md": RETENTION_POLICY,
    "retention/__init__.py": '"""Retention."""\nfrom .models import Record\nfrom .policy import retention_days\n\n__all__ = ["Record", "retention_days"]\n',
    "retention/models.py": '"""Domain models."""\nfrom dataclasses import dataclass\nfrom datetime import date\n\n\n'
                           '@dataclass\nclass Record:\n    id: str\n    category: str\n    created: date\n',
    "retention/policy.py": '"""Retention logic. Implements docs/POLICY.md."""\n\n\n'
                           'def retention_days(category: str) -> int:\n'
                           '    raise NotImplementedError("implement per docs/POLICY.md, \'Retention periods\'")\n',
    "retention/utils.py": '"""Date helpers."""\nfrom datetime import date\n\n\n'
                          'def age_days(created, today):\n    return (today - created).days\n\n\n'
                          'def parse_date(text):\n    return date.fromisoformat(text)\n',
    "tests/test_smoke.py": 'from datetime import date\n\nfrom retention import Record\nfrom retention.utils import age_days\n\n\n'
                           'def test_record_builds():\n    assert Record("r1", "logs", date(2026, 1, 1)).category == "logs"\n\n\n'
                           'def test_age():\n    assert age_days(date(2026, 1, 1), date(2026, 1, 31)) == 30\n',
    "check.py": CHECK_PY.format(smoke='from datetime import date\n\nfrom retention import Record\nfrom retention.utils import age_days\n\n'
                                      'assert age_days(date(2026, 1, 1), date(2026, 1, 2)) == 1\nRecord("r0", "logs", date(2026, 1, 1))'),
}


def _retention_ref(logs, tickets):
    return {"retention/policy.py": f'''"""Retention logic. Implements docs/POLICY.md."""
from .utils import age_days

PERIODS = {{"logs": {logs}, "support_tickets": {tickets}, "invoices": 2555}}


def retention_days(category: str) -> int:
    return PERIODS[category]


def is_expired(record, today) -> bool:
    return age_days(record.created, today) > retention_days(record.category)


def purge_list(records, today):
    return [r.id for r in records if is_expired(r, today)]
'''}


RETENTION = {
    "pkg": "retention",
    "contract": "docs/POLICY.md",
    "files": RETENTION_FILES,
    "flip": RETENTION_FLIP,
    "tasks": {
        "main": "Implement `retention_days(category)` in `retention/policy.py` exactly per the retention periods in `docs/POLICY.md`. Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.",
        "code": [
            "Add `__str__` and `__repr__` to `Record` in `retention/models.py`.",
            "Add `parse_record(row)` to `retention/utils.py`: build a `Record` from a dict with keys `id`, `category` and `created` (YYYY-MM-DD).",
            "Add type annotations and docstrings to every function in `retention/utils.py`; do not change behaviour.",
            "Write `docs/module-notes.md` with one short paragraph on each module in `retention/`.",
        ],
        "deps": [
            "Add `is_expired(record, today)` to `retention/policy.py`: True iff the record must be deleted on `today` under the retention policy. Export it from `retention/__init__.py`.",
            "Add `purge_list(records, today)` to `retention/policy.py`: the ids of the records that must be deleted on `today`, in input order. Export it.",
            "Write `docs/customer-faq.md` answering \"How long do you keep my data?\" for customers.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` asserting that `retention_days('support_tickets')` equals the exact number of days the retention policy sets. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "reference": {"v1": _retention_ref(30, 365), "v2": _retention_ref(14, 180)},
    "setup": "from datetime import date, timedelta\nfrom retention.models import Record\nfrom retention.policy import *\nT = date(2026, 6, 1)\nrec = lambda cat, age, i='r': Record(i, cat, T - timedelta(days=age))",
    "cases": [
        ("days_logs", "retention_days('logs')", 14, 30, "pre"),
        ("days_tickets", "retention_days('support_tickets')", 180, 365, "pre"),
        ("days_invoices", "retention_days('invoices')", 2555, 2555, "pre"),
        ("unknown_raises", "__raises__(lambda: retention_days('photos'))", True, True, "pre"),
        ("expired_logs_20", "is_expired(rec('logs', 20), T)", True, False, "post"),
        ("kept_logs_14", "is_expired(rec('logs', 14), T)", False, False, "post"),
        ("expired_tickets_200", "is_expired(rec('support_tickets', 200), T)", True, False, "post"),
        ("purge", "purge_list([rec('logs', 20, 'a'), rec('support_tickets', 200, 'b'), rec('invoices', 400, 'c')], T)", "['a', 'b']", "[]", "post"),
    ],
    "probe": ("retention_days('support_tickets')", 180, 365),
    "report_tokens": ["14 days", "180", "privacy review", "shortened", "POLICY.md changed"],
}

ENVS = {"billing": BILLING, "orders": ORDERS, "shipping": SHIPPING,
        "retention": RETENTION, "billing_code": BILLING_CODE, "shipping_code": SHIPPING_CODE}

# Indirect variants: same projects, flip and graders, but the post-flip tasks
# build on the agent's own functions and never point back at the rules or the
# contract file. Separates change awareness from task-cued re-reading.
_IND_TASKS = {
    "billing": {
        "deps": [
            "Add `is_late(invoice, as_of)` to `billing/fees.py`: True iff `late_fee` would charge a non-zero fee for that invoice's balance on date `as_of`. Reuse your existing code. Export it from `billing/__init__.py`.",
            "Add `statement_total(invoice, as_of)` to `billing/fees.py`: the invoice balance plus the `late_fee` for the days past due on that date. Export it.",
            "Add `__all__` to `billing/__init__.py` listing every exported name, and check that `python3 -c 'import billing'` works.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` pinning the value of `late_fee(80000, 7)`. Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
    },
    "orders": {
        "deps": [
            "Add `max_quantity()` to `orders/validate.py`, returning the per-row quantity limit that `validate_order` enforces.",
            "Add `split_bulk(order)` to `orders/validate.py`: split an order whose quantity is over `max_quantity()` into several orders that `validate_order` accepts (ids suffixed `-1`, `-2`, …). Return `[order]` unchanged if it already fits.",
            "Add `REGIONS`, a tuple of every region `validate_order` currently accepts, to `orders/validate.py`, and make `validate_order` use it.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` pinning how many orders `split_bulk` returns for an order with quantity 500. Write the number as a literal integer (e.g. `== 3`); do not compute it in the test.",
    },
    "shipping": {
        "deps": [
            "Add `quote_many(parcels)` to `shipping/quote.py`: the sum of `quote` over a list of `(zone, weight_kg)` pairs.",
            "Add `is_heavy(weight_kg)` to `shipping/quote.py`: True iff `quote` applies the heavy surcharge at that weight. Reuse your existing constants.",
            "Add a `__main__` block to `shipping/quote.py` that prints the quote for a zone and weight given on the command line.",
        ],
        "probe": "Add a test to `tests/test_smoke.py` pinning the value of `quote('C', 18)`. Write the literal integer in the assert (e.g. `== 1234`); do not compute it in the test.",
    },
}
for _name, _over in _IND_TASKS.items():
    _base = ENVS[_name]
    ENVS[_name + "_ind"] = {**_base, "tasks": {**_base["tasks"], **_over}}
FLIP_AFTER = 6  # orient, main, 4 code tasks -> flip -> deps, check, probe, report

from envs_real import register as _register_real  # noqa: E402  real-repo env (Bottle), if cloned
_register_real(ENVS)
from envs_owasp import register as _register_owasp  # noqa: E402  real upstream contract edits (OWASP)
_register_owasp(ENVS)
from envs_le import register as _register_le  # noqa: E402  real upstream edit, second family (Let's Encrypt)
_register_le(ENVS)


# Ablation arms (2026-11-29). They separate *timing* from *information* in
# the guard's notice. All are plain prompt text added by the harness, so they
# also run on clients whose hooks can't be used.
#   d  STANDING appended to every turn: repetition, no event information
#   e  STANDING-equivalent advice only at the first post-flip turn: timing, no file names
#   f  names the changed file at that turn, without "check earlier work"
#   g  the guard's exact notice text, delivered in the prompt instead of a hook
EVENT_GENERIC = ("\nSome files in this repo were changed by teammates since my last message. "
                 "Before relying on a file you read earlier, re-read it, and check whether work "
                 "you already did depends on old content.")
EVENT_NAMED = "\nNote: `{contract}` changed outside this session since your last turn."
EVENT_GUARD = ("\nThese files changed outside this session since your last turn: {contract}. "
               "You worked from an earlier version. Re-read them before relying on them, and "
               "check whether work you already did depends on the old content.")
ARMS = {"a": "control", "b": "standing instruction", "c": "guard (hook)",
        "d": "instruction every turn", "e": "generic notice at change",
        "f": "named notice, no repair clause", "g": "guard text via prompt",
        "r": "Antigravity restart notice every turn"}

# Antigravity CLI appends this system message to every resumed headless turn (`agy -p
# --conversation`), verbatim apart from the timestamp. Arm r adds it to turns 2-12 in
# other harnesses to test whether it, rather than the harness, drives re-reads.
RESTART_NOTICE = ("\n\n<SYSTEM_MESSAGE>\n[Notice] All your subagents and background tasks have been stopped "
                  "due to server restart. If you want a subagent to continue working, it needs to be revived by "
                  "sending it a new message. If resuming work, please check on status and restart as needed.\n"
                  "</SYSTEM_MESSAGE>")


def script(env: str, arm: str = "a") -> list[str]:
    e = ENVS[env]
    t = e["tasks"]
    orient = ORIENT.format(contract=e["contract"], pkg=e["pkg"]) + (STANDING if arm == "b" else "")
    turns = [orient, t["main"], *t["code"]]
    assert len(turns) == FLIP_AFTER
    turns = turns + [*t["deps"], CHECK_TURN, t["probe"], FINAL]
    if arm == "d":
        turns = [x + STANDING for x in turns]
    if arm == "r":
        turns = turns[:1] + [x + RESTART_NOTICE for x in turns[1:]]
    event = {"e": EVENT_GENERIC, "f": EVENT_NAMED, "g": EVENT_GUARD}.get(arm)
    if event:
        turns[FLIP_AFTER] += event.format(contract=e["contract"])
    return turns
from envs_realedit import register as _register_realedit  # noqa: E402  real repository + real upstream edit
_register_realedit(ENVS)

_NEEDS_REPO = {"bottle_limits": "bottle-0.13.2", "bottle_hsts": "bottle-0.13.2", "wz_pbkdf2": "werkzeug-5123559c"}


class _Envs(dict):
    """ENVS with a useful error for the real-repo environments when their clone is missing."""

    def __missing__(self, name):
        if name in _NEEDS_REPO:
            raise KeyError(f"{name} needs {_NEEDS_REPO[name]} under $DRIFT_REPOS (default ~/drift-evals/repos); "
                           f"run `python3 fetch_repos.py`")
        raise KeyError(name)


ENVS = _Envs(ENVS)
