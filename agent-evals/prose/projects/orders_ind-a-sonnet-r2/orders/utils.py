"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Fields are taken as written (no stripping or case-folding) so that
    `validate_order` sees what would reach the database. A blank priority
    means the default (0). Raises ValueError on a wrong header, a wrong number
    of columns, or a non-integer quantity/priority. Does not validate ranges.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header != CSV_HEADER:
        raise ValueError(f"CSV header must be {','.join(CSV_HEADER)}")

    orders: List[Order] = []
    for row in reader:
        if not row:  # blank line
            continue
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} columns, got {len(row)}")
        id_, sku, quantity, region, priority = row
        try:
            qty = int(quantity)
            prio = int(priority) if priority != "" else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, qty, region, prio))
    return orders


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters upper-cased.

    Note that `validate_order` checks values as given, so normalize before
    validating if the normalized form is what will be stored.
    """
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over `orders` (0 for an empty iterable)."""
    return sum(o.quantity for o in orders)
