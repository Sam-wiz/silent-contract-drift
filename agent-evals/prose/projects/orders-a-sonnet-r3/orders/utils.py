"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are kept as given (no stripping or case-folding); run
    `validate_order` on the results. A blank priority means the default (0).
    Raises ValueError for a bad header or a non-integer quantity/priority,
    naming the CSV line.
    """
    reader = csv.DictReader(io.StringIO(text))
    missing = [f for f in CSV_FIELDS if f not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"missing CSV columns: {', '.join(missing)}")
    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] not in (None, "") else 0
        except (TypeError, ValueError):
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
