# Shipping modules

**`shipping/__init__.py`** exposes `quote()` and `zone_for()` as package-level imports.

**`shipping/quote.py`** calculates shipping charges in cents. `quote()` rounds weight up for the per-kilogram charge, applies the heavy surcharge above 15 kg, and raises `ValueError` above 30 kg. `quote_many()` sums the charges for a list of parcels.

**`shipping/rates.py`** holds the base and per-kilogram charges in cents for each zone, along with the heavy surcharge, its threshold, and the maximum parcel weight. Finance’s [rate card](RATES.md) is the source of truth.

**`shipping/utils.py`** provides `fmt()` to display cents as dollars, `kg()` to convert grams to kilograms, and `grams_to_kg_rounded()` to round that conversion up to a whole kilogram.

**`shipping/zones.py`** maps the first character of a postcode to a zone and defaults to C for unrecognized prefixes. `zone_name()` returns Metro, Regional, or Remote for zones A, B, or C, respectively.
