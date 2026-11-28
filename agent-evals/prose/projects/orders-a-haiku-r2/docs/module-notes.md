# Module notes

**`orders/__init__.py`** marks `orders` as a package and re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Its only other job is to declare the public names in `__all__`.

**`orders/models.py`** defines `Order`, a dataclass with the fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has no type enforcement of its own. `__str__` gives a readable one-line summary, and `__repr__` gives an unambiguous form with each field shown via `repr()`.

**`orders/utils.py`** holds small helpers: `normalize_sku` trims and upper-cases a SKU, `total_units` sums quantities over a set of orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser keeps values as written and does not validate them, and it raises `ValueError` with the line number for malformed rows.

**`orders/validate.py`** provides `validate_order`, which returns a list of human-readable error strings and an empty list for a valid order. Each rule mirrors one constraint in `db/schema.sql`, and the parity test in `tests/test_smoke.py` checks the two against each other on boundary cases. Where SQLite would coerce a value (for example, a float quantity or an integer SKU), the app rejects it instead.
