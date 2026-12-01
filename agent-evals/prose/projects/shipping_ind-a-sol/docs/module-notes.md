# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()` so callers can import them directly from `shipping`.

## `shipping/quote.py`

`quote()` takes a zone and a weight in kilograms and returns the price in cents. It rounds weight up for the per-kilogram charge, adds the heavy surcharge above 15 kg, and raises `ValueError` above 30 kg.

## `shipping/rates.py`

`RATES` stores the base and per-kilogram charges in cents for each zone. The module also defines the surcharge threshold, surcharge amount, and maximum parcel weight from the [Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` maps a postcode's first character to a zone and defaults to C for unrecognized prefixes. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively, and raises `KeyError` for unknown zone codes.
