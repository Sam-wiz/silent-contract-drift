# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate` and lists both in `__all__`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with the fields `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It also provides a `__repr__` in constructor form and a `__str__` that gives a readable one-line summary. The class does not validate its fields; that is left to `validate_order`.

**`orders/utils.py`** holds small helpers. `normalize_sku` strips and uppercases a SKU, `total_units` sums the quantities of a set of orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser keeps values as given and raises `ValueError` with a line number for malformed headers or rows.

**`orders/validate.py`** implements `validate_order`, which returns a list of readable error strings (empty when the order is valid). Each rule mirrors one constraint in `db/schema.sql` (2026-09 version): SKU length 6–16, quantity 1–250, region one of `NA`/`EU`/`APAC`/`LATAM`, and priority 0/1/2, with required fields rejecting `None`. `max_quantity()` returns the quantity ceiling (250). It is intentionally stricter than raw SQLite in a few type-coercion cases, which are documented in the module docstring.
