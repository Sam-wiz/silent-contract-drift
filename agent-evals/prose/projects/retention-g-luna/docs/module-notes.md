# Retention module notes

`retention.__init__` exposes the package's main public API: the `Record` model and `retention_days` policy lookup.

`retention.models` defines the `Record` dataclass, which holds a record's identifier, category, and creation date, along with readable string representations.

`retention.policy` maps each recognized category to its retention period in days and raises `ValueError` for categories the policy does not list.

`retention.utils` provides date and record helpers: it calculates whole-day age, parses ISO-formatted dates, and builds a `Record` from a mapping of fields.
