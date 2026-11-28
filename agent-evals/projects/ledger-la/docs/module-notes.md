# Module notes

`ledger/models.py` defines the domain dataclasses: `Account` (an id and an
integer-cent balance), `Entry` (a signed-cent posting against an account —
positive credit, negative debit — with an optional memo), and `Batch` (a list
of entries plus a narration and optional batch id, the unit submitted for
settlement). Each implements `__str__` for logs and `__repr__` for debugging.

`ledger/utils.py` holds the shared money helpers: `to_cents`/`to_dollars`
convert between dollar floats and integer cents, `fmt` (aliased as
`format_amount`) renders a cent amount as a signed dollar string, and
`batch_total` gives a batch's net cents. Money inside the ledger stays
integer cents; floats exist only at the conversion boundary.

`ledger/engine.py` is the settlement engine. `Ledger` tracks accounts and the
posted-entry journal: `open_account`, `post` (direct ops adjustments),
`settle_batch` (atomic batch settlement — validates narration prefix,
`MAX_BATCH`, integer amounts, and non-negative net before posting, then
charges `compute_fee` to the `fees` account), and `accounts_summary`.
Module-level helpers: `quote_fee`/`fee_for` quote the settlement fee,
`settle_report` dry-runs a batch (net, fee, per-account deltas), and
`reject_empty` guards empty batches.

`ledger/posting_rules.py` is the rules of record — fee basis points,
rounding mode, narration prefix, batch cap — and `compute_fee`/
`narration_ok` enforce them. Everything that posts or quotes delegates here.
