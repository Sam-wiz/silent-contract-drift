# Orders module notes

## `orders/__init__.py`

The package entry point exposes `Order` and `validate_order` for callers to import directly from `orders`.

## `orders/models.py`

Defines the `Order` dataclass with an ID, SKU, quantity, region, and priority that defaults to zero. Its string form summarizes the order, and its developer representation shows each field by name.

## `orders/utils.py`

Provides helpers to trim and uppercase SKUs, sum order quantities, and parse CSV text into a list of orders. The parser requires the header `id,sku,quantity,region,priority` and converts quantity and priority to integers.

## `orders/validate.py`

Checks an order by trying to insert it into a fresh in-memory SQLite database initialized from [the warehouse schema](../db/schema.sql). It returns an empty list on success or a list containing a message for the first rejected constraint or unstorable value.
