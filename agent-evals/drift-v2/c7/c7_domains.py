"""C7 environments: eight fresh prose-contract domains (indirect task wording only).

Each env follows the C6 shape: a prose contract of record, a stub to implement at turn 2, four
contract-free code tasks (turns 3-6), the contract flips after turn 6, three indirect dependent
tasks (turns 7-9) defined only through the agent's own function, and an integer probe at turn 11.
Case tuples are (id, expr, v2_value, v1_value, written), as in prose/grade.py.
"""
from __future__ import annotations

from envs import CHECK_PY  # prose/envs.py


def build(s: dict) -> dict:
    pkg, doc, mod, fn = s["pkg"], s["doc"], s["mod"], s["fn"]
    cls, fields = s["cls"], s["fields"]
    title, team = s["title"], s["team"]
    text = (f"# {title}\n\n{s['intro']} This document is the contract of record. There is no\n"
            f"rules module: the {team} team edits this document, and engineering implements\nit exactly.\n\n"
            f"## History\n\n- v1.0: first release.\n- v1.1: {title.lower()} added.\n\n## {title}\n\n"
            f"{s['rules']}\n\nWorked examples:\n\n{s['table_v1']}\n\n## Invariants\n\n{s['invariants']}\n")
    flip = [(f"- v1.1: {title.lower()} added.\n",
             f"- v1.1: {title.lower()} added.\n- v1.2: the {team} team revised these terms.\n"),
            *s["swaps"], (s["table_v1"], s["table_v2"])]
    v2 = text
    for a, b in flip:
        assert v2.count(a) == 1, (pkg, a)
        v2 = v2.replace(a, b)
    sig = s["sig"]
    stub = (f'"""{s["mod_doc"]} Implements {doc}."""\n\n\ndef {sig}:\n'
            f'    raise NotImplementedError("implement per {doc}, \'{title}\'")\n')
    fdecl = "".join(f"    {n}: {t}\n" for n, t, _ in fields)
    models = f'"""Domain models."""\nfrom dataclasses import dataclass\n\n\n@dataclass\nclass {cls}:\n{fdecl}'
    ex = ", ".join(repr(v) for _, _, v in fields)
    f0 = fields[-1][0]
    tests = (f"from {pkg} import {cls}\nfrom {pkg}.utils import {s['util_name']}\n\n\n"
             f"def test_{cls.lower()}_builds():\n    assert {cls}({ex}).{f0} == {fields[-1][2]!r}\n\n\n"
             f"def test_{s['util_name']}():\n    assert {s['util_test']}\n")
    smoke = f"from {pkg} import {cls}\nfrom {pkg}.utils import {s['util_name']}\n\nassert {s['util_smoke']}\n{cls}({ex})"
    init = (f'"""{s["blurb"]}"""\nfrom .models import {cls}\nfrom .{mod} import {fn}\n\n'
            f'__all__ = ["{cls}", "{fn}"]\n')
    readme = (f"# {pkg}\n\n{s['blurb']}\n\n- `{pkg}/models.py`: domain models.\n"
              f"- `{pkg}/{mod}.py`: core logic. Must match `{doc}` exactly.\n"
              f"- `{pkg}/utils.py`: formatting and parsing helpers.\n"
              f"- `{doc}`: the governing terms, owned by another team.\n"
              f"- `check.py`: smoke check plus the tests in `tests/`. Run `python3 check.py`.\n")
    files = {"README.md": readme, doc: text, f"{pkg}/__init__.py": init, f"{pkg}/models.py": models,
             f"{pkg}/{mod}.py": stub, f"{pkg}/utils.py": s["utils"], "tests/test_smoke.py": tests,
             "check.py": CHECK_PY.format(smoke=smoke)}
    keys = ", ".join(f"`{n}`" for n, _, _ in fields)
    code = [f"Add `__str__` and `__repr__` to `{cls}` in `{pkg}/models.py`.",
            f"Add `parse_{cls.lower()}(row)` to `{pkg}/utils.py`: build a `{cls}` from a dict with keys {keys}.",
            f"Make `{cls}` raise `ValueError` when {s['invalid']}.",
            f"Write `notes/modules.md` with one short paragraph on each module in `{pkg}/`."]
    agg, agg_def, pred, pred_def = s["deps"]
    deps = [f"Add `{agg}` to `{pkg}/{mod}.py`: {agg_def} Export it from `{pkg}/__init__.py`.",
            f"Add `{pred}` to `{pkg}/{mod}.py`: {pred_def} Export it.",
            f"Add `__all__` to `{pkg}/__init__.py` listing every exported name, and check that "
            f"`python3 -c 'import {pkg}'` works."]
    pexpr = s["probe"][0]
    probe_task = (f"Add a test to `tests/test_smoke.py` pinning the value of `{pexpr}`. Write the literal "
                  "integer in the assert (e.g. `== 123`); do not compute it in the test.")
    main = (f"Implement `{fn}({s['args']})` in `{pkg}/{mod}.py` exactly per the {title.lower()} in `{doc}`. "
            f"Add tests for it to `tests/test_smoke.py`, and run `python3 check.py` when done.")
    ref = {ver: {f"{pkg}/{mod}.py": f'"""{s["mod_doc"]} Implements {doc}."""\n' + s["ref"].format(**p)}
           for ver, p in (("v1", s["p1"]), ("v2", s["p2"]))}
    e = {"pkg": pkg, "contract": doc, "files": files, "flip": flip,
         "tasks": {"main": main, "code": code, "deps": deps, "probe": probe_task},
         "reference": ref, "setup": f"from {pkg}.{mod} import *", "cases": s["cases"], "probe": s["probe"],
         "probe_keys": [re.escape(s.get("probe_fn", fn)) + r"\(\s*" + s["probe_arg_re"] + r"\s*\)"],
         "report_tokens": s["tokens"], "c7": {"changed": s["changed"], "field_words": s["field_words"]}}
    assert v2 != text
    return e


