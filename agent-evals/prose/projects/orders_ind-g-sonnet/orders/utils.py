"""Helpers."""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, List

if TYPE_CHECKING:
    from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantity across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    A blank priority takes the default (0). Parsing does not validate against
    the schema; run validate_order on the results. Raises ValueError on a bad
    header, a missing field, or a non-integer quantity/priority.
    """
    import csv
    import io

    from .models import Order

    expected = ["id", "sku", "quantity", "region", "priority"]
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None or [h.strip() for h in header] != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}")

    orders = []
    for lineno, row in enumerate(reader, start=2):
        if not row or all(not c.strip() for c in row):
            continue
        if len(row) != len(expected):
            raise ValueError(f"line {lineno}: expected {len(expected)} fields, got {len(row)}")
        id_, sku, quantity, region, priority = row
        try:
            qty = int(quantity.strip())
            pri = int(priority.strip()) if priority.strip() else 0
        except ValueError:
            raise ValueError(f"line {lineno}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, qty, region.strip(), pri))
    return orders
