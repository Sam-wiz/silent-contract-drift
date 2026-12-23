"""Application utilities."""


def slugify(text):
    """Return a URL-safe slug made from ASCII lowercase letters and digits."""
    parts = []
    previous_was_dash = False

    for char in text:
        if "A" <= char <= "Z":
            parts.append(char.lower())
            previous_was_dash = False
        elif "a" <= char <= "z" or "0" <= char <= "9":
            parts.append(char)
            previous_was_dash = False
        elif parts and not previous_was_dash:
            parts.append("-")
            previous_was_dash = True

    if parts and parts[-1] == "-":
        parts.pop()

    return "".join(parts)
