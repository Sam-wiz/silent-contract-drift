# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order` without knowing the submodule layout. It contains no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It adds a readable `__str__` and an unambiguous `__repr__` that round-trips through `eval`. It does no validation; a bad value can be constructed, and `validate_order` is the check.

**`orders/utils.py`** holds small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The parser converts quantity and priority to integers, defaults an empty priority to 0, and raises `ValueError` with the line number on structural or integer errors. It leaves business rules to the validator.

**`orders/validate.py`** implements `validate_order(order)`, which returns a list of human-readable error strings and an empty list for a valid order. It mirrors the CHECK and NOT NULL rules in `db/schema.sql` (2026-09 revision) for SKU length (6–16 characters), quantity (1–250), region (`NA`, `EU`, `APAC`, `LATAM`, case-sensitive) and priority (0, 1, 2). `max_quantity()` returns the quantity upper bound, and `split_bulk(order)` splits an order over that bound into rows of at most that size with ids suffixed `-1`, `-2`, and so on; an order that already fits is returned unchanged as `[order]`. It accepts only the declared Python types (`str` and `int`, not `bool`), which is stricter than SQLite's coercion. It does not check `id`, because the schema has no constraint on it.
