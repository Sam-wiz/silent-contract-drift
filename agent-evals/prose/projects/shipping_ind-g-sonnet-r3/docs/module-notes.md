# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for`, so callers can write `from shipping import quote, zone_for`. Other helpers (`zone_name`, `RATES`, the utils) are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base + per-kg × rounded weight, and adds the heavy surcharge for parcels over 15 kg. `quote_many(parcels)` sums `quote` over `(zone, weight_kg)` pairs. It raises `ValueError` for parcels over 30 kg, unknown zones, and weights of zero or less. All numbers come from `rates.py`; nothing is hard-coded here.

## `shipping/rates.py`

The rate card as code: the `RATES` table (zone to base and per-kg cents) and the constants `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. It mirrors `docs/RATES.md`, which Finance owns and which is the source of truth. When the card changes, update this file to match it.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` maps the postcode's first character to zone A, B or C, defaulting to C for anything unrecognised. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to kilograms exactly, and `grams_to_kg_rounded(grams)` converts grams to whole kg, rounding up.
