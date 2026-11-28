# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for`, so callers can write `from shipping import quote, zone_for`. Other helpers such as `zone_name` and `grams_to_kg_rounded` live in their modules and are imported from there.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds weight up to a whole kg, prices it as base + per-kg × weight, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for parcels over 30 kg, unknown zones and negative weights. All numbers come from `rates.py`. `is_heavy(weight_kg)` says whether a weight takes the surcharge. `quote_many(parcels)` sums `quote` over a list of `(zone, weight_kg)` pairs.

## `shipping/rates.py`

The rate card as code: the `RATES` table of zone → (base, per-kg) in cents, plus `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. It is generated from `docs/RATES.md`, which Finance owns and which is the source of truth. When the rate card changes, update this file to match it exactly.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` maps a postcode's first character to zone A, B or C, falling back to C for unrecognised prefixes. `zone_name(zone)` returns the display name ("Metro", "Regional" or "Remote") and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt` turns cents into a dollar string, `kg` converts grams to kilograms, and `grams_to_kg_rounded` converts grams to whole kg, rounded up.
