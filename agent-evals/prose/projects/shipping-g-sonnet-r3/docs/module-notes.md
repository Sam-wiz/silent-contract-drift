# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers (`zone_name`, the `utils` functions, `rates`) are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, then adds the zone's base and per-kg price. Parcels over 15 kg get the heavy surcharge. It raises `ValueError` for parcels over 30 kg, and also for an unknown zone or a weight of zero or less. `quote_many(parcels)` sums `quote` over `(zone, weight_kg)` pairs, so each parcel is priced separately. All prices come from `rates.py`.

## `shipping/rates.py`

Holds the rate card as data: the `RATES` table (zone to base and per-kg cents) and the constants `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. It is generated from `docs/RATES.md`, which Finance owns and which is the source of truth. If the rate card changes, update this file to match it rather than editing prices in `quote.py`.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` maps the first character of a postcode to zone A, B or C, and falls back to C for unrecognised prefixes. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small unit and formatting helpers. `fmt` turns cents into a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up with integer math. Note that `grams_to_kg_rounded(0)` is 0, which `quote` rejects as a weight.
