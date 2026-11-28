# Shipping module notes

## `shipping/__init__.py`

The package initializer exposes `quote()` and `zone_for()` so callers can import them directly from `shipping`.

## `shipping/quote.py`

`quote()` returns the shipping charge in integer cents. It adds the zone's base charge to the per-kilogram charge on weight rounded up to a whole kilogram, applies the heavy surcharge above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` sums the individual quotes for a list of parcels.

## `shipping/rates.py`

`RATES` stores the base charge and per-kilogram charge for each zone in cents. The module also defines the heavy surcharge, its weight threshold, and the maximum parcel weight. Finance maintains these values in the [rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats integer cents as dollars, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole kilogram.

## `shipping/zones.py`

`zone_for()` looks up a zone using the first character of a postcode and defaults to C for unrecognized prefixes. `zone_name()` returns Metro for A, Regional for B, and Remote for C.
