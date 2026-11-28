# Batch format

How a settlement batch is structured and processed. See `docs/SPEC.md` for
the invariants; `ledger/models.py` is the code of record.

## Entry

`Entry(account, amount_cents, memo="")` — a single signed posting.

- `account` — account id, created on first post.
- `amount_cents` — integer cents. Positive credits the account, negative
  debits it. Never a float.
- `memo` — optional free text. Settlement overwrites it with the batch
  narration.

## Batch

`Batch(entries, narration, batch_id="")` — the unit submitted for
settlement via `Ledger.settle_batch`.

- `entries` — list of `Entry`. Hard cap: `MAX_BATCH` (50); larger batches
  must be split by the caller.
- `narration` — required, must start with the `STL:` prefix or the batch is
  rejected. It is stamped on every posted entry and on the fee posting.
- `batch_id` — optional ops reference.

## Settlement

`settle_batch` validates first, then posts — a rejected batch leaves no
trace:

1. Narration must carry the `STL:` prefix.
2. Entry count must not exceed `MAX_BATCH`.
3. Every `amount_cents` must be an `int`.
4. The net of all entries (`batch_total`) must not be negative.

If all pass, every entry posts, then the settlement fee —
`compute_fee(net)`, 25 bp rounded up — posts to the `fees` account.

Errors raise `RuleViolation`.
