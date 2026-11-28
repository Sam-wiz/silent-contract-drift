# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for`, which is the public API. `zone_name` and the helpers in `utils` are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base + per-kg × weight, and adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. All prices come from `rates.py`; nothing is hard-coded here.

## `shipping/rates.py`

The rate card as code: the `RATES` table mapping each zone to `(base, per_kg)` in cents, plus `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. It mirrors `docs/RATES.md`, which Finance owns and which is the source of truth. If the two disagree, the rate card wins, and this file should be updated to match it.

## `shipping/zones.py`

Maps postcodes to zones. `zone_for(postcode)` looks at the first character and returns A, B or C, falling back to C for unknown or empty prefixes. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt` turns cents into a dollar string, `kg` converts grams to kilograms exactly, and `grams_to_kg_rounded` converts grams to whole kg rounded up using integer math.
