# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate`, so callers can write `from orders import Order, validate_order` without knowing the internal layout. Its `__all__` lists exactly those two names.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and a `priority` that defaults to 0. It has a readable `__str__` for logs and messages, and a `__repr__` that matches the constructor call, so `eval(repr(order))` rebuilds the same order. The dataclass does no validation; range and enum checks live in `validate.py`.

**`orders/validate.py`** provides `validate_order(order)`, which returns a list of readable error strings and an empty list when the order is valid, and `max_quantity()`, which returns the largest quantity one row may carry (250). It mirrors the CHECK and NOT NULL constraints in `db/schema.sql` (2026-09 revision): SKU length 6–16 measured on the raw value, quantity 1–250, region exactly `NA`, `EU`, `APAC` or `LATAM`, and priority 0, 1 or 2. It is stricter than SQLite on types, rejecting non-string SKUs and non-integer or boolean quantities and priorities. A differential test checks it against the real schema.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and uppercases a SKU, and `total_units` sums quantities across orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It converts quantity and priority to integers, treats an empty priority as 0, and raises `ValueError` with the line number for a bad header or an unparseable cell. It does not validate ranges, so run `validate_order` on its output.
