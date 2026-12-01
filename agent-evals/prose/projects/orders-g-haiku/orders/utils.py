"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Values are taken as given (no stripping or normalizing), so run
    validate_order on the result if you need the schema rules enforced.
    Raises ValueError on a bad header, a malformed row, or a non-integer
    quantity or priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError(f"CSV is empty; expected header {','.join(CSV_FIELDS)}")
    if len(reader.fieldnames) != len(CSV_FIELDS) or set(reader.fieldnames) != set(CSV_FIELDS):
        raise ValueError(
            f"CSV header must be {','.join(CSV_FIELDS)}, got {','.join(map(str, reader.fieldnames))}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(v is None for v in row.values()):
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} fields")
        values = {}
        for field in ("quantity", "priority"):
            try:
                values[field] = int(row[field])
            except ValueError as exc:
                raise ValueError(
                    f"line {line}: {field} must be an integer, got {row[field]!r}"
                ) from exc
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=values["quantity"],
                region=row["region"],
                priority=values["priority"],
            )
        )
    return orders
