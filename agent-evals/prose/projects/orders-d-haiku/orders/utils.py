"""Helpers."""
from __future__ import annotations

import csv
import io
from typing import Iterable

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are taken as-is except quantity and priority, which are converted
    to int. An empty priority cell uses the schema default of 0. Field values
    are not validated here; pass the results through validate_order.

    Raises ValueError if the header is wrong or a row cannot be parsed.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None or list(reader.fieldnames) != CSV_FIELDS:
        raise ValueError(
            f"expected header {','.join(CSV_FIELDS)}, got {','.join(reader.fieldnames or [])}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        try:
            priority_text = row["priority"]
            orders.append(
                Order(
                    id=row["id"],
                    sku=row["sku"],
                    quantity=int(row["quantity"]),
                    region=row["region"],
                    priority=int(priority_text) if priority_text != "" else 0,
                )
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"line {line}: {exc}") from exc
    return orders
