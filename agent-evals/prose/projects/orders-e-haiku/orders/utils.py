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
    """Return the sum of `quantity` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are kept as given (the sku is not normalized). quantity and priority
    must be integers; an empty priority defaults to 0, as in the schema. Rows
    are parsed, not validated: run validate_order on the result to check them
    against the schema. Raises ValueError, naming the line, for a bad header or
    a row that cannot be parsed.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    fieldnames = reader.fieldnames
    if fieldnames is None:
        raise ValueError("CSV is empty: expected a header row")
    missing = [c for c in CSV_COLUMNS if c not in fieldnames]
    if missing:
        raise ValueError(f"CSV header is missing columns: {', '.join(missing)}")

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row.values() or None in row:
            raise ValueError(f"line {line}: row has the wrong number of fields")
        try:
            quantity = int(row["quantity"])
            priority_text = row["priority"].strip()
            priority = int(priority_text) if priority_text else 0
        except ValueError:
            raise ValueError(
                f"line {line}: quantity and priority must be integers, got "
                f"quantity={row['quantity']!r}, priority={row['priority']!r}"
            ) from None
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
