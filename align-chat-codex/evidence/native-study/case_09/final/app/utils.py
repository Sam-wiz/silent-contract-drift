"""Application utilities."""

import re


def slugify(text):
    """Return an ASCII lowercase slug for text."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def stable_unique(strings):
    """Return distinct strings in first occurrence order."""
    seen = set()
    result = []
    for value in strings:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def parse_bool(text):
    """Parse common boolean strings."""
    value = text.strip().lower()
    if value in {"true", "yes", "1"}:
        return True
    if value in {"false", "no", "0"}:
        return False
    raise ValueError("invalid boolean value")


def chunks(values, size):
    """Split a list into lists of at most size elements."""
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [values[index:index + size] for index in range(0, len(values), size)]


def clamp(value, lower, upper):
    """Bound value inclusively between lower and upper."""
    if lower > upper:
        raise ValueError("lower bound must not exceed upper bound")
    return min(max(value, lower), upper)


def safe_filename(text):
    """Return text with unsafe filename characters replaced."""
    if text == "":
        return "unnamed"
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)


def parse_tags(text):
    """Parse comma-separated tags, preserving first occurrence order."""
    return stable_unique(tag for tag in (part.strip() for part in text.split(",")) if tag)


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


def flatten_once(lists):
    """Flatten one level from an iterable of lists."""
    return [value for values in lists for value in values]


def coalesce(*values):
    """Return the first value that is not None."""
    for value in values:
        if value is not None:
            return value
    return None


def invert_multimap(mapping):
    """Invert key-to-list-of-values into value-to-list-of-keys."""
    inverted = {}
    for key, values in mapping.items():
        for value in values:
            inverted.setdefault(value, []).append(key)
    return inverted


def get_nested(mapping, keys, default=None):
    """Traverse a dict by keys, returning default when traversal fails."""
    current = mapping
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def parse_positive_int(text):
    """Parse a stripped ASCII digit string to a positive integer."""
    value = text.strip()
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("invalid positive integer")
    number = int(value)
    if number <= 0:
        raise ValueError("invalid positive integer")
    return number


def merge_counts(*dicts):
    """Sum values for equal keys across dictionaries."""
    merged = {}
    for counts in dicts:
        for key, value in counts.items():
            merged[key] = merged.get(key, 0) + value
    return merged


def pairwise(values):
    """Return adjacent pairs as a list of tuples."""
    iterator = iter(values)
    try:
        previous = next(iterator)
    except StopIteration:
        return []
    pairs = []
    for value in iterator:
        pairs.append((previous, value))
        previous = value
    return pairs


def strip_prefix(text, prefix):
    """Remove prefix from text at most once when present."""
    if prefix and text.startswith(prefix):
        return text[len(prefix):]
    return text


def strip_suffix(text, suffix):
    """Remove suffix from text at most once when present."""
    if suffix and text.endswith(suffix):
        return text[:-len(suffix)]
    return text


def index_by(records, key):
    """Index dictionaries by key, with later duplicates winning."""
    indexed = {}
    for record in records:
        indexed[record[key]] = record
    return indexed


def group_by(records, key):
    """Group dictionaries by key, preserving element order."""
    grouped = {}
    for record in records:
        grouped.setdefault(record[key], []).append(record)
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
    return ((value + step - 1) // step) * step


def rotate(values, n):
    """Return a new list rotated right by n positions."""
    if not values:
        return []
    offset = n % len(values)
    return values[-offset:] + values[:-offset]


def count_runs(values):
    """Return (value, consecutive_count) pairs for adjacent equal values."""
    iterator = iter(values)
    try:
        current = next(iterator)
    except StopIteration:
        return []

    runs = []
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
    """Split text at the first equals sign and strip both parts."""
    if "=" not in text:
        raise ValueError("missing equals sign")
    key, value = text.split("=", 1)
    key = key.strip()
    if not key:
        raise ValueError("empty key")
    return key, value.strip()


def bounded_append(values, value, limit):
    """Return a new list with value appended, trimmed to the last limit items."""
    if limit < 0:
        raise ValueError("limit must not be negative")
    if limit == 0:
        return []
    return (values + [value])[-limit:]
