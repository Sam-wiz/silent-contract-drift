"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Columns may appear in any order. Cell values are not validated here; use
    validate_order for that. An empty priority cell takes Order's default of 0.
    Raises ValueError on a wrong header or a non-integer quantity/priority.
    """
    if not text.strip():
        return []
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or set(reader.fieldnames) != set(CSV_COLUMNS):
        raise ValueError(
            f"CSV header must be exactly {','.join(CSV_COLUMNS)}, got {reader.fieldnames!r}"
        )

    orders = []
    for line_no, row in enumerate(reader, start=2):  # line 1 is the header
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"line {line_no}: wrong number of fields")
        try:
            priority_cell = row["priority"].strip()
            orders.append(
                Order(
                    id=row["id"],
                    sku=row["sku"],
                    quantity=int(row["quantity"]),
                    region=row["region"],
                    priority=int(priority_cell) if priority_cell else 0,
                )
            )
        except ValueError as exc:
            raise ValueError(f"line {line_no}: {exc}") from exc
    return orders