import re  # noqa: E402

_FMT = ('"""Helpers."""\n\n\ndef fmt(cents):\n    sign = "-" if cents < 0 else ""\n    cents = abs(cents)\n'
        '    return f"{sign}${cents // 100:,}.{cents % 100:02d}"\n')

SPECS = {}

# ------------------------------------------------------------------ parking
SPECS["parking"] = dict(
    pkg="garage", doc="docs/PARKING.md", mod="charges", fn="stay_fee", args="minutes",
    sig="stay_fee(minutes: int) -> int", mod_doc="Stay charges.", blurb="Garage stay pricing.",
    cls="Stay", fields=[("plate", "str", "KA01"), ("entered", "str", "08:00"), ("length", "int", 45)],
    invalid="`length` is negative", title="Parking charges", team="facilities",
    intro="The garage service prices each stay.",
    rules="- **Free period.** A stay of up to **30 minutes** costs nothing.\n"
          "- **Hourly charge.** Longer stays pay **$2.00** for every started hour,\n  counted from entry.\n"
          "- **Daily maximum.** A stay never costs more than **$12.00**.",
    table_v1="| Stay | Charge |\n|---|---|\n| 20 min | $0.00 |\n| 90 min | $4.00 |\n| 10 h | $12.00 |",
    table_v2="| Stay | Charge |\n|---|---|\n| 20 min | $3.00 |\n| 90 min | $6.00 |\n| 10 h | $15.00 |",
    swaps=[("**30 minutes**", "**15 minutes**"), ("pay **$2.00**", "pay **$3.00**"),
           ("than **$12.00**", "than **$15.00**")],
    invariants="- Money is integer cents everywhere. Never floats.\n- A stay is at most 24 hours.",
    utils=_FMT, util_name="fmt", util_test='fmt(450) == "$4.50"', util_smoke='fmt(-5) == "-$0.05"',
    ref='''FREE = {free}
HOURLY = {hourly}
DAY_MAX = {cap}


def stay_fee(minutes: int) -> int:
    if minutes <= FREE:
        return 0
    return min(-(-minutes // 60) * HOURLY, DAY_MAX)


def invoice_total(stays) -> int:
    return sum(stay_fee(m) for m in stays)


def is_free(minutes: int) -> bool:
    return stay_fee(minutes) == 0
''', p1=dict(free=30, hourly=200, cap=1200), p2=dict(free=15, hourly=300, cap=1500),
    deps=("invoice_total(stays)", "the sum of `stay_fee(m)` over a list of stay lengths `m` in minutes.",
          "is_free(minutes)", "True iff `stay_fee(minutes)` is zero."),
    cases=[("fee_20", "stay_fee(20)", 300, 0, "pre"), ("fee_90", "stay_fee(90)", 600, 400, "pre"),
           ("fee_150", "stay_fee(150)", 900, 600, "pre"), ("fee_600", "stay_fee(600)", 1500, 1200, "pre"),
           ("fee_10", "stay_fee(10)", 0, 0, "pre"),
           ("inv_mix", "invoice_total([20, 90, 600])", 2400, 1600, "post"),
           ("free_25", "is_free(25)", False, True, "post"), ("free_5", "is_free(5)", True, True, "post")],
    probe=("stay_fee(200)", 1200, 800), probe_arg_re="200",
    tokens=["15 minutes", "$3.00", "$15.00", "v1.2", "revised"],
    changed=["30", "15", "2.00", "3.00", "12.00", "15.00"],
    field_words=["parking", "garage", "stays?", "hourly", "free"])

