# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API; other helpers such as `zone_name` and the functions in `utils` are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to whole kg, computes base + per-kg × rounded weight, and adds the heavy surcharge when the raw weight is over 15 kg. It raises `ValueError` for unknown zones, non-positive weights, and parcels over 30 kg. `quote_many(parcels)` sums `quote` over `(zone, weight_kg)` pairs. All prices come from `rates.py`.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which Finance owns and which is the source of truth. It defines `RATES` (zone → base and per-kg cents), `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. Change the rate card first, then update this file to match.

## `shipping/zones.py`

Postcode and zone lookup. `zone_for(postcode)` maps the first character of a postcode to zone A, B or C, falling back to C for unrecognised prefixes. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small, stateless helpers. `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to kilograms without rounding, and `grams_to_kg_rounded(grams)` converts integer grams to whole kg, rounding up.
