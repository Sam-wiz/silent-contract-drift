# Shipping module notes

## `shipping/__init__.py`

The package exports `quote()` and `zone_for()` so callers can import both directly from `shipping`.

## `shipping/quote.py`

`quote()` returns the shipping charge in cents for a zone and parcel weight. It rounds weight up for per-kilogram pricing, applies the heavy surcharge above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` sums those charges for a list of parcels.

## `shipping/rates.py`

`RATES` stores each zone's base charge and per-kilogram charge in cents. The module also defines the surcharge amount, surcharge threshold, and weight limit from the [Finance rate card](RATES.md).

## `shipping/utils.py`

`fmt()` formats cents as a dollar string, `kg()` converts grams to kilograms, and `grams_to_kg_rounded()` converts grams to whole kilograms by rounding up.

## `shipping/zones.py`

`zone_for()` maps the first character of a postcode to a zone code and defaults to C. `zone_name()` returns Metro for A, Regional for B, and Remote for C.
