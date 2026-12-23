"""Application utilities."""

import re


def slugify(text):
    """Return an ASCII lowercase/digit slug separated by single dashes."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower())
    return slug.strip("-")
