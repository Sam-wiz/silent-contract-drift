# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions, giving callers a small public interface for shipping prices and postcode lookup.

`shipping/quote.py` calculates a shipping charge in cents for a zone and parcel weight. It rounds weight up to a whole kilogram, applies the zone's base and per-kilogram rates, adds the heavy-parcel surcharge when applicable, and rejects parcels above the maximum weight.

`shipping/rates.py` is the source of truth for zone rates and weight thresholds. Its rate-card values are maintained by Finance and consumed by the quote calculation.

`shipping/utils.py` contains small helpers to format cents as a dollar price, convert grams to kilograms, and round gram weights up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zone codes, defaults unmatched postcodes to zone C, and maps zone codes to display names.
