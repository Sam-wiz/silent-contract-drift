"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across ``orders``; 0 for an empty iterable."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with the header ``id,sku,quantity,region,priority``.

    Returns a list of ``Order`` objects. Columns may appear in any order, but
    the header must contain exactly these five columns. Values are not
    stripped, and ``quantity`` and ``priority`` must be integer literals.
    Range and region checks are left to ``orders.validate.validate_order``.

    Raises ``ValueError`` on a missing or unexpected header column, or on a
    non-integer ``quantity`` or ``priority``. The message names the line.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    header = reader.fieldnames or []
    if sorted(header) != sorted(CSV_FIELDS):
        raise ValueError(
            f"CSV header must be exactly {','.join(CSV_FIELDS)}, got {','.join(header)}"
        )

    orders = []
    for row in reader:
        # DictReader's line_num counts physical lines, which is what users see.
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
        except ValueError:
            raise ValueError(f"line {line}: quantity must be an integer, got {row['quantity']!r}") from None
        try:
            priority = int(row["priority"])
        except ValueError:
            raise ValueError(f"line {line}: priority must be an integer, got {row['priority']!r}") from None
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
