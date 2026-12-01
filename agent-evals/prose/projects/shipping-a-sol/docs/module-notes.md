# Shipping module notes

## `__init__.py`

The package exposes `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `quote.py`

`quote()` returns the shipping charge in cents for a zone and parcel weight. It rounds weight up for the per-kilogram charge, adds the heavy surcharge above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` adds up the charges for a list of parcels.

## `rates.py`

This module stores each zone’s base charge and per-kilogram charge in cents, along with the heavy surcharge, its weight threshold, and the maximum accepted weight. The values come from the [Finance rate card](RATES.md).

## `utils.py`

`fmt()` formats cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `zones.py`

`zone_for()` maps the first character of a postcode to a zone code and defaults to C for unrecognized prefixes. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively.
