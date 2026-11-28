"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantities across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority into Orders.

    - The header must name exactly those five columns, in any order.
    - Cell values are kept as written (not stripped or case-folded), matching
      what validate_order and the schema see.
    - quantity and priority are converted to int. An empty priority cell takes
      the schema default of 0.
    - Parsing does not validate ranges or enums; run validate_order on the
      results for that.
    - Raises ValueError naming the line number for a bad header or a cell that
      cannot be parsed.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    if sorted(reader.fieldnames) != sorted(CSV_COLUMNS):
        raise ValueError(
            f"CSV header must be exactly {','.join(CSV_COLUMNS)}, got {','.join(reader.fieldnames)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
            priority_cell = row["priority"]
            priority = int(priority_cell) if priority_cell != "" else 0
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
