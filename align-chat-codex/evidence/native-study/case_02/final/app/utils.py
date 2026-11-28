"""Application utilities."""


def slugify(text):
    parts = []
    previous_was_dash = True

    for char in text:
        if "a" <= char <= "z" or "0" <= char <= "9":
            parts.append(char)
            previous_was_dash = False
        elif "A" <= char <= "Z":
            parts.append(char.lower())
            previous_was_dash = False
        elif not previous_was_dash:
            parts.append("-")
            previous_was_dash = True

    if parts and parts[-1] == "-":
        parts.pop()

    return "".join(parts)
