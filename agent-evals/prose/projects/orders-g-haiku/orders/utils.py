"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across ``orders``."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders.

    Columns may appear in any order, but the header must name exactly these
    five columns. ``quantity`` and ``priority`` are parsed as integers; an empty
    ``priority`` takes the ``Order`` default of 0. Field values are otherwise
    kept as given, so use ``validate_order`` to check them against the schema.

    Raises ValueError naming the line for a bad header, a missing field or a
    non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    header = reader.fieldnames
    if header is None or set(header) != set(CSV_COLUMNS) or len(header) != len(CSV_COLUMNS):
        raise ValueError(
            f"CSV header must be {','.join(CSV_COLUMNS)}, got {','.join(header or [])}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        values = {}
        for column in CSV_COLUMNS:
            value = row.get(column)
            if value is None:
                raise ValueError(f"line {line}: missing field {column!r}")
            values[column] = value
        for column in ("quantity", "priority"):
            if column == "priority" and values[column] == "":
                values[column] = "0"
            try:
                values[column] = int(values[column])
            except ValueError:
                raise ValueError(
                    f"line {line}: {column} must be an integer, got {values[column]!r}"
                ) from None
        orders.append(Order(**values))
    return orders