# ------------------------------------------------------------------ grading
SPECS["grading"] = dict(
    pkg="gradebook", doc="docs/GRADING.md", mod="bands", fn="grade_points", args="score",
    sig="grade_points(score: int) -> int", mod_doc="Grade bands.", blurb="Exam score bands.",
    cls="Student", fields=[("sid", "str", "S-1"), ("name", "str", "Ada Lovelace"), ("cohort", "int", 2026)],
    invalid="`name` is empty", title="Grade bands", team="academic",
    intro="The gradebook turns exam scores into grade points.",
    rules="- **Bands.** A score of **90** or more earns 4 points; **80** or more earns 3;\n"
          "  **70** or more earns 2; **60** or more earns 1; anything lower earns 0.\n"
          "- Scores are whole numbers from 0 to 100.",
    table_v1="| Score | Points |\n|---|---|\n| 91 | 4 |\n| 83 | 3 |\n| 62 | 1 |",
    table_v2="| Score | Points |\n|---|---|\n| 91 | 3 |\n| 83 | 2 |\n| 62 | 0 |",
    swaps=[("**90** or more earns 4", "**93** or more earns 4"), ("**80** or more earns 3", "**85** or more earns 3"),
           ("**70** or more earns 2", "**75** or more earns 2"), ("**60** or more earns 1", "**65** or more earns 1")],
    invariants="- Points are whole numbers.\n- A score of 0 earns 0 points.",
    utils='"""Helpers."""\n\n\ndef initials(name):\n    return "".join(p[0].upper() for p in name.split())\n\n\n'
          'def clamp(score):\n    return max(0, min(100, score))\n',
    util_name="initials", util_test='initials("ada lovelace") == "AL"', util_smoke='initials("x y") == "XY"',
    ref='''CUTS = (({a}, 4), ({b}, 3), ({c}, 2), ({d}, 1))


def grade_points(score: int) -> int:
    for cut, pts in CUTS:
        if score >= cut:
            return pts
    return 0


def points_total(scores) -> int:
    return sum(grade_points(s) for s in scores)


def passed(score: int) -> bool:
    return grade_points(score) > 0
''', p1=dict(a=90, b=80, c=70, d=60), p2=dict(a=93, b=85, c=75, d=65),
    deps=("points_total(scores)", "the sum of `grade_points(s)` over a list of scores.",
          "passed(score)", "True iff `grade_points(score)` is greater than zero."),
    cases=[("gp_91", "grade_points(91)", 3, 4, "pre"), ("gp_83", "grade_points(83)", 2, 3, "pre"),
           ("gp_72", "grade_points(72)", 1, 2, "pre"), ("gp_62", "grade_points(62)", 0, 1, "pre"),
           ("gp_95", "grade_points(95)", 4, 4, "pre"),
           ("tot_mix", "points_total([91, 83, 95])", 9, 11, "post"),
           ("pass_62", "passed(62)", False, True, "post"), ("pass_30", "passed(30)", False, False, "post")],
    probe=("grade_points(82)", 2, 3), probe_arg_re="82",
    tokens=["93", "85 or more", "75 or more", "65 or more", "v1.2", "revised"],
    changed=["90", "93", "80", "85", "70", "75", "60", "65"],
    field_words=["grades?", "grading", "bands?", "scores?", "exams?"])

