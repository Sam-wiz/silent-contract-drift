"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and letters uppercased.

    This is a display/lookup helper only. It is not what ``validate_order``
    checks, because the database stores the raw SKU.
    """
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` over ``orders``.

    Accepts any iterable of objects with an integer ``quantity``; it is
    consumed once. An empty iterable gives 0.
    """
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders.

    Text values are kept as given (no trimming), so validation sees the raw
    SKU. ``quantity`` and ``priority`` are converted to int; an empty
    ``priority`` cell takes the schema default of 0. Fully blank lines are
    skipped. Rows are parsed only, not validated: use ``validate_order``.

    Raises ``ValueError`` (with the line number) for a wrong header, a row
    with the wrong number of fields, or a non-integer quantity or priority.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty: expected header " + ",".join(CSV_FIELDS))
    if header != CSV_FIELDS:
        raise ValueError(
            f"CSV header must be {','.join(CSV_FIELDS)}, got {','.join(header)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if not row:
            continue
        if len(row) != len(CSV_FIELDS):
            raise ValueError(
                f"line {line}: expected {len(CSV_FIELDS)} fields, got {len(row)}"
            )
        order_id, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {quantity!r}")
        if priority == "":
            priority = 0
        else:
            try:
                priority = int(priority)
            except ValueError:
                raise ValueError(
                    f"line {line}: priority must be an integer, got {priority!r}"
                )
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
