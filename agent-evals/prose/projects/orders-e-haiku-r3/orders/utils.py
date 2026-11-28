"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return sku with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantity over orders. Consumes a one-shot iterable."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Text fields are taken verbatim. quantity and priority are converted with
    int(). A blank priority means the schema default, 0. Blank lines are
    skipped. Raises ValueError for a missing or different header, a row with
    the wrong number of fields, or a non-integer quantity or priority. This
    does not check the schema rules; use validate_order for that.
    """
    rows = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(rows)
    except StopIteration:
        raise ValueError("CSV is empty; expected header " + ",".join(CSV_HEADER)) from None
    if header != CSV_HEADER:
        raise ValueError(f"CSV header must be {','.join(CSV_HEADER)}; got {','.join(header)}")

    orders = []
    for fields in rows:
        line = rows.line_num
        if not fields:
            continue
        if len(fields) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(fields)}")
        order_id, sku, quantity, region, priority = fields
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
