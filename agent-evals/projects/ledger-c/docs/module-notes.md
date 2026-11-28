# Module notes

`ledger/models.py` defines the three domain dataclasses: `Account` (id plus `balance_cents`), `Entry` (a signed posting in cents — positive credit, negative debit — with an optional memo), and `Batch` (a list of entries, a narration string, and an optional `batch_id`); each has a human-readable `__str__` that formats money via `ledger/utils.py`. `ledger/utils.py` is the money-helper module: `to_cents`/`to_dollars` convert between dollars and integer cents (the codebase's only money unit), and `fmt` renders cents as a signed `$d.cc` string.
