"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are not validated here; use `validate_order` for that. An empty
    priority cell takes the schema default of 0. Raises ValueError with the
    line number for a bad header, a malformed row, or a non-integer quantity
    or priority.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None or [f.strip() for f in reader.fieldnames] != CSV_HEADER:
        raise ValueError(f"expected CSV header {','.join(CSV_HEADER)}, got {reader.fieldnames!r}")
    reader.fieldnames = CSV_HEADER

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(v is None for v in row.values()):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] != "" else 0
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from None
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
