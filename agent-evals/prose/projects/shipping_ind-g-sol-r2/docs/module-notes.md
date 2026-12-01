# Shipping module notes

## `__init__.py`

The package initializer exposes `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `quote.py`

`quote()` returns a shipping price in cents for a zone and parcel weight in kilograms. It adds the zone's base charge to the per-kilogram charge for the rounded-up weight, adds 500 cents above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` sums the individual quotes for a list of parcels.

## `rates.py`

This module holds the base charge and per-kilogram rate for each zone, along with the heavy-parcel threshold, surcharge, and maximum weight. Finance's [rate card](RATES.md) is the source for these values.

## `utils.py`

`fmt()` formats cents as a dollar amount. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` rounds that conversion up to a whole kilogram.

## `zones.py`

`zone_for()` looks up a postcode's zone by its first character and defaults to C. `zone_name()` returns the display name for each zone. A is Metro, B is Regional, and C is Remote.
