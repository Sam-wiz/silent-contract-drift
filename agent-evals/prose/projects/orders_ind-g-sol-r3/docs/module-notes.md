# Orders module notes

## `orders/__init__.py`

The package entry point exposes `Order` and `validate_order` so callers can import both directly from `orders`.

## `orders/models.py`

The `Order` dataclass stores an ID, SKU, quantity, region, and priority, which defaults to zero. Its string form summarizes the order, and its developer representation shows each field by name.

## `orders/utils.py`

The utility functions trim and uppercase SKUs, sum order quantities, and parse CSV text into `Order` objects in row order. The CSV parser requires the header `id,sku,quantity,region,priority` and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads the warehouse schema into an in-memory SQLite database and attempts to insert one order. It returns an empty list on success or a list containing the first insertion error it catches.
