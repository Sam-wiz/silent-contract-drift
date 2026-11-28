"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over `orders`, which may be any iterable of Order."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority into Orders.

    Text cells are kept as written, so validate_order can judge them. quantity
    and priority must be integers (surrounding spaces are allowed). An empty
    priority means the default, 0. Raises ValueError with the line number for a
    missing or different header, a short or long row, or a non-integer count.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = [cell.strip() for cell in next(reader)]
    except StopIteration:
        raise ValueError("CSV is empty; expected header " + ",".join(CSV_HEADER)) from None
    if header != CSV_HEADER:
        raise ValueError(f"line 1: expected header {','.join(CSV_HEADER)}, got {','.join(header)}")

    orders = []
    for row in reader:
        line = reader.line_num
        if not row:
            continue  # blank line
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} columns, got {len(row)}")
        record = dict(zip(CSV_HEADER, row))
        try:
            quantity = int(record["quantity"])
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {record['quantity']!r}") from None
        priority_text = record["priority"].strip()
        try:
            priority = int(priority_text) if priority_text else 0
        except ValueError:
            raise ValueError(f"line {line}: priority must be an integer, got {record['priority']!r}") from None
        orders.append(Order(record["id"], record["sku"], quantity, record["region"], priority))
    return orders
