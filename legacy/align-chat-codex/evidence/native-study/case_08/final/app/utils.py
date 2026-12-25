"""Application utilities."""

import re


def slugify(text):
    """Return a URL-safe slug using lowercase ASCII letters and digits."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
