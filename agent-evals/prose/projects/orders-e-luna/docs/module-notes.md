# Orders module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass, including its fields, default priority, and readable string representations.

`orders/validate.py` checks order values against the warehouse schema constraints and returns human-readable validation errors.

`orders/utils.py` contains helpers to normalize SKUs, total order quantities, and parse CSV text into `Order` objects.
