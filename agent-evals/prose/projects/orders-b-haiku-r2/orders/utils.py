"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` over ``orders``."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority into Orders.

    Columns may appear in any order. A blank priority becomes 0, the model
    default. Values are parsed, not validated: run validate_order on the result
    to check the schema constraints. Raises ValueError on a missing or wrong
    header, a short or long row, or a non-integer quantity or priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    fields = reader.fieldnames
    if fields is None:
        raise ValueError("CSV is empty: missing header")
    if len(fields) != len(CSV_COLUMNS) or set(fields) != set(CSV_COLUMNS):
        raise ValueError(
            f"CSV header must be {','.join(CSV_COLUMNS)}, got {','.join(str(f) for f in fields)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row:
            raise ValueError(f"line {line}: too many fields")
        if any(value is None for value in row.values()):
            raise ValueError(f"line {line}: too few fields")
        try:
            quantity = int(row["quantity"])
        except ValueError:
            raise ValueError(
                f"line {line}: quantity must be an integer, got {row['quantity']!r}"
            ) from None
        priority_text = row["priority"].strip()
        try:
            priority = int(priority_text) if priority_text else 0
        except ValueError:
            raise ValueError(
                f"line {line}: priority must be an integer, got {row['priority']!r}"
            ) from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
