# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers (`zone_name`, `fmt`, and so on) are imported from their own modules.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which is the source of truth and is owned by Finance. `RATES` maps each zone to `(base cents, per-kg cents)`, alongside `HEAVY_THRESHOLD_KG` (20), `HEAVY_SURCHARGE` (500 cents) and `MAX_WEIGHT_KG` (30). When the rate card changes, update this file to match it and nothing else.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base plus per-kg times that weight, and adds the heavy surcharge when the actual weight is over 20 kg. It raises `ValueError` for parcels over 30 kg, unknown zones and non-positive weights. All figures come from `rates.py`.

## `shipping/zones.py`

Maps postcodes to zones and zones to display names. `zone_for(postcode)` looks at the first character of the postcode and falls back to zone "C" for anything unrecognised. `zone_name(zone)` returns "Metro", "Regional" or "Remote" for A, B and C, and raises `ValueError` for any other zone.

## `shipping/utils.py`

Small formatting and unit helpers with no dependencies on the rest of the package. `fmt` turns cents into a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts integer grams to whole kilograms, rounding up.
