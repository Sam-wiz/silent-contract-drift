"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority.

    Columns may appear in any order, but the header must name exactly these
    five. An empty priority cell means the default, 0. Values are not
    validated here; use validate_order for that. Raises ValueError on a
    missing or wrong header, a row with the wrong number of cells, or a
    quantity/priority that is not an integer.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    fieldnames = reader.fieldnames
    if fieldnames is None:
        raise ValueError("CSV has no header row")
    if sorted(fieldnames) != sorted(CSV_HEADER):
        raise ValueError(
            f"CSV header must be {','.join(CSV_HEADER)}, got {','.join(fieldnames)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(row.get(k) is None for k in CSV_HEADER):
            raise ValueError(f"line {line}: wrong number of cells")
        try:
            quantity = int(row["quantity"])
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {row['quantity']!r}") from None
        priority_text = row["priority"].strip()
        try:
            priority = int(priority_text) if priority_text else 0
        except ValueError:
            raise ValueError(f"line {line}: priority must be an integer, got {row['priority']!r}") from None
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
