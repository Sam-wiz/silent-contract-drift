"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    An empty priority cell becomes the default (0). Quantity and priority must
    be integers, otherwise ValueError is raised naming the row. This only
    parses; use validate_order to check the result against the schema.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or [f.strip() for f in reader.fieldnames] != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}")
    reader.fieldnames = CSV_FIELDS
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} columns")
        try:
            quantity = int(row["quantity"].strip())
            priority_text = row["priority"].strip()
            priority = int(priority_text) if priority_text else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(
            Order(
                id=row["id"].strip(),
                sku=row["sku"].strip(),
                quantity=quantity,
                region=row["region"].strip(),
                priority=priority,
            )
        )
    return orders
