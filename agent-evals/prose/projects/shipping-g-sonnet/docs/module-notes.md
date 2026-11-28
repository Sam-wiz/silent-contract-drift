# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers (`zone_name`, `rates`, `utils`) are imported from their own modules.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which Finance owns and which is the source of truth. It defines `RATES` (zone to `(base cents, per-kg cents)`), `HEAVY_THRESHOLD_KG` (15), `HEAVY_SURCHARGE` (500 cents) and `MAX_WEIGHT_KG` (30). When the rate card changes, update this file to match. Nothing else should hard-code prices.

## `shipping/quote.py`

Provides `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg and computes base plus per-kg times the rounded weight. It adds the heavy surcharge when the actual weight is over 15 kg. `quote_many(parcels)` sums `quote` over `(zone, weight_kg)` pairs. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. All numbers come from `rates.py`.

## `shipping/zones.py`

Maps postcodes to zones and zones to display names. `zone_for(postcode)` looks up the first character in `PREFIX_ZONES` and falls back to zone "C" for unlisted prefixes. `zone_name(zone)` returns "Metro", "Regional" or "Remote" for A, B and C, and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to kilograms without rounding, and `grams_to_kg_rounded(grams)` rounds grams up to whole kg using integer math.
