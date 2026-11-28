# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, rejects parcels over the maximum weight, prices as base plus per-kg times rounded weight, and adds the heavy surcharge for parcels over the threshold. Unknown zones and non-positive weights raise `ValueError`. All prices and limits come from `rates.py`.

## `shipping/rates.py`

Constants transcribed from `docs/RATES.md`, which finance owns: the `RATES` table (zone to base and per-kg cents), `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. When the rate card changes, update this file to match; `quote.py` should not need to change for a price edit.

## `shipping/zones.py`

Postcode and zone lookup. `zone_for(postcode)` maps the first digit of a postcode to zone A, B or C, defaulting to C. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up.