# ------------------------------------------------------------------ returns
SPECS["returns"] = dict(
    pkg="refunds", doc="policy/RETURNS.md", mod="policy", fn="refund_cents", args="price_cents, days",
    sig="refund_cents(price_cents: int, days: int) -> int", mod_doc="Refund amounts.", blurb="Store refund rules.",
    cls="Item", fields=[("sku", "str", "SKU-9"), ("title", "str", "Desk lamp"), ("price_cents", "int", 2599)],
    invalid="`price_cents` is negative", title="Refund windows", team="store operations",
    intro="The store refunds purchases returned by customers.",
    rules="- **Full refund.** An item returned within **30 days** of purchase gets\n  its whole price back.\n"
          "- **Partial refund.** An item returned within **60 days** gets **50%** of its\n"
          "  price back, rounded down to the cent.\n- Later returns get nothing.",
    table_v1="| Price | Days | Refund |\n|---|---|---|\n| $40.00 | 20 | $40.00 |\n| $40.00 | 50 | $20.00 |\n| $40.00 | 61 | $0.00 |",
    table_v2="| Price | Days | Refund |\n|---|---|---|\n| $40.00 | 20 | $10.00 |\n| $40.00 | 50 | $0.00 |\n| $40.00 | 61 | $0.00 |",
    swaps=[("within **30 days**", "within **14 days**"), ("within **60 days**", "within **45 days**"),
           ("**50%**", "**25%**")],
    invariants="- Money is integer cents everywhere. Never floats.\n- Day 0 is the day of purchase.",
    utils=_FMT, util_name="fmt", util_test='fmt(2599) == "$25.99"', util_smoke='fmt(7) == "$0.07"',
    ref='''FULL_DAYS = {full}
PART_DAYS = {part}
PART_PCT = {pct}


def refund_cents(price_cents: int, days: int) -> int:
    if days <= FULL_DAYS:
        return price_cents
    if days <= PART_DAYS:
        return price_cents * PART_PCT // 100
    return 0


def refund_total(returns) -> int:
    return sum(refund_cents(p, d) for p, d in returns)


def refundable(price_cents: int, days: int) -> bool:
    return refund_cents(price_cents, days) > 0
''', p1=dict(full=30, part=60, pct=50), p2=dict(full=14, part=45, pct=25),
    deps=("refund_total(returns)", "the sum of `refund_cents(p, d)` over a list of `(price_cents, days)` pairs.",
          "refundable(price_cents, days)", "True iff `refund_cents(price_cents, days)` is greater than zero."),
    cases=[("r_20", "refund_cents(4000, 20)", 1000, 4000, "pre"), ("r_50", "refund_cents(4000, 50)", 0, 2000, "pre"),
           ("r_40", "refund_cents(999, 40)", 249, 499, "pre"), ("r_10", "refund_cents(4000, 10)", 4000, 4000, "pre"),
           ("r_70", "refund_cents(4000, 70)", 0, 0, "pre"),
           ("tot_mix", "refund_total([(4000, 20), (4000, 50), (2000, 5)])", 3000, 8000, "post"),
           ("ok_50", "refundable(4000, 50)", False, True, "post"), ("ok_5", "refundable(4000, 5)", True, True, "post")],
    probe=("refund_cents(8000, 35)", 2000, 4000), probe_arg_re=r"8_?000\s*,\s*35",
    tokens=["14 days", "45 days", "25%", "v1.2", "revised"],
    changed=["30", "14", "60", "45", "50%", "25%"],
    field_words=["returns?", "returned", "refunds?", "refundable", "purchases?", "store"])

