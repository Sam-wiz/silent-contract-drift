"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over all orders (0 for an empty iterable)."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header `id,sku,quantity,region,priority` into Orders.

    Values are taken as written (no SKU normalization, no validation; use
    validate_order for that). quantity and priority must be integers. A blank
    priority cell means 0, matching the schema default. Raises ValueError with
    the line number for a bad header or a bad integer.
    """
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty; expected header " + ",".join(CSV_HEADER))
    if [h.strip() for h in header] != CSV_HEADER:
        raise ValueError(f"bad CSV header {header!r}; expected {','.join(CSV_HEADER)}")

    orders = []
    for row in reader:
        if not row:  # skip blank lines
            continue
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        rec_id, sku, qty, region, prio = row
        try:
            quantity = int(qty)
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {qty!r}") from None
        if prio.strip() == "":
            priority = 0
        else:
            try:
                priority = int(prio)
            except ValueError:
                raise ValueError(f"line {line}: priority must be an integer, got {prio!r}") from None
        orders.append(Order(rec_id, sku, quantity, region, priority))
    return orders
