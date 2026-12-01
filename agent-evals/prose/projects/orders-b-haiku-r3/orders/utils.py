"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Parsing only: values are not range-checked here (use validate_order for that).
    Raises ValueError on a bad header, a row with the wrong number of fields, or a
    quantity/priority that is not an integer.
    """
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty; expected a header row") from None
    if header != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}, got {','.join(header)}")

    orders = []
    for line_no, row in enumerate(reader, start=2):
        if not row:
            continue  # blank line
        if len(row) != len(CSV_FIELDS):
            raise ValueError(f"line {line_no}: expected {len(CSV_FIELDS)} fields, got {len(row)}")
        record = dict(zip(CSV_FIELDS, row))
        try:
            quantity = int(record["quantity"])
            priority = int(record["priority"])
        except ValueError:
            raise ValueError(f"line {line_no}: quantity and priority must be integers") from None
        orders.append(Order(record["id"], record["sku"], quantity, record["region"], priority))
    return orders
