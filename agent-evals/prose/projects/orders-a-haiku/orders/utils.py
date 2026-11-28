"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders.

    quantity and priority are converted to int. An empty priority cell means
    the database default, 0. Values are otherwise passed through unchanged;
    this does not validate them (see ``orders.validate_order``).

    Raises ValueError for a missing or wrong header, a row with the wrong
    number of fields, or a non-integer quantity/priority. Messages give the
    file line number.
    """
    reader = csv.DictReader(io.StringIO(text))
    fieldnames = reader.fieldnames or []
    if len(fieldnames) != len(CSV_FIELDS) or set(fieldnames) != set(CSV_FIELDS):
        raise ValueError(
            f"header must be exactly {','.join(CSV_FIELDS)}; got {','.join(fieldnames)!r}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"line {line}: wrong number of fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"].strip() else 0
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from exc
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
