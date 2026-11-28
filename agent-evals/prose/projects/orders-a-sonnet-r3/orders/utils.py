"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters upper-cased.

    Note that this can change the SKU's length, which db/schema.sql checks.
    """
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are passed through as-is (no SKU normalisation); run validate_order
    on the results. A blank priority means the default (0). Raises ValueError
    on a wrong header, a short/long row, or a non-integer quantity/priority.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None or [h.strip() for h in header] != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}")
    orders = []
    for row in reader:
        if not row:
            continue
        line = reader.line_num
        if len(row) != len(CSV_FIELDS):
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} fields, got {len(row)}")
        id_, sku, quantity, region, priority = row
        try:
            qty = int(quantity)
            pri = int(priority) if priority.strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, qty, region, pri))
    return orders
