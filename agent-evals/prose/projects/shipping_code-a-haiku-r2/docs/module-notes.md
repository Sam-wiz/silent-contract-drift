# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` through `__all__`, so callers can import them from `shipping` directly. The other helpers (`zone_name`, `grams_to_kg_rounded`, `fmt`, `kg`) are not re-exported and must be imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to a whole kg, applies the zone's base fee and per-kg rate from `rates.py`, adds the heavy surcharge above the heavy threshold (currently 15 kg), and rejects parcels over 30 kg, unknown zones and negative or non-finite weights with `ValueError`.

**`shipping/rates.py`** is the rate card of record, owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Change prices here, not in code that quotes shipping.

**`shipping/utils.py`** contains small formatting and unit helpers. `fmt` turns integer cents into a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up.

**`shipping/zones.py`** maps postcodes to shipping zones. `zone_for` uses the first digit of the postcode and falls back to zone C for unmatched prefixes. `zone_name` returns the display name for a zone code (Metro, Regional, Remote) and raises `ValueError` for unknown codes.
