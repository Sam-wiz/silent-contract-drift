# Module notes

## `shipping/__init__.py`

Package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other names, such as `zone_name`, `rates` and the helpers in `utils`, are imported from their own modules.

## `shipping/quote.py`

Holds `quote(zone, weight_kg)`, which returns a price in cents. It rounds the weight up to a whole kg, prices it as base + per-kg × rounded weight, and adds the heavy surcharge for parcels over 15 kg. `quote_many(parcels)` sums `quote` over a list of `(zone, weight_kg)` pairs, quoting each parcel separately. It raises `ValueError` for an unknown zone, a weight of zero or less, or a parcel over 30 kg. All numbers come from `rates.py`; none are hard-coded here.

## `shipping/rates.py`

The rate card as Python data: the `RATES` table (zone → base and per-kg cents) plus the heavy threshold, surcharge and maximum-weight constants. It is a hand-maintained copy of `docs/RATES.md`, which Finance owns and which is the source of truth. When the card changes, edit this file to match.

## `shipping/zones.py`

Postcode and zone lookup. `zone_for(postcode)` maps the first character of a postcode to a zone letter, and anything unrecognised falls back to "C". `zone_name(zone)` turns a letter into a display name: A is Metro, B is Regional and C is Remote. It raises `ValueError` for an unknown letter.

## `shipping/utils.py`

Small helpers that don't belong elsewhere. `fmt` formats cents as a dollar string, `kg` converts grams to kg without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up. Nothing in the package calls these yet.
