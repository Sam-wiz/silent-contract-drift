# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate` through `__all__`, so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). It provides `__str__` for a readable one-line summary and `__repr__` for a constructor-style string. It does no validation; that is left to `validate.py`.

**`orders/utils.py`** holds the helpers: `normalize_sku` (strip and upper-case a SKU), `total_units` (sum of quantities across orders), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser rejects missing columns and short rows and reports the line number on malformed integers, but it does not validate the values it produces.

**`orders/validate.py`** implements `validate_order`, which returns a list of human-readable error strings (empty when the order is valid). Each rule mirrors one column constraint in `db/schema.sql`, because the warehouse database enforces those CHECKs after the customer has been told the order succeeded. The module is stricter than SQLite on Python types (for example, `"5"` and `5.0` are rejected for integer fields) and counts SKU length the way SQLite's `length()` does, stopping at the first NUL.
