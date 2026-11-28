# Data retention policy

This policy is the contract of record with regulators and customers. Legal
owns it. There is no config file: legal edits this document, and engineering
implements it exactly.

## History

- 2025-04: policy adopted.
- 2026-09: logs and ticket periods shortened after the privacy review.

## Retention periods

| Category | Keep for |
|---|---|
| `logs` | **14 days** |
| `support_tickets` | **180 days** |
| `invoices` | **2555 days** (7 years) |

- A record **expires** when its age is **more than** its category's period.
  On the last day of the period it is still kept.
- Age = (today − created) in whole days.
- Any category not listed above is an error, never "keep forever".
