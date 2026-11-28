# Order module notes

## `orders/__init__.py`

The package entry point exposes `Order` and `validate_order` for direct imports from `orders`.

## `orders/models.py`

The `Order` dataclass stores an ID, SKU, quantity, region, and priority, which defaults to `0`. It provides a readable summary through `str()` and a field-by-field representation through `repr()`.

## `orders/utils.py`

The helpers strip surrounding whitespace and uppercase SKUs, sum order quantities, and parse CSV text into a list of `Order` objects. The CSV parser requires the header `id,sku,quantity,region,priority` and converts quantity and priority to integers.

## `orders/validate.py`

`validate_order` loads `db/schema.sql` into a fresh in-memory SQLite database and attempts to insert the order. It returns an empty list on success or a list containing the first rejection message. Each call checks the order in isolation from warehouse data.
