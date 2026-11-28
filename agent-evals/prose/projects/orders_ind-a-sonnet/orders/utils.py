"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are taken as-is (no stripping or case changes) so validate_order
    sees exactly what was supplied. An empty priority means the default, 0.
    Raises ValueError on a bad header, a wrong field count, or a non-integer
    quantity/priority. It does not check the schema's range constraints; use
    validate_order for that.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}, got {reader.fieldnames}")
    orders = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"line {reader.line_num}: wrong number of fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] != "" else 0
        except ValueError:
            raise ValueError(f"line {reader.line_num}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
