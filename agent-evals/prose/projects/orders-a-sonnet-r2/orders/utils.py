"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over `orders`."""
    return sum(o.quantity for o in orders)


CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text (header `id,sku,quantity,region,priority`) into Orders.

    Values are kept as given (no stripping or case changes) so validate_order
    sees what would reach the database. quantity and priority are converted
    with int(); an empty priority means the default (0). Raises ValueError on
    a wrong header, a malformed row, or a non-integer quantity/priority.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header != CSV_HEADER:
        raise ValueError(f"expected header {','.join(CSV_HEADER)}, got {header!r}")
    orders = []
    for row in reader:
        if not row:
            continue
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        id_, sku, quantity, region, priority = row
        try:
            qty = int(quantity)
            prio = int(priority) if priority != "" else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, qty, region, prio))
    return orders
