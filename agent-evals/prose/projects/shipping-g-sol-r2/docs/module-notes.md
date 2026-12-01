# Shipping modules

## `__init__.py`

The package exports `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `quote.py`

`quote()` returns the shipping price in integer cents. It adds the zone's base charge to the per-kilogram charge for the weight rounded up to a whole kilogram, adds the heavy surcharge for parcels over 15 kg, and raises `ValueError` for parcels over 30 kg. `quote_many()` sums the individual quotes for a list of parcels.

## `rates.py`

`RATES` stores the base charge and per-kilogram price in cents for zones A, B, and C. The module also defines the heavy surcharge amount, its weight threshold, and the maximum parcel weight. Finance's [rate card](RATES.md) is the source of truth for these values.

## `utils.py`

`fmt()` formats cents as a dollar string. `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to kilograms and rounds up to a whole kilogram.

## `zones.py`

`zone_for()` looks up the zone by the first character of a postcode and defaults to zone C when the prefix has no mapping. `zone_name()` returns Metro, Regional, or Remote for zones A, B, and C respectively.