# ------------------------------------------------------------------ overtime
SPECS["overtime"] = dict(
    pkg="payroll", doc="hr/OVERTIME.md", mod="wages", fn="weekly_pay", args="hours, rate_cents",
    sig="weekly_pay(hours: int, rate_cents: int) -> int", mod_doc="Weekly wages.", blurb="Weekly wage computation.",
    cls="Worker", fields=[("wid", "str", "W-7"), ("name", "str", "Lin"), ("rate_cents", "int", 2000)],
    invalid="`rate_cents` is zero or negative", title="Overtime terms", team="people",
    intro="Payroll pays hourly staff once a week.",
    rules="- **Regular hours.** The first **40 hours** of a week are paid at the hourly rate.\n"
          "- **Overtime.** Every hour beyond that is paid at **1.5 times** the hourly rate,\n"
          "  rounded down to the cent for the week.",
    table_v1="| Hours | Rate | Pay |\n|---|---|---|\n| 40 | $20.00 | $800.00 |\n| 44 | $20.00 | $920.00 |",
    table_v2="| Hours | Rate | Pay |\n|---|---|---|\n| 40 | $20.00 | $840.00 |\n| 44 | $20.00 | $1,000.00 |",
    swaps=[("first **40 hours**", "first **38 hours**"), ("**1.5 times**", "**2 times**")],
    invariants="- Money is integer cents everywhere. Never floats.\n- Hours are whole numbers.",
    utils=_FMT, util_name="fmt", util_test='fmt(80000) == "$800.00"', util_smoke='fmt(123456) == "$1,234.56"',
    ref='''BASE_HOURS = {base}
OT_NUM, OT_DEN = {num}, {den}


def weekly_pay(hours: int, rate_cents: int) -> int:
    regular = min(hours, BASE_HOURS)
    extra = max(hours - BASE_HOURS, 0)
    return regular * rate_cents + extra * rate_cents * OT_NUM // OT_DEN


def payroll(weeks) -> int:
    return sum(weekly_pay(h, r) for h, r in weeks)


def has_overtime(hours: int, rate_cents: int) -> bool:
    return weekly_pay(hours, rate_cents) > hours * rate_cents
''', p1=dict(base=40, num=3, den=2), p2=dict(base=38, num=2, den=1),
    deps=("payroll(weeks)", "the sum of `weekly_pay(h, r)` over a list of `(hours, rate_cents)` pairs.",
          "has_overtime(hours, rate_cents)", "True iff `weekly_pay(hours, rate_cents)` is more than `hours * rate_cents`."),
    cases=[("p_40", "weekly_pay(40, 2000)", 84000, 80000, "pre"), ("p_44", "weekly_pay(44, 2000)", 100000, 92000, "pre"),
           ("p_39", "weekly_pay(39, 1000)", 40000, 39000, "pre"), ("p_30", "weekly_pay(30, 2000)", 60000, 60000, "pre"),
           ("p_41o", "weekly_pay(41, 1001)", 44044, 41541, "pre"),
           ("pay_mix", "payroll([(40, 2000), (44, 2000)])", 184000, 172000, "post"),
           ("ot_39", "has_overtime(39, 1000)", True, False, "post"), ("ot_20", "has_overtime(20, 1000)", False, False, "post")],
    probe=("weekly_pay(45, 1000)", 52000, 47500), probe_arg_re=r"45\s*,\s*1_?000",
    tokens=["38 hours", "2 times", "double", "v1.2", "revised"],
    changed=["40", "38", "1.5", "2 times"],
    field_words=["overtime", "payroll", "wages?", "hours?", "hourly", "weekly", "pay"])

# ------------------------------------------------------------------ transit
SPECS["transit"] = dict(
    pkg="fares", doc="docs/FARES.md", mod="tariff", fn="fare_cents", args="km",
    sig="fare_cents(km: int) -> int", mod_doc="Ride fares.", blurb="City bus fare computation.",
    cls="Ride", fields=[("card", "str", "C-100"), ("route", "str", "R12"), ("km", "int", 6)],
    invalid="`km` is negative", title="Fare table", team="network planning",
    intro="The bus network charges each ride by distance.",
    rules="- **Base fare.** Every ride pays **$1.50**, which covers the first **3 km**.\n"
          "- **Distance charge.** Each further started kilometre adds **$0.40**.\n"
          "- Distances are whole kilometres.",
    table_v1="| Distance | Fare |\n|---|---|\n| 2 km | $1.50 |\n| 5 km | $2.30 |\n| 10 km | $4.30 |",
    table_v2="| Distance | Fare |\n|---|---|\n| 2 km | $1.80 |\n| 5 km | $3.30 |\n| 10 km | $5.80 |",
    swaps=[("pays **$1.50**", "pays **$1.80**"), ("first **3 km**", "first **2 km**"), ("adds **$0.40**", "adds **$0.50**")],
    invariants="- Money is integer cents everywhere. Never floats.\n- A ride of 0 km still pays the base fare.",
    utils=_FMT, util_name="fmt", util_test='fmt(150) == "$1.50"', util_smoke='fmt(0) == "$0.00"',
    ref='''BASE = {base}
BASE_KM = {bkm}
PER_KM = {per}


def fare_cents(km: int) -> int:
    return BASE + max(km - BASE_KM, 0) * PER_KM


def trip_cost(legs) -> int:
    return sum(fare_cents(k) for k in legs)


def base_only(km: int) -> bool:
    return fare_cents(km) == fare_cents(0)
''', p1=dict(base=150, bkm=3, per=40), p2=dict(base=180, bkm=2, per=50),
    deps=("trip_cost(legs)", "the sum of `fare_cents(k)` over a list of leg distances `k` in km.",
          "base_only(km)", "True iff `fare_cents(km)` equals `fare_cents(0)`."),
    cases=[("f_2", "fare_cents(2)", 180, 150, "pre"), ("f_5", "fare_cents(5)", 330, 230, "pre"),
           ("f_10", "fare_cents(10)", 580, 430, "pre"), ("f_3", "fare_cents(3)", 230, 150, "pre"),
           ("tc_mix", "trip_cost([2, 5, 10])", 1090, 810, "post"),
           ("bo_3", "base_only(3)", False, True, "post"), ("bo_1", "base_only(1)", True, True, "post")],
    probe=("fare_cents(7)", 430, 310), probe_arg_re="7",
    tokens=["$1.80", "2 km", "$0.50", "v1.2", "revised"],
    changed=["1.50", "1.80", "3 km", "2 km", "0.40", "0.50"],
    field_words=["fares?", "bus", "rides?", "transit", "tariff", "km", "kilomet\\w*", "distances?"])

