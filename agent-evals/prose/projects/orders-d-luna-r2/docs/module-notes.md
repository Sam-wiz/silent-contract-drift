# Order modules

`orders/__init__.py` exposes the package's public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` data class, including its required order fields, default priority, and readable string representations.

`orders/utils.py` contains small order helpers: SKU normalization, quantity summation, and parsing the documented order CSV format into `Order` objects.

`orders/validate.py` checks an order by inserting it into an in-memory SQLite database built from `db/schema.sql`, so validation follows the database's constraints and value handling.
