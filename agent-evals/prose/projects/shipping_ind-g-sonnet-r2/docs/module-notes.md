# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers, such as `zone_name` and the functions in `utils`, are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base plus per-kg times that weight, and adds the heavy surcharge when the actual weight is over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `quote_many` sums `quote` over a list of `(zone, weight_kg)` pairs. All figures come from `rates.py`.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which Finance owns. It defines `RATES` (zone to base and per-kg cents) and the constants `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. When the rate card changes, update this file to match; it contains no logic.

## `shipping/zones.py`

Maps postcodes to zones and zones to display names. `zone_for` looks at the first digit of the postcode (1-2 give A, 3-4 give B, 5 gives C) and falls back to C for anything else. `zone_name` turns A, B and C into "Metro", "Regional" and "Remote", and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small standalone helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up with integer arithmetic. None of them depend on the other modules.
