# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, adds the zone's base and per-kg price, and adds the heavy surcharge for parcels over 15 kg. Parcels over 30 kg, unknown zones and non-positive weights raise `ValueError`. `quote_many(parcels)` sums `quote` over `(zone, weight_kg)` pairs, pricing each parcel separately. All numbers come from `rates.py`.

## `shipping/rates.py`

The rate card as code: the `RATES` table (zone to base and per-kg cents), `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. It mirrors `docs/RATES.md`, which Finance owns and which is the source of truth. If the card changes, update this file to match it.

## `shipping/zones.py`

Postcode and zone lookups. `zone_for(postcode)` maps the first character of a postcode to zone A, B or C, falling back to C for unknown prefixes. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms exactly, and `grams_to_kg_rounded` converts grams to whole kg, rounding up.