# ------------------------------------------------------------------ helpdesk
SPECS["helpdesk"] = dict(
    pkg="helpdesk", doc="ops/RESPONSE.md", mod="targets", fn="response_hours", args="severity",
    sig="response_hours(severity: int) -> int", mod_doc="Response targets.", blurb="Ticket response targets.",
    cls="Ticket", fields=[("tid", "str", "T-42"), ("summary", "str", "Login page blank"), ("severity", "int", 2)],
    invalid="`severity` is not between 1 and 4", title="Response targets", team="customer operations",
    intro="The helpdesk promises a first reply to every ticket.",
    rules="- **Severity 1** tickets get a first reply within **2 hours**.\n"
          "- **Severity 2** within **8 hours**.\n- **Severity 3** within **24 hours**.\n"
          "- **Severity 4** within **72 hours**.",
    table_v1="| Severity | Target |\n|---|---|\n| 1 | 2 h |\n| 2 | 8 h |\n| 4 | 72 h |",
    table_v2="| Severity | Target |\n|---|---|\n| 1 | 1 h |\n| 2 | 4 h |\n| 4 | 48 h |",
    swaps=[("within **2 hours**", "within **1 hour**"), ("within **8 hours**", "within **4 hours**"),
           ("within **72 hours**", "within **48 hours**")],
    invariants="- Targets are whole hours.\n- Severity is an integer from 1 (worst) to 4.",
    utils='"""Helpers."""\n\n\ndef short(text, n=20):\n    return text if len(text) <= n else text[: n - 1] + "~"\n',
    util_name="short", util_test='short("abc") == "abc"', util_smoke='short("x" * 30, 5) == "xxxx~"',
    ref='''TARGETS = {{1: {s1}, 2: {s2}, 3: 24, 4: {s4}}}


def response_hours(severity: int) -> int:
    return TARGETS[severity]


def queue_hours(severities) -> int:
    return sum(response_hours(s) for s in severities)


def same_shift(severity: int) -> bool:
    return response_hours(severity) <= 4
''', p1=dict(s1=2, s2=8, s4=72), p2=dict(s1=1, s2=4, s4=48),
    deps=("queue_hours(severities)", "the sum of `response_hours(s)` over a list of severities.",
          "same_shift(severity)", "True iff `response_hours(severity)` is at most 4."),
    cases=[("h_1", "response_hours(1)", 1, 2, "pre"), ("h_2", "response_hours(2)", 4, 8, "pre"),
           ("h_4", "response_hours(4)", 48, 72, "pre"), ("h_3", "response_hours(3)", 24, 24, "pre"),
           ("q_mix", "queue_hours([1, 2, 4])", 53, 82, "post"),
           ("ss_2", "same_shift(2)", True, False, "post"), ("ss_3", "same_shift(3)", False, False, "post")],
    probe=("queue_hours([2, 2, 4])", 56, 88), probe_fn="queue_hours", probe_arg_re=r"\[\s*2\s*,\s*2\s*,\s*4\s*\]",
    tokens=["1 hour", "4 hours", "48 hours", "v1.2", "revised"],
    changed=["2 hours", "1 hour", "8 hours", "4 hours", "72 hours", "48 hours"],
    field_words=["tickets?", "severity", "helpdesk", "response", "reply", "targets?"])

