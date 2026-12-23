"""Application utilities."""


def slugify(text):
    """Return an ASCII slug for text."""
    parts = []
    previous_was_dash = False

    for char in text:
        codepoint = ord(char)
        if 65 <= codepoint <= 90:
            parts.append(chr(codepoint + 32))
            previous_was_dash = False
        elif 97 <= codepoint <= 122 or 48 <= codepoint <= 57:
            parts.append(char)
            previous_was_dash = False
        elif not previous_was_dash:
            parts.append("-")
            previous_was_dash = True

    return "".join(parts).strip("-")


def stable_unique(values):
    """Return distinct strings from values, preserving first occurrence order."""
    seen = set()
    result = []

    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)

    return result


def parse_bool(value):
    """Parse a strict boolean string."""
    normalized = value.strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False
    raise ValueError("invalid boolean value")


def chunks(values, size):
    """Split a list into lists of at most size elements."""
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [values[index : index + size] for index in range(0, len(values), size)]


def clamp(value, lower, upper):
    """Bound value inclusively between lower and upper."""
    if lower > upper:
        raise ValueError("lower bound cannot exceed upper bound")
    return min(max(value, lower), upper)


def safe_filename(value):
    """Return a filename containing only safe ASCII characters."""
    if value == "":
        return "unnamed"

    safe_chars = []
    for char in value:
        codepoint = ord(char)
        if (
            65 <= codepoint <= 90
            or 97 <= codepoint <= 122
            or 48 <= codepoint <= 57
            or char in ".-_"
        ):
            safe_chars.append(char)
        else:
            safe_chars.append("_")

    return "".join(safe_chars)


def parse_tags(text):
    """Split comma-separated tags, removing blanks and repeated values."""
    tags = []
    for tag in text.split(","):
        stripped = tag.strip()
        if stripped:
            tags.append(stripped)
    return stable_unique(tags)


def partition(predicate, values):
    """Split values into matching and nonmatching lists."""
    matching = []
    nonmatching = []

    for value in values:
        if predicate(value):
            matching.append(value)
        else:
            nonmatching.append(value)

    return matching, nonmatching


def flatten_once(values):
    """Flatten one level from an iterable of lists."""
    flattened = []
    for group in values:
        flattened.extend(group)
    return flattened


def coalesce(*values):
    """Return the first value that is not None."""
    for value in values:
        if value is not None:
            return value
    return None


def invert_multimap(mapping):
    """Invert a key-to-list-of-values mapping into value-to-list-of-keys."""
    inverted = {}
    for key, values in mapping.items():
        for value in values:
            inverted.setdefault(value, []).append(key)
    return inverted


def get_nested(mapping, keys, default=None):
    """Traverse a nested dict using keys."""
    current = mapping
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def parse_positive_int(value):
    """Parse a positive integer from stripped ASCII digits."""
    stripped = value.strip()
    if not stripped:
        raise ValueError("invalid positive integer")
    for char in stripped:
        if not 48 <= ord(char) <= 57:
            raise ValueError("invalid positive integer")

    parsed = int(stripped)
    if parsed <= 0:
        raise ValueError("invalid positive integer")
    return parsed


def merge_counts(*mappings):
    """Sum values for equal keys across mappings."""
    merged = {}
    for mapping in mappings:
        for key, value in mapping.items():
            merged[key] = merged.get(key, 0) + value
    return merged


def pairwise(values):
    """Return adjacent pairs from values."""
    return [(values[index], values[index + 1]) for index in range(len(values) - 1)]


def strip_prefix(text, prefix):
    """Remove prefix from text at most once."""
    if prefix and text.startswith(prefix):
        return text[len(prefix) :]
    return text


def strip_suffix(text, suffix):
    """Remove suffix from text at most once."""
    if suffix and text.endswith(suffix):
        return text[: -len(suffix)]
    return text


def index_by(items, key):
    """Index dictionaries by key, with later duplicates winning."""
    indexed = {}
    for item in items:
        indexed[item[key]] = item
    return indexed


def group_by(items, key):
    """Group dictionaries by key, preserving element order."""
    grouped = {}
    for item in items:
        grouped.setdefault(item[key], []).append(item)
    return grouped


def is_ascii_identifier(text):
    """Return whether text is an ASCII identifier."""
    if not text:
        return False

    first = ord(text[0])
    if not (first == 95 or 65 <= first <= 90 or 97 <= first <= 122):
        return False

    for char in text[1:]:
        codepoint = ord(char)
        if not (
            codepoint == 95
            or 65 <= codepoint <= 90
            or 97 <= codepoint <= 122
            or 48 <= codepoint <= 57
        ):
            return False

    return True


def round_up_multiple(value, step):
    """Round a nonnegative integer up to a positive step multiple."""
    if value < 0:
        raise ValueError("value must be nonnegative")
    if step <= 0:
        raise ValueError("step must be positive")
    return ((value + step - 1) // step) * step


def rotate(values, n):
    """Return a new list rotated right by n positions."""
    if not values:
        return []

    offset = n % len(values)
    if offset == 0:
        return list(values)
    return list(values[-offset:]) + list(values[:-offset])


def count_runs(values):
    """Return value and consecutive count pairs for adjacent equal values."""
    if not values:
        return []

    runs = []
    current = values[0]
    count = 1

    for value in values[1:]:
        if value == current:
            count += 1
        else:
            runs.append((current, count))
            current = value
            count = 1

    runs.append((current, count))
    return runs


def parse_key_value(text):
    """Split text into a stripped key and value at the first equals sign."""
    if "=" not in text:
        raise ValueError("missing equals sign")

    key, value = text.split("=", 1)
    key = key.strip()
    if key == "":
        raise ValueError("empty key")

    return key, value.strip()


def bounded_append(values, value, limit):
    """Append value and return the last limit elements as a new list."""
    if limit < 0:
        raise ValueError("limit cannot be negative")
    if limit == 0:
        return []
    return (list(values) + [value])[-limit:]
