"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_HEADER: List[str] = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace stripped and converted to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across all `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Columns may appear in any order. A blank priority defaults to 0. Values are
    not validated here; pass the result through validate_order if needed.
    Raises ValueError for a missing/unknown header or a non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(CSV_HEADER):
        raise ValueError(f"CSV header must be exactly {','.join(CSV_HEADER)}, got {reader.fieldnames}")

    orders = []
    for row in reader:
        try:
            priority_text = (row["priority"] or "").strip()
            orders.append(
                Order(
                    id=row["id"],
                    sku=row["sku"],
                    quantity=int(row["quantity"]),
                    region=row["region"],
                    priority=int(priority_text) if priority_text else 0,
                )
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
    return orders
