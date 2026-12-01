"""Helpers."""
from typing import Iterable, List
import csv
import io

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    A blank priority becomes 0. Values are not normalized or validated against
    the schema (use validate_order for that); non-integer quantity/priority
    raise ValueError naming the CSV line.
    """
    reader = csv.DictReader(io.StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}, got {reader.fieldnames}")
    orders: List[Order] = []
    for row in reader:
        try:
            orders.append(
                Order(
                    id=row["id"],
                    sku=row["sku"],
                    quantity=int(row["quantity"]),
                    region=row["region"],
                    priority=int(row["priority"]) if row["priority"] not in (None, "") else 0,
                )
            )
        except (ValueError, TypeError) as e:
            raise ValueError(f"line {reader.line_num}: {e}") from None
    return orders
