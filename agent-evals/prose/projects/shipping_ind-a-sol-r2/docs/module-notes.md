# Shipping module notes

## `shipping/__init__.py`

The package initializer exports `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote()` takes a zone and parcel weight in kilograms and returns the shipping price in integer cents. It rounds the weight up for the per-kilogram charge, adds 500 cents for parcels over 20 kg, and raises `ValueError` for parcels over 30 kg.

## `shipping/rates.py`

`RATES` stores the base charge and per-kilogram charge in cents for each zone. The module also defines the heavy surcharge threshold, the surcharge amount, and the maximum parcel weight. [Finance rate card](RATES.md)

## `shipping/utils.py`

`fmt()` formats cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole number.

## `shipping/zones.py`

`zone_for()` uses the first character of a postcode to look up its zone and defaults to C when the prefix is unknown. `zone_name()` maps A, B, and C to Metro, Regional, and Remote, respectively, and raises `KeyError` for an unknown zone code.
