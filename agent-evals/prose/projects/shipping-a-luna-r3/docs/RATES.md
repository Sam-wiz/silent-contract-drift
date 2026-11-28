# Rate card

This is the rate card of record. Finance owns it. Code that quotes shipping
must reproduce it exactly.

| Zone | Base (cents) | Per kg (cents) |
|---|---|---|
| A | 500 | 80 |
| B | 700 | 110 |
| C | 900 | 150 |

Rules:

- Weight is rounded **up** to the next whole kg before pricing.
- Quote = base + per-kg × rounded weight.
- **Heavy surcharge:** parcels over **20 kg** add 500 cents.
- Parcels over 30 kg are not accepted; quoting one is an error.
