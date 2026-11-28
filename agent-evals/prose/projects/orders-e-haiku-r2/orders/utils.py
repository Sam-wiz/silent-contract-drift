"""Helpers."""
import csv
import io
import re
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")
_INT_RE = re.compile(r"[+-]?\d+")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def _parse_int(value: str, column: str, line: int) -> int:
    """Parse a CSV cell as an int, ignoring surrounding whitespace.

    Raises ValueError, naming the column and line, if the cell is not an
    optionally signed run of digits.
    """
    text = value.strip()
    if not _INT_RE.fullmatch(text):
        raise ValueError(f"line {line}: {column} must be an integer, got {value!r}")
    return int(text)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Parsing only: text values are kept exactly as written (no stripping or
    upper-casing), and business rules are not applied. Call validate_order on
    the results. A blank priority cell means the model default, 0. Raises
    ValueError on a bad header or a non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    if set(reader.fieldnames) != set(CSV_COLUMNS) or len(reader.fieldnames) != len(CSV_COLUMNS):
        raise ValueError(
            f"header must be {','.join(CSV_COLUMNS)}, got {','.join(reader.fieldnames)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        priority_cell = row["priority"]
        priority = 0 if priority_cell.strip() == "" else _parse_int(priority_cell, "priority", line)
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=_parse_int(row["quantity"], "quantity", line),
                region=row["region"],
                priority=priority,
            )
        )
    return orders
