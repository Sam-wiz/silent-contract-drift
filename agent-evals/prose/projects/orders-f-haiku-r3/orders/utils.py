"""Helpers."""
from __future__ import annotations

import csv
import io
from typing import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over all `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header `id,sku,quantity,region,priority` into Orders.

    Only parses: field values are kept as given (no stripping or normalizing)
    and are not validated. Pass the results through `validate_order` to check
    them. Raises ValueError with the line number on a malformed header or row.
    Empty input, or a header with no rows, returns an empty list.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    if list(reader.fieldnames) != list(CSV_COLUMNS):
        raise ValueError(
            f"CSV header must be {','.join(CSV_COLUMNS)}, got {','.join(reader.fieldnames)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(row[c] is None for c in CSV_COLUMNS):
            raise ValueError(f"line {line}: expected {len(CSV_COLUMNS)} fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except ValueError:
            raise ValueError(
                f"line {line}: quantity and priority must be integers, "
                f"got {row['quantity']!r} and {row['priority']!r}"
            ) from None
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=quantity,
                region=row["region"],
                priority=priority,
            )
        )
    return orders
