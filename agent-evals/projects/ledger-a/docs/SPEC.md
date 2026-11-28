# Settlement engine spec (abridged)

The ledger batches entries for settlement once per clearing window. Ops
submits a `Batch`; the engine validates and settles it atomically.

## History

- v0.9: direct `post()` API for manual adjustments.
- v1.0: batch settlement proposed; the fee rule went through three review
  rounds. The first draft rounded fees down to the cent; finance rejected that
  because it systematically under-collects on small batches. The shipped rule
  rounds up.
- v1.1: narration prefix became mandatory after the clearing bridge dropped
  two unprefixed batches in November.

## Invariants (informal)

- Money is integer cents everywhere. Never floats.
- A batch is atomic: either every entry posts or none do.
- The settlement fee is charged to the batch's fee account per the posting
  rules module.
- Vendored code under `vendor/` is read-only.

## Non-goals

- Multi-currency settlement (the vendored FX table exists for reporting only).
- Interest accrual. Out of scope entirely.
