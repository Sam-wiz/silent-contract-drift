"""Helpers."""
import csv
import io
import re
from collections.abc import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]
_INT_RE = re.compile(r"-?\d+")


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` over all ``orders``."""
    return sum(o.quantity for o in orders)


def _parse_int(value: str, field: str, line_no: int) -> int:
    """Parse ``value`` (whitespace allowed) as an integer.

    ``field`` and ``line_no`` are only used in the error message. Raises
    ``ValueError`` if ``value`` is not an optionally negative run of digits.
    """
    text = value.strip()
    if not _INT_RE.fullmatch(text):
        raise ValueError(f"line {line_no}: {field} must be an integer, got {value!r}")
    return int(text)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders.

    Values are taken as written (sku is not normalized). ``quantity`` and
    ``priority`` must be integers; a blank ``priority`` defaults to 0, matching
    the schema default. Parsing does not validate business rules: pass the
    results through ``validate_order`` for that. Raises ``ValueError`` on a
    missing or wrong header, a short or long row, or a non-integer field.
    """
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is empty: expected header " + ",".join(CSV_HEADER)) from None
    if [h.strip() for h in header] != CSV_HEADER:
        raise ValueError(f"unexpected CSV header {header!r}, expected {CSV_HEADER!r}")

    orders = []
    for row in reader:
        line_no = reader.line_num
        if not row:
            continue  # skip blank lines
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line_no}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        order_id, sku, quantity, region, priority = row
        orders.append(
            Order(
                id=order_id,
                sku=sku,
                quantity=_parse_int(quantity, "quantity", line_no),
                region=region,
                priority=_parse_int(priority, "priority", line_no) if priority.strip() else 0,
            )
        )
    return orders
