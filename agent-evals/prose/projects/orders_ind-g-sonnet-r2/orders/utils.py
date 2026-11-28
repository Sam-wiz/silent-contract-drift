"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Quantity and priority become ints; an empty priority means the default (0).
    Other fields are kept exactly as written (no stripping or case folding),
    so validate_order sees what would reach the database. Parsing does not
    validate; call validate_order on each result. Raises ValueError on a
    wrong header, a malformed row, or a non-integer quantity/priority.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None or [h.strip() for h in header] != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}")
    orders = []
    for row in reader:
        if not row:  # blank line
            continue
        line = reader.line_num
        if len(row) != len(CSV_FIELDS):
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} fields, got {len(row)}")
        id_, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
            priority = int(priority) if priority.strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, quantity, region, priority))
    return orders


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders (0 if none)."""
    return sum(o.quantity for o in orders)
