"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantities across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority into Orders.

    quantity and priority must be integers (surrounding whitespace is fine);
    an empty priority cell takes the default of 0. Other fields are kept as
    given. Business rules are not checked here; use validate_order for that.
    Raises ValueError, naming the line, on a bad header or an unparseable number.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames != CSV_HEADER:
        raise ValueError(
            f"expected header {','.join(CSV_HEADER)}, got {','.join(reader.fieldnames or [])}"
        )
    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"] or "")
            priority_text = (row["priority"] or "").strip()
            priority = int(priority_text) if priority_text else 0
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from None
        orders.append(
            Order(row["id"], row["sku"], quantity, row["region"], priority)
        )
    return orders
