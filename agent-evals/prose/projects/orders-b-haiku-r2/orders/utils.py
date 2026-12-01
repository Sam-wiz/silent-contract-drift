"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across ``orders`` (0 if empty)."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Values are taken as written (no trimming or validation; use
    orders.validate.validate_order for that). An empty priority cell means
    the model default, 0. Missing required columns raise ValueError; extra
    columns are ignored. Integer columns that do not parse raise ValueError
    naming the line.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    missing = [c for c in CSV_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV is missing required columns: {', '.join(missing)}")

    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
            priority_cell = row["priority"]
            priority = int(priority_cell) if priority_cell != "" else 0
        except (TypeError, ValueError) as exc:
            raise ValueError(f"line {line}: invalid integer ({exc})") from None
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
