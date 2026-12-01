# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` as the public API; other helpers (`zone_name`, anything in `utils`, and the `rates` constants) are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base plus per-kg × rounded weight, and adds the heavy surcharge when the actual weight is over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. All prices and limits come from `rates.py`; nothing is hard-coded here.

## `shipping/rates.py`

The rate card as code, transcribed from `docs/RATES.md`, which is the source of truth and is owned by Finance. It defines `RATES` (zone to base and per-kg cents) plus `HEAVY_THRESHOLD_KG` (15), `HEAVY_SURCHARGE` and `MAX_WEIGHT_KG`. When the rate card changes, update this file to match and nothing else.

## `shipping/zones.py`

Postcode-to-zone logic. `zone_for(postcode)` maps the first character of a postcode to zone A, B or C, defaulting to C for anything unrecognised. `zone_name(zone)` returns the display name (Metro, Regional or Remote) and raises `KeyError` for an unknown zone.

## `shipping/utils.py`

Small unit and formatting helpers with no dependencies on the rest of the package. `fmt` renders cents as a dollar string, `kg` converts grams to kilograms exactly, and `grams_to_kg_rounded` converts grams to whole kg rounded up, using integer ceiling division to avoid float error.
