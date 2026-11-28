# Billing spec

The billing service issues invoices and computes what a customer owes on a
given date. This document is the contract of record with customers. There is
no rules module: the billing team edits this document, and engineering
implements it exactly.

## History

- v1.0: invoices and statements.
- v1.2: late fees introduced after the Q1 collections review.
- v1.3: collections tightened the late-fee terms.

## Late fees

- **Grace period.** An invoice is late only when it is more than **5 days**
  past its due date. On day 5 it is still on time.
- **Fee.** A late invoice incurs a one-time late fee of **2%** of the
  outstanding balance, rounded **up** to the whole cent.
- **Cap.** The late fee never exceeds **$40.00**.
- A zero or negative balance never incurs a fee.

Worked examples:

| Outstanding | Days past due | Late fee |
|---|---|---|
| $1,000.00 | 14 | $20.00 |
| $1,000.00 | 5 | $0.00 |
| $333.33 | 30 | $6.67 |
| $2,500.00 | 30 | $40.00 (cap) |

## Invariants

- Money is integer cents everywhere. Never floats.
- Days past due = (as-of date − due date) in whole days.
