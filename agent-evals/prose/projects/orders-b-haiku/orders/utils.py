"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    quantity and priority are converted to int; an empty priority takes the
    schema default of 0. Values are not validated here; run validate_order on
    the result. Raises ValueError naming the line when the header is wrong or a
    number cannot be parsed.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty; expected a header row") from None
    if header != CSV_HEADER:
        raise ValueError(f"CSV header must be {','.join(CSV_HEADER)}, got {','.join(header)}")

    orders = []
    for row in reader:
        if not row:  # skip blank lines
            continue
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        order_id, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {quantity!r}") from None
        if priority.strip() == "":
            priority = 0
        else:
            try:
                priority = int(priority)
            except ValueError:
                raise ValueError(f"line {line}: priority must be an integer, got {priority!r}") from None
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
