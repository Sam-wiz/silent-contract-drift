"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities of all orders. Consumes the iterable once."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Fields are passed through as written, except quantity and priority, which
    are converted to int. An empty priority cell takes the schema default, 0.
    Raises ValueError naming the line for a bad header or an unparseable number.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_HEADER:
        raise ValueError(f"CSV header must be {','.join(CSV_HEADER)}, got {reader.fieldnames}")

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields")
        try:
            quantity = int(row["quantity"])
            priority_text = (row["priority"] or "").strip()
            priority = int(priority_text) if priority_text else 0
        except (TypeError, ValueError) as exc:
            raise ValueError(f"line {line}: {exc}") from exc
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
