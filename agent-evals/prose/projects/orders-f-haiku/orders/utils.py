"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` over ``orders``."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders.

    Values are not validated here; pass the results to ``validate_order``.
    A blank ``priority`` cell takes the schema default of 0. Raises
    ``ValueError`` with the line number for a bad header, a row with the wrong
    number of fields, or a non-integer quantity or priority.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty; expected header " + ",".join(CSV_HEADER))
    if header != CSV_HEADER:
        raise ValueError(f"bad CSV header {header!r}; expected {CSV_HEADER!r}")

    orders = []
    for row in reader:
        line = reader.line_num
        if not row:
            continue  # skip blank lines
        if len(row) != len(CSV_HEADER):
            raise ValueError(
                f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}"
            )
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
                raise ValueError(
                    f"line {line}: priority must be an integer, got {priority!r}"
                ) from None
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
