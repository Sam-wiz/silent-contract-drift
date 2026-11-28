"""Helpers."""
from __future__ import annotations

import csv
import io
import re
from collections.abc import Iterable, Mapping

from .models import Order
from .validate import PRIORITY_DEFAULT, validate_order

CSV_HEADER = ("id", "sku", "quantity", "region", "priority")
_INT_CELL = re.compile(r"[+-]?[0-9]+")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over `orders`."""
    return sum(o.quantity for o in orders)


def _parse_int_cell(
    row: Mapping[str | None, str | None], name: str, errors: list[str]
) -> int | None:
    """Parse the `name` cell of a CSV row as an integer.

    Surrounding whitespace is ignored. A missing or non-integer cell appends a
    message to `errors` and returns None.
    """
    raw = row.get(name)
    if raw is None:
        errors.append(f"{name} is missing")
        return None
    text = raw.strip()
    if not _INT_CELL.fullmatch(text):
        errors.append(f"{name} must be an integer, got {raw!r}")
        return None
    return int(text)


def _order_from_row(
    row: Mapping[str | None, str | None],
) -> tuple[Order | None, list[str]]:
    """Parse one CSV row into an Order.

    Returns `(None, errors)` if any cell is missing or malformed. Otherwise
    returns `(order, errors)`, where `errors` is what `validate_order` reports
    for the built order. An empty list means the order is valid.
    """
    errors = []
    if None in row:
        errors.append("has more fields than the header")

    order_id = row.get("id")
    sku = row.get("sku")
    region = row.get("region")
    for name, value in (("id", order_id), ("sku", sku), ("region", region)):
        if value is None:
            errors.append(f"{name} is missing")

    quantity = _parse_int_cell(row, "quantity", errors)

    # An empty priority cell means "omitted", which takes the column default of 0.
    raw_priority = row.get("priority")
    if raw_priority is not None and raw_priority.strip() == "":
        priority = PRIORITY_DEFAULT
    else:
        priority = _parse_int_cell(row, "priority", errors)

    if errors:
        return None, errors

    order = Order(order_id, sku, quantity, region, priority)
    return order, validate_order(order)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Columns may appear in any order, but the set must be exactly the header
    above. Every row is validated with `validate_order`. If anything is wrong,
    raises ValueError listing all bad rows with their line numbers. Nothing is
    returned unless every row is valid.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None:
        raise ValueError(f"CSV is empty; expected header {','.join(CSV_HEADER)}")
    if sorted(reader.fieldnames) != sorted(CSV_HEADER):
        raise ValueError(
            f"CSV header must be {','.join(CSV_HEADER)}, got {','.join(reader.fieldnames)}"
        )

    orders = []
    problems = []
    for row in reader:
        line = reader.line_num
        order, errors = _order_from_row(row)
        if errors:
            problems.append(f"line {line}: " + "; ".join(errors))
        else:
            orders.append(order)

    if problems:
        raise ValueError("invalid order rows: " + " | ".join(problems))
    return orders
