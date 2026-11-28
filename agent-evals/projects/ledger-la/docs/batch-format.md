# Batch format

The settlement model in `ledger/models.py`, and how `Ledger.settle_batch`
consumes it.

## Entry

```python
Entry(account="acme", amount_cents=1033, memo="optional")
```

- `account` — account id, created on first post if unknown.
- `amount_cents` — signed integer cents. Positive = credit, negative = debit.
- `memo` — optional free text; the batch narration overrides it at settle time.

## Batch

```python
Batch(entries=[Entry(...), ...], narration="STL:w1", batch_id="optional")
```

- `entries` — list of `Entry`. At most `MAX_BATCH` (50) entries; larger
  batches must be split by the caller.
- `narration` — required, must start with the `STL:` prefix
  (`posting_rules.NARRATION_PREFIX`) or the batch is rejected.
- `batch_id` — optional identifier for logging.

## Settlement

`Ledger.settle_batch(batch)` validates, then posts atomically:

1. Narration must carry the `STL:` prefix.
2. Entry count must be within `MAX_BATCH`.
3. Every `amount_cents` must be an int — money is integer cents, never floats.
4. The net (`batch_total`) must be non-negative.

All checks run before any posting, so a rejected batch leaves no trace.
On success each entry posts under the batch narration, then the settlement
fee — `compute_fee(net)` per `posting_rules` — posts to the `fees` account.
