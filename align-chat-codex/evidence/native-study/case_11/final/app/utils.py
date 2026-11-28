"""Application utilities."""

import re


def slugify(text):
    """Return a URL-style slug using lowercase ASCII letters and digits."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def stable_unique(strings):
    """Return distinct strings, preserving first occurrence order."""
    seen = set()
    unique = []
    for value in strings:
        if value not in seen:
            seen.add(value)
            unique.append(value)
    return unique


def parse_bool(text):
    """Parse a string boolean value."""
    normalized = text.strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False
    raise ValueError(f"invalid boolean value: {text!r}")


def chunks(values, size):
    """Split a list into lists of at most size elements."""
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [values[index:index + size] for index in range(0, len(values), size)]


def clamp(value, lower, upper):
    """Bound value inclusively between lower and upper."""
    if lower > upper:
        raise ValueError("lower bound cannot exceed upper bound")
    return min(max(value, lower), upper)


def safe_filename(text):
    """Return a filesystem-friendly filename."""
    if text == "":
        return "unnamed"
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)


def parse_tags(text):
    """Parse comma-separated tags, preserving first occurrence order."""
    return stable_unique(value for value in (part.strip() for part in text.split(",")) if value)


def partition(predicate, values):
    """Return matching and nonmatching values while preserving order."""
    matching = []
    nonmatching = []
    for value in values:
        if predicate(value):
            matching.append(value)
        else:
            nonmatching.append(value)
    return matching, nonmatching


def flatten_once(lists):
    """Flatten one level from an iterable of lists."""
    flattened = []
    for values in lists:
        flattened.extend(values)
    return flattened


def coalesce(*values):
    """Return the first value that is not None."""
    for value in values:
        if value is not None:
            return value
    return None


def invert_multimap(mapping):
    """Turn key-to-values mapping into value-to-keys mapping."""
    inverted = {}
    for key, values in mapping.items():
        for value in values:
            inverted.setdefault(value, []).append(key)
    return inverted


def get_nested(mapping, keys, default=None):
    """Traverse nested dictionaries with a list of keys."""
    value = mapping
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            return default
        value = value[key]
    return value


def parse_positive_int(text):
    """Parse a positive integer from a stripped ASCII digit string."""
    normalized = text.strip()
    if not re.fullmatch(r"[0-9]+", normalized):
        raise ValueError(f"invalid positive integer: {text!r}")
    value = int(normalized)
    if value <= 0:
        raise ValueError(f"invalid positive integer: {text!r}")
    return value


def merge_counts(*dicts):
    """Sum values for equal keys across dictionaries."""
    merged = {}
    for counts in dicts:
        for key, value in counts.items():
            merged[key] = merged.get(key, 0) + value
    return merged


def pairwise(values):
    """Return adjacent pairs as a list of tuples."""
    pairs = []
    iterator = iter(values)
    try:
        previous = next(iterator)
    except StopIteration:
        return pairs
    for value in iterator:
        pairs.append((previous, value))
        previous = value
    return pairs


def strip_prefix(text, prefix):
    """Remove prefix at most once when present."""
    if text.startswith(prefix):
        return text[len(prefix):]
    return text


def strip_suffix(text, suffix):
    """Remove suffix at most once when present."""
    if suffix and text.endswith(suffix):
        return text[:-len(suffix)]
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
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text) is not None


def round_up_multiple(value, step):
    """Round a nonnegative integer up to a positive step multiple."""
    if value < 0:
        raise ValueError("value must be nonnegative")
    if step <= 0:
        raise ValueError("step must be positive")
    remainder = value % step
    if remainder == 0:
        return value
    return value + step - remainder


def rotate(values, n):
    """Return a new list rotated right by n positions."""
    if not values:
        return []
    shift = n % len(values)
    if shift == 0:
        return values[:]
    return values[-shift:] + values[:-shift]


def count_runs(values):
    """Return value and count pairs for adjacent equal values."""
    runs = []
    iterator = iter(values)
    try:
        current = next(iterator)
    except StopIteration:
        return runs
    count = 1
    for value in iterator:
        if value == current:
            count += 1
        else:
            runs.append((current, count))
            current = value
            count = 1
    runs.append((current, count))
    return runs


def parse_key_value(text):
    """Split text into stripped key and value at the first equals sign."""
    if "=" not in text:
        raise ValueError(f"missing equals sign: {text!r}")
    key, value = text.split("=", 1)
    key = key.strip()
    if key == "":
        raise ValueError(f"empty key: {text!r}")
    return key, value.strip()


def bounded_append(values, value, limit):
    """Append a value and return at most the last limit elements."""
    if limit < 0:
        raise ValueError("limit cannot be negative")
    if limit == 0:
        return []
    return (values + [value])[-limit:]
