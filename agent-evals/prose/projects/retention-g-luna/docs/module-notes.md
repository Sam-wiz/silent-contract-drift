# Retention module notes

`retention.__init__` defines the package's public interface by re-exporting `Record` and `retention_days`.

`retention.models` defines the `Record` dataclass, which stores an identifier, category, and creation date, with readable string representations.

`retention.policy` implements the category retention periods specified in `docs/POLICY.md` and raises an error for unlisted categories.

`retention.utils` provides whole-day age calculation, ISO date parsing, and conversion of row mappings into `Record` objects.
