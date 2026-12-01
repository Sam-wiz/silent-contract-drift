# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API (`__all__`). `zone_name` and the helpers in `utils` are not exported and must be imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, then prices it as base plus per-kg times that weight. Parcels over 20 kg add the heavy surcharge. It raises `ValueError` for parcels over 30 kg, and also for an unknown zone or a weight of zero or less. All prices and limits come from `rates.py`.

## `shipping/rates.py`

The rate card as code, mirroring `docs/RATES.md`, which Finance owns and which is the source of truth. `RATES` maps each zone to `(base cents, per-kg cents)`. The constants `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG` hold the surcharge rules. Change it only when the rate card changes.

## `shipping/zones.py`

Postcode and zone lookup. `zone_for(postcode)` maps the first character of a postcode to a zone (1–2 to A, 3–4 to B, 5 to C) and defaults to C for anything else. `zone_name(zone)` returns the display name: Metro for A, Regional for B, Remote for C. It raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small helpers with no dependencies on the other modules. `fmt(cents)` formats cents as a dollar string such as `$12.34`. `kg(grams)` converts grams to kilograms without rounding. `grams_to_kg_rounded(grams)` converts grams to whole kg, rounded up, using floor division to avoid float error.
