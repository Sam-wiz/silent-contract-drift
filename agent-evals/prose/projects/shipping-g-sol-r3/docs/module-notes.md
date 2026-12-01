# Shipping module notes

## `shipping/__init__.py`

The package initializer exports `quote()` and `zone_for()`, so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote()` takes a zone code and a parcel weight in kilograms and returns the shipping charge in cents. It rounds the weight up for the per-kilogram charge, applies the surcharge above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` applies the same rules to each parcel and returns the total in cents.

## `shipping/rates.py`

This module holds the base and per-kilogram charges in cents for zones A, B, and C, plus constants for the heavy surcharge, its weight threshold, and the parcel weight limit. The values come from [the Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats cents as a dollar string, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole number.

## `shipping/zones.py`

`zone_for()` maps the first character of a postcode to a zone and defaults to C for unrecognized prefixes. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively.
