"""Helpers."""
from __future__ import annotations

import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities of all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority.

    quantity and priority are converted to int; an empty priority defaults to
    0. Values are otherwise kept as written. Business rules (SKU length, allowed
    regions, quantity range) are not checked here; run validate_order on the
    result for that. Raises ValueError on a bad header, a missing or
    non-integer quantity/priority, or a row with the wrong number of fields.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty; expected header " + ",".join(CSV_HEADER))
    if header != CSV_HEADER:
        raise ValueError(f"CSV header must be {','.join(CSV_HEADER)}, got {','.join(header)}")

    orders = []
    for row in reader:
        if not row:
            continue
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        order_id, sku, quantity, region, priority = row
        orders.append(
            Order(
                id=order_id,
                sku=sku,
                quantity=_int_field("quantity", quantity, line),
                region=region,
                priority=_int_field("priority", priority, line) if priority != "" else 0,
            )
        )
    return orders


def _int_field(name: str, value: str, line: int) -> int:
    """Convert a CSV cell to int, raising ValueError that names the field and line."""
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"line {line}: {name} must be an integer, got {value!r}") from None
