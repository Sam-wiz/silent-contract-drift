# Shipping module notes

## `shipping/__init__.py`

The package exposes `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote()` returns a shipping charge in cents for a zone and parcel weight in kilograms. It rounds weight up for the per-kilogram charge, adds the heavy surcharge above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` sums the individual quotes for a list of parcels.

## `shipping/rates.py`

`RATES` stores the base and per-kilogram charges in cents for each zone. The module also defines the heavy surcharge, its weight threshold, and the maximum parcel weight from [Finance’s rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds the converted weight up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` looks up a zone from the first character of a postcode and defaults to C. `zone_name()` maps A, B, and C to Metro, Regional, and Remote respectively and raises `KeyError` for unknown codes.
