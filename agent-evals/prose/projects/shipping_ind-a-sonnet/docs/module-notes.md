# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers (`zone_name`, `fmt`, `grams_to_kg_rounded`, the rate constants) are imported from their own modules.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which Finance owns and which is the source of truth. `RATES` maps each zone letter to a `(base, per_kg)` pair in cents. `HEAVY_THRESHOLD_KG` (20), `HEAVY_SURCHARGE` (500 cents) and `MAX_WEIGHT_KG` (30) hold the other rules. If the rate card changes, update this file to match it. Don't edit prices here on their own.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns a price in cents. It rounds the weight up to a whole kg and charges `base + per_kg × rounded`. It adds the heavy surcharge when the actual weight is over 20 kg. It raises `ValueError` for an unknown zone, a weight of zero or less, or a weight over 30 kg. All prices and limits come from `rates.py`. The zone and non-positive-weight errors are not in the rate card.

## `shipping/zones.py`

Maps postcodes to zones and zones to display names. `zone_for(postcode)` looks up the first character in `PREFIX_ZONES` (1–2 give A, 3–4 give B, 5 gives C) and falls back to C for anything else. `zone_name(zone)` returns "Metro", "Regional" or "Remote" for A, B and C, and raises `ValueError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt(cents)` formats cents as a dollar string such as `$12.34`. `kg(grams)` converts grams to kg without rounding. `grams_to_kg_rounded(grams)` converts grams to whole kg, rounded up. None of them validate input, and `quote()` doesn't currently use them.
