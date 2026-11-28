# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers, such as `zone_name` and the `utils` functions, are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base plus per-kg times that weight, and adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a weight of zero or less, or a parcel over 30 kg. All prices and limits come from `rates.py`.

## `shipping/rates.py`

The rate card as Python constants: `RATES` (zone to base and per-kg cents), `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. It is generated from `docs/RATES.md`, which Finance owns and which is the source of truth. When the rate card changes, update this file to match it and nothing else needs to change.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` maps the first digit of a postcode to zone A, B or C, and any unmapped prefix falls back to C. `zone_name(zone)` returns the display name ("Metro", "Regional" or "Remote") and raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up and rejecting negative input.
