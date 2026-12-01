"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Only parses: values are not validated (use validate_order for that).
    quantity and priority are converted to int; an empty priority cell takes
    the schema default of 0. Raises ValueError on a bad header or a
    non-integer quantity/priority, with the line number.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    if set(reader.fieldnames) != set(CSV_FIELDS) or len(reader.fieldnames) != len(CSV_FIELDS):
        raise ValueError(
            f"CSV header must be exactly {','.join(CSV_FIELDS)}, got {','.join(reader.fieldnames)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
        except (TypeError, ValueError):
            raise ValueError(f"line {line}: quantity must be an integer, got {row['quantity']!r}") from None
        priority_text = (row["priority"] or "").strip()
        try:
            priority = int(priority_text) if priority_text else 0
        except ValueError:
            raise ValueError(f"line {line}: priority must be an integer, got {row['priority']!r}") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
