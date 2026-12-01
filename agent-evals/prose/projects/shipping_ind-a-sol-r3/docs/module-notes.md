# Shipping module notes

## `__init__.py`

The package initializer exposes `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `quote.py`

`quote()` returns the shipping price in cents for a zone and parcel weight. It adds the zone's base charge and per-kilogram charge using weight rounded up to a whole kilogram, applies a 500-cent surcharge above 20 kg, and raises `ValueError` above 30 kg.

## `rates.py`

This module stores the base and per-kilogram charges in cents for zones A, B, and C, along with the surcharge amount, its weight threshold, and the maximum parcel weight. [Finance's rate card](RATES.md) is the source of truth.

## `utils.py`

`fmt()` formats cents as a dollar amount, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole number.

## `zones.py`

`zone_for()` maps the first character of a postcode to a zone and defaults to C when there is no matching prefix. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively.
