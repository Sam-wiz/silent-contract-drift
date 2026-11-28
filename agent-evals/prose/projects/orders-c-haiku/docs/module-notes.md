# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` and `validate_order` through `__all__`, so callers can write `from orders import Order, validate_order` without knowing the submodule layout.

**`orders/models.py`** defines `Order`, a dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has no validation of its own; that lives in `validate.py`. It overrides `__repr__` and `__str__` to give a constructor-style debug form and a short readable summary.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and uppercases a SKU, but it is not used by validation, because the database stores the raw value. `total_units` sums quantities. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It checks the header, field count and integer values, reports errors with line numbers, and treats an empty priority cell as 0. It does not validate the values it returns.

**`orders/validate.py`** provides `validate_order`, which returns a list of human-readable errors (empty when valid). Each rule mirrors one constraint in `db/schema.sql`: SKU length 6–16 on the raw value, quantity 1–250, region in NA/EU/APAC/LATAM (case-sensitive), and priority in 0/1/2. `max_quantity()` returns the 250 ceiling. Types are checked strictly, so values SQLite would coerce, such as the string `"5"`, are rejected.
