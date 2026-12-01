# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API; everything else is imported from its own module (e.g. `shipping.utils`).

## `shipping/rates.py`

The rate card as code, transcribed from `docs/RATES.md`, which Finance owns and which is the source of truth. `RATES` maps each zone (A, B, C) to a `(base, per_kg)` pair in cents. `HEAVY_THRESHOLD_KG` (20), `HEAVY_SURCHARGE` (500 cents) and `MAX_WEIGHT_KG` (30) hold the other rules. When the rate card changes, update this file to match.

## `shipping/quote.py`

Provides `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg and computes base plus per-kg times that weight. It adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a negative weight, or a parcel over 30 kg. All prices come from `rates.py`.

## `shipping/zones.py`

Postcode and zone helpers. `zone_for(postcode)` picks a zone from the postcode's first character using `PREFIX_ZONES` (1-2 give A, 3-4 give B, 5 gives C) and falls back to C for anything else. `zone_name(zone)` turns a zone letter into its display name: Metro, Regional or Remote. It raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small formatting and unit helpers. `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to kg as an exact float, and `grams_to_kg_rounded(grams)` converts integer grams to whole kg, rounding up with integer math.
