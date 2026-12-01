"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text (header `id,sku,quantity,region,priority`) into Orders.

    Values are taken as written: no SKU normalisation and no validation, so
    run validate_order on the results. A blank priority becomes 0. Raises
    ValueError on a wrong header, a malformed row, or a non-integer
    quantity/priority.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None or [h.strip() for h in header] != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}")
    orders = []
    for row in reader:
        if not row:  # skip blank lines
            continue
        line = reader.line_num
        if len(row) != len(CSV_FIELDS):
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} fields, got {len(row)}")
        id_, sku, qty, region, prio = row
        try:
            quantity = int(qty)
            priority = int(prio) if prio.strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, quantity, region, priority))
    return orders
