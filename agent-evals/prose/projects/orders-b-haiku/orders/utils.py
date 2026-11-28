"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority``.

    Text values are kept exactly as written (no trimming or normalizing); run
    validate_order on the results to check them. ``quantity`` and ``priority``
    must be integers, and an empty ``priority`` cell means the default 0.
    Columns may appear in any order. Raises ValueError on a missing column or
    a bad integer, naming the line.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    missing = [c for c in CSV_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV header is missing column(s): {', '.join(missing)}")

    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
        except (TypeError, ValueError):
            raise ValueError(f"line {line}: quantity must be an integer, got {row['quantity']!r}") from None
        priority_text = (row["priority"] or "").strip()
        if priority_text:
            try:
                priority = int(priority_text)
            except ValueError:
                raise ValueError(f"line {line}: priority must be an integer, got {priority_text!r}") from None
        else:
            priority = 0
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and letters uppercased.

    Does not check length or characters; use validate_order for that.
    """
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across ``orders`` (0 for an empty iterable)."""
    return sum(o.quantity for o in orders)
