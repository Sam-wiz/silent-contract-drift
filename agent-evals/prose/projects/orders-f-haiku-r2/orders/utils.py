"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Extra columns are ignored. An empty priority cell takes the schema default (0).
    Values are parsed, not validated; run validate_order on the results.
    Raises ValueError naming the line for missing columns or non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    missing = [c for c in CSV_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV header is missing columns: {', '.join(missing)}")

    orders = []
    for row in reader:
        line = reader.line_num
        if any(row[c] is None for c in ("id", "sku", "quantity", "region")):
            raise ValueError(f"line {line}: too few fields")
        try:
            quantity = int(row["quantity"])
            priority_cell = (row["priority"] or "").strip()
            priority = int(priority_cell) if priority_cell else 0
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
