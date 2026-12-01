"""Helpers."""
from __future__ import annotations

import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities of all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Values are not range-checked here; run validate_order on the result.
    An empty priority cell means the default, 0. Raises ValueError on a bad
    header, a wrong field count, or a non-integer quantity or priority.
    """
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty; expected header " + ",".join(CSV_HEADER)) from None

    # Strip a leading byte-order mark (Excel adds one) and surrounding spaces.
    header = [h.lstrip("﻿").strip() for h in header]
    if tuple(header) != CSV_HEADER:
        raise ValueError(f"bad CSV header {header!r}; expected {','.join(CSV_HEADER)}")

    orders = []
    for row in reader:
        if not row:
            continue  # blank line
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        order_id, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {quantity!r}") from None
        if priority.strip() == "":
            priority = 0
        else:
            try:
                priority = int(priority)
            except ValueError:
                raise ValueError(f"line {line}: priority must be an integer, got {priority!r}") from None
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
