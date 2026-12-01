"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace stripped and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over all orders (0 for none)."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    An empty priority cell takes the schema default of 0. Values are not
    validated here; use validate_order for that. Raises ValueError on a
    missing or wrong header, or on a non-integer quantity or priority.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None or tuple(reader.fieldnames) != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}, got {reader.fieldnames}")

    orders = []
    for line_no, row in enumerate(reader, start=2):
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] else 0
        except ValueError as exc:
            raise ValueError(f"line {line_no}: {exc}") from None
        orders.append(
            Order(row["id"], row["sku"], quantity, row["region"], priority)
        )
    return orders
