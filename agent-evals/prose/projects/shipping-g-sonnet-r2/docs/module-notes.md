# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Everything else is imported from its submodule.

## `shipping/rates.py`

Rate card constants, transcribed from `docs/RATES.md` (which Finance owns and which is the source of truth). `RATES` maps each zone to `(base cents, per-kg cents)`, and `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG` hold the surcharge rules. If the rate card changes, update this file to match it. Don't edit prices anywhere else.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns a price in cents: base plus per-kg times the weight rounded up to whole kg. It adds the heavy surcharge when the actual weight is over 15 kg, and raises `ValueError` for parcels over 30 kg, unknown zones and non-positive weights. The last two checks are not in the rate card.

## `shipping/zones.py`

Postcode-to-zone lookup. `zone_for` maps a postcode's first character to zone A, B or C, and unknown prefixes fall back to C. `zone_name` turns a zone letter into its display name (Metro, Regional or Remote) and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small formatting and unit helpers. `fmt` renders cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up with integer math.