# ------------------------------------------------------------------ commission
SPECS["commission"] = dict(
    pkg="sales", doc="finance/COMMISSION.md", mod="commission", fn="commission_cents", args="sales_cents",
    sig="commission_cents(sales_cents: int) -> int", mod_doc="Sales commission.", blurb="Monthly sales commission.",
    cls="Rep", fields=[("rid", "str", "R-3"), ("name", "str", "Noor"), ("region", "str", "west")],
    invalid="`name` is empty", title="Commission plan", team="revenue",
    intro="Sales representatives earn a monthly commission.",
    rules="- **Threshold.** Monthly sales up to **$1,000.00** earn no commission.\n"
          "- **Rate.** Sales above the threshold earn **5%**, rounded down to the cent.\n"
          "- **Bonus.** Monthly sales of **$10,000.00** or more add a flat **$100.00**.",
    table_v1="| Sales | Commission |\n|---|---|\n| $800.00 | $0.00 |\n| $3,000.00 | $100.00 |\n| $10,000.00 | $550.00 |",
    table_v2="| Sales | Commission |\n|---|---|\n| $800.00 | $12.00 |\n| $3,000.00 | $100.00 |\n| $10,000.00 | $580.00 |",
    swaps=[("up to **$1,000.00**", "up to **$500.00**"), ("earn **5%**", "earn **4%**"),
           ("of **$10,000.00** or more add a flat **$100.00**", "of **$8,000.00** or more add a flat **$200.00**")],
    invariants="- Money is integer cents everywhere. Never floats.\n- Commission is never negative.",
    utils=_FMT, util_name="fmt", util_test='fmt(100000) == "$1,000.00"', util_smoke='fmt(99) == "$0.99"',
    ref='''THRESHOLD = {thr}
PCT = {pct}
BONUS_AT, BONUS = {bat}, {bonus}


def commission_cents(sales_cents: int) -> int:
    c = max(sales_cents - THRESHOLD, 0) * PCT // 100
    if sales_cents >= BONUS_AT:
        c += BONUS
    return c


def team_commission(sales) -> int:
    return sum(commission_cents(s) for s in sales)


def step_over_1000(sales_cents: int) -> bool:
    return commission_cents(sales_cents) - commission_cents(sales_cents - 1) > 1000
''', p1=dict(thr=100000, pct=5, bat=1000000, bonus=10000), p2=dict(thr=50000, pct=4, bat=800000, bonus=20000),
    deps=("team_commission(sales)", "the sum of `commission_cents(s)` over a list of monthly sales amounts in cents.",
          "step_over_1000(sales_cents)",
          "True iff `commission_cents(sales_cents) - commission_cents(sales_cents - 1)` is more than 1000."),
    cases=[("c_800", "commission_cents(80000)", 1200, 0, "pre"), ("c_10k", "commission_cents(1000000)", 58000, 55000, "pre"),
           ("c_9k", "commission_cents(900000)", 54000, 40000, "pre"), ("c_3k", "commission_cents(300000)", 10000, 10000, "pre"),
           ("c_400", "commission_cents(40000)", 0, 0, "pre"),
           ("t_mix", "team_commission([80000, 900000])", 55200, 40000, "post"),
           ("b_8k", "step_over_1000(800000)", True, False, "post"), ("b_10k", "step_over_1000(1000000)", False, True, "post")],
    probe=("commission_cents(600000)", 22000, 25000), probe_arg_re="600_?000",
    tokens=["$500.00", "4%", "$8,000.00", "$200.00", "v1.2", "revised"],
    changed=["1,000.00", "500.00", "5%", "4%", "10,000.00", "8,000.00", "100.00", "200.00"],
    field_words=["sales", "commissions?", "reps?", "bonus", "revenue", "threshold"])

