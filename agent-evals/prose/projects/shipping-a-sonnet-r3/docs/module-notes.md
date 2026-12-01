# Module notes

## `shipping/__init__.py`

Package entry point. Re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. Other helpers (`zone_name`, `utils`, `rates`) are imported from their own modules.

## `shipping/rates.py`

The rate card as code, generated from `docs/RATES.md`, which stays the source of truth. `RATES` maps each zone letter to `(base cents, per-kg cents)`, and three constants hold the heavy-parcel threshold (20 kg), the heavy surcharge (500 cents) and the maximum accepted weight (30 kg). Change prices in the rate card first, then update this file to match.

## `shipping/quote.py`

`quote(zone, weight_kg)` returns a price in cents: base plus per-kg times the weight rounded up to a whole kg, plus the surcharge when the parcel is over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. All prices and limits come from `rates.py`.

## `shipping/zones.py`

Postcode-to-zone lookup. `zone_for(postcode)` maps the first character of the postcode to zone A, B or C and falls back to C for anything unrecognised. `zone_name(zone)` turns a zone letter into its display name (Metro, Regional, Remote) and raises `KeyError` for an unknown letter.

## `shipping/utils.py`

Small helpers. `fmt(cents)` renders cents as a dollar string, `kg(grams)` converts grams to kilograms exactly, and `grams_to_kg_rounded(grams)` converts grams to whole kilograms rounded up. None of them validate their input.
