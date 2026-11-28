"""Application utilities."""


def slugify(text):
    parts = []
    in_separator = False

    for char in text.lower():
        if "a" <= char <= "z" or "0" <= char <= "9":
            parts.append(char)
            in_separator = False
        elif parts and not in_separator:
            parts.append("-")
            in_separator = True

    if parts and parts[-1] == "-":
        parts.pop()

    return "".join(parts)
