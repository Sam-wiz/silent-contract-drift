"""Helpers."""
import csv
import io
import re
from collections.abc import Iterable

from .models import Order

ORDER_CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]
_INT_RE = re.compile(r"-?\d+")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across all `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    A leading byte-order mark is ignored. A blank `priority` cell means 0.
    Fields are not validated here; pass the result through `validate_order`
    before inserting. Raises ValueError with the line number for a bad header,
    a malformed row, or a non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if reader.fieldnames is None or list(reader.fieldnames) != ORDER_CSV_HEADER:
        raise ValueError(
            f"expected header {','.join(ORDER_CSV_HEADER)}, got {reader.fieldnames!r}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(row[name] is None for name in ORDER_CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(ORDER_CSV_HEADER)} fields")
        try:
            quantity = _parse_int(row["quantity"], "quantity")
            priority_text = row["priority"].strip()
            priority = _parse_int(priority_text, "priority") if priority_text else 0
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from None
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=quantity,
                region=row["region"],
                priority=priority,
            )
        )
    return orders


def _parse_int(text: str, field: str) -> int:
    """Parse `text` as a base-10 integer, allowing surrounding whitespace.

    `field` names the column in the error message. Raises ValueError if the
    text is not an optional minus sign followed by digits.
    """
    stripped = text.strip()
    if not _INT_RE.fullmatch(stripped):
        raise ValueError(f"{field} must be an integer, got {text!r}")
    return int(stripped)
