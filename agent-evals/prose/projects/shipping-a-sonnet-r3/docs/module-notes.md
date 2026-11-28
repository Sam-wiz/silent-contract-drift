# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for`, which are the two
names most callers need. Other helpers are imported from their own modules.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which Finance owns and
which is the source of truth. It defines `RATES` (zone to base and per-kg cents)
plus `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. When the card
changes, update this file to match it; `quote.py` holds no prices of its own.

## `shipping/quote.py`

Provides `quote(zone, weight_kg)`, which returns a price in cents. It rounds the
weight up to a whole kg, prices it as base plus per-kg times that weight, and
adds the heavy surcharge for parcels over 15 kg. `quote_many` sums `quote` over
a list of `(zone, weight_kg)` pairs. Both raise `ValueError` for
parcels over 30 kg, an unknown zone, or a weight of zero or less.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for` maps a postcode's first character to a
zone and falls back to "C" for unlisted prefixes. `zone_name` turns a zone
letter into its display name (Metro, Regional or Remote) and raises `KeyError`
for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt` formats cents as
a dollar string, `kg` converts grams to kilograms exactly, and
`grams_to_kg_rounded` converts grams to whole kilograms, rounding up.
