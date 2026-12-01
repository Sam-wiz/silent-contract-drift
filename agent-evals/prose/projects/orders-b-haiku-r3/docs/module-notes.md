# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` and lists them in `__all__`, so callers can write `from orders import Order, validate_order`.

**`orders/models.py`** holds `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and a `priority` that defaults to 0. It defines a readable `__str__` and an unambiguous `__repr__`. It does no validation; that lives in `validate.py`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of human-readable error strings and an empty list for a valid order. It mirrors the CHECK and NOT NULL constraints in `db/schema.sql`: SKU length 6–12, quantity 1–99, region `NA`/`EU`/`APAC`, and priority 0/1/2. It rejects booleans and non-integer numbers for the integer fields, and it reports every problem rather than stopping at the first.

**`orders/utils.py`** contains small helpers. `normalize_sku` trims and uppercases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The parser checks structure and integer types but not ranges, so run `validate_order` on its output.
