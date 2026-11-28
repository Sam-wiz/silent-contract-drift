# Module notes

**`orders/__init__.py`** is the package entry point. It re-exports `Order` from `models` and `validate_order` from `validate`, so callers can write `from orders import Order, validate_order`. It defines `__all__` to list those two names.

**`orders/models.py`** defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has no validation of its own; `__repr__` gives a constructor-style form and `__str__` gives a short readable line.

**`orders/utils.py`** holds helpers: `normalize_sku` (strip and uppercase, no checks), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser checks the header and integer fields but does not validate the schema rules.

**`orders/validate.py`** implements `validate_order`, which returns a list of error strings and is empty for a valid order. Its rules mirror the CHECK and NOT NULL constraints in `db/schema.sql`. It rejects non-integer quantity and priority, and non-text SKUs, even where SQLite would store them, and the tests record that choice.
