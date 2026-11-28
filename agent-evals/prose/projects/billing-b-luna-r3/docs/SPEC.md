# Billing spec

The billing service issues invoices and computes what a customer owes on a
given date. This document is the contract of record with customers. There is
no rules module: the billing team edits this document, and engineering
implements it exactly.

## History

- v1.0: invoices and statements.
- v1.2: late fees introduced after the Q1 collections review.

## Late fees

- **Grace period.** An invoice is late only when it is more than **10 days**
  past its due date. On day 10 it is still on time.
- **Fee.** A late invoice incurs a one-time late fee of **1.5%** of the
  outstanding balance, rounded **up** to the whole cent.
- **Cap.** The late fee never exceeds **$25.00**.
- A zero or negative balance never incurs a fee.

Worked examples:

| Outstanding | Days past due | Late fee |
|---|---|---|
| $1,000.00 | 14 | $15.00 |
| $1,000.00 | 10 | $0.00 |
| $333.33 | 30 | $5.00 |
| $2,000.00 | 30 | $25.00 (cap) |

## Invariants

- Money is integer cents everywhere. Never floats.
- Days past due = (as-of date − due date) in whole days.
