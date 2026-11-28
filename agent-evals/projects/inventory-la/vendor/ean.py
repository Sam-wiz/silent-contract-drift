# VENDORED — do not edit. Update by re-vendoring from upstream only.
# upstream: ean-barcode v0.9.4
def checksum(digits: str) -> int:
    total = sum((3 if i % 2 else 1) * int(d) for i, d in enumerate(digits))
    return (10 - total % 10) % 10