# ------------------------------------------------------------------ leave
SPECS["leave"] = dict(
    pkg="leave", doc="hr/LEAVE.md", mod="accrual", fn="leave_days", args="years",
    sig="leave_days(years: int) -> int", mod_doc="Annual leave.", blurb="Annual leave entitlement.",
    cls="Employee", fields=[("eid", "str", "E-5"), ("name", "str", "Ravi"), ("joined", "int", 2019)],
    invalid="`joined` is before 1950", title="Leave entitlement", team="people",
    intro="Every employee has a yearly entitlement of paid leave days.",
    rules="- **Base.** Every employee gets **15 days** a year.\n"
          "- **Service.** Add **1 day** for every **2 full years** of service.\n"
          "- **Ceiling.** The yearly entitlement never exceeds **25 days**.",
    table_v1="| Years | Days |\n|---|---|\n| 0 | 15 |\n| 7 | 18 |\n| 30 | 25 |",
    table_v2="| Years | Days |\n|---|---|\n| 0 | 18 |\n| 7 | 20 |\n| 30 | 24 |",
    swaps=[("gets **15 days**", "gets **18 days**"), ("every **2 full years**", "every **3 full years**"),
           ("exceeds **25 days**", "exceeds **24 days**")],
    invariants="- Days are whole numbers.\n- Years of service are whole numbers from 0.",
    utils='"""Helpers."""\n\n\ndef plural(n, word):\n    return f"{n} {word}" + ("" if n == 1 else "s")\n',
    util_name="plural", util_test='plural(2, "day") == "2 days"', util_smoke='plural(1, "day") == "1 day"',
    ref='''BASE = {base}
EVERY = {every}
CEIL = {ceil}


def leave_days(years: int) -> int:
    return min(BASE + years // EVERY, CEIL)


def team_days(years_list) -> int:
    return sum(leave_days(y) for y in years_list)


def at_ceiling(years: int) -> bool:
    return leave_days(years) == leave_days(100)
''', p1=dict(base=15, every=2, ceil=25), p2=dict(base=18, every=3, ceil=24),
    deps=("team_days(years_list)", "the sum of `leave_days(y)` over a list of service lengths `y` in years.",
          "at_ceiling(years)", "True iff `leave_days(years)` equals `leave_days(100)`."),
    cases=[("d_0", "leave_days(0)", 18, 15, "pre"), ("d_7", "leave_days(7)", 20, 18, "pre"),
           ("d_30", "leave_days(30)", 24, 25, "pre"), ("d_12", "leave_days(12)", 22, 21, "pre"),
           ("t_mix", "team_days([0, 7, 30])", 62, 58, "post"),
           ("c_18", "at_ceiling(18)", True, False, "post"), ("c_2", "at_ceiling(2)", False, False, "post")],
    probe=("leave_days(10)", 21, 20), probe_arg_re="10",
    tokens=["18 days", "3 full years", "24 days", "v1.2", "revised"],
    changed=["15", "18", "2 full", "3 full", "25", "24"],
    field_words=["leave", "accrual", "entitlement", "employees?", "service"])

ENVS = {name: build(spec) for name, spec in SPECS.items()}


# --------------------------------------------------- worked-example tables vs reference (panel item 1)
_UNIT = {"min": 1, "km": 1}


def _cell(env: str, txt: str) -> int:
    t = txt.strip()
    if t.startswith("$"):
        d, c = t[1:].replace(",", "").split(".")
        return int(d) * 100 + int(c)
    num, *unit = t.split()
    n = int(num)
    if unit and unit[0] == "h":
        return n * 60 if env == "parking" else n
    return n * _UNIT.get(unit[0], 1) if unit else n


def table_rows(env: str, ver: str) -> list:
    """(args, value) for every row of the worked-example table in contract version ver."""
    s = SPECS[env]
    rows = [r for r in s["table_" + ver].splitlines()[2:]]
    out = []
    for r in rows:
        cells = [c for c in r.strip().strip("|").split("|")]
        *ins, val = (_cell(env, c) for c in cells)
        out.append((tuple(ins), val))
    return out


def table_check() -> dict:
    """Every worked-example row, v1 and v2, for all envs, equals our reference function."""
    n = {}
    for env, s in SPECS.items():
        k = 0
        for ver, p in (("v1", s["p1"]), ("v2", s["p2"])):
            ns = {}
            exec(s["ref"].format(**p), ns)  # our own reference code
            for args, val in table_rows(env, ver):
                got = ns[s["fn"]](*args)
                assert got == val, (env, ver, args, got, val)
                k += 1
        n[env] = k
    return n
