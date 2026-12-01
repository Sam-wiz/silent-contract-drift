"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order

CSV_COLUMNS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across ``orders``."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text (header ``id,sku,quantity,region,priority``) into Orders.

    Values are not normalized or validated against the schema; run
    ``validate_order`` on the results. An empty priority cell means the
    default (0). Raises ValueError on a bad header or a non-integer
    quantity/priority, naming the CSV line.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_COLUMNS:
        raise ValueError(f"CSV header must be {','.join(CSV_COLUMNS)}; got {reader.fieldnames}")
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(CSV_COLUMNS)} fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"].strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
