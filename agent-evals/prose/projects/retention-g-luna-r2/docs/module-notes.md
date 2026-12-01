# Retention module notes

`retention.__init__` exposes the package's main public API: the `Record` model and the `retention_days` policy lookup.

`retention.models` defines the `Record` dataclass, which stores a record's ID, category, and creation date and provides readable string representations.

`retention.policy` maps supported categories to the retention periods specified in `docs/POLICY.md` and raises an error for unknown categories.

`retention.utils` provides date and record helpers: calculating age in whole days, parsing ISO dates, and building a `Record` from a row mapping.
