"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Values are not validated here; use validate_order for that. Raises
    ValueError if the header is not exactly those columns, or if quantity or
    priority is not an integer (the message includes the line number).
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(CSV_FIELDS):
        raise ValueError(f"CSV header must be exactly {','.join(CSV_FIELDS)}, got {reader.fieldnames}")

    orders = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"line {reader.line_num}: wrong number of fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from None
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
