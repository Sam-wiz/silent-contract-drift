# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers, such as `zone_name` and the functions in `utils`, are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a shipping price in cents. It rounds the weight up to a whole kg and prices it as base plus per-kg times that weight. It adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a weight of zero or less, or a parcel over 30 kg. `quote_many(parcels)` sums `quote` over a list of `(zone, weight_kg)` pairs. All numbers come from `rates.py`, not from this file.

## `shipping/rates.py`

Constants copied from the rate card in `docs/RATES.md`, which Finance owns: the `RATES` table of `(base, per_kg)` cents per zone, `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. When the rate card changes, this file must be updated to match it exactly.

## `shipping/zones.py`

Maps postcodes to zones and zones to display names. `zone_for(postcode)` looks at the first character (1–2 give A, 3–4 give B, 5 gives C) and falls back to C for anything else. `zone_name(zone)` returns "Metro", "Regional" or "Remote" for A, B or C, and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to kilograms exactly, and `grams_to_kg_rounded(grams)` converts integer grams to whole kg, rounding up.
