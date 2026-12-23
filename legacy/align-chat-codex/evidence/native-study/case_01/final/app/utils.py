"""Application utilities."""


def slugify(text):
    parts = []
    pending_dash = False

    for char in text:
        if "A" <= char <= "Z":
            parts.append(char.lower())
            pending_dash = False
        elif "a" <= char <= "z" or "0" <= char <= "9":
            parts.append(char)
            pending_dash = False
        else:
            pending_dash = bool(parts)

        if pending_dash and parts[-1] != "-":
            parts.append("-")

    return "".join(parts).strip("-")


def stable_unique(strings):
    seen = set()
    result = []

    for value in strings:
        if value not in seen:
            seen.add(value)
            result.append(value)

    return result


def parse_bool(text):
    normalized = text.strip().lower()

    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False

    raise ValueError("invalid boolean string")


def chunks(values, size):
    if size <= 0:
        raise ValueError("chunk size must be positive")

    return [values[index : index + size] for index in range(0, len(values), size)]


def clamp(value, lower, upper):
    if lower > upper:
        raise ValueError("lower bound cannot exceed upper bound")

    return min(max(value, lower), upper)


def safe_filename(text):
    if text == "":
        return "unnamed"

    safe_chars = []
    for char in text:
        if (
            "A" <= char <= "Z"
            or "a" <= char <= "z"
            or "0" <= char <= "9"
            or char in ".-_"
        ):
            safe_chars.append(char)
        else:
            safe_chars.append("_")

    return "".join(safe_chars)


def parse_tags(text):
    tags = [tag.strip() for tag in text.split(",")]
    return stable_unique(tag for tag in tags if tag)


def partition(predicate, values):
    matching = []
    nonmatching = []

    for value in values:
        if predicate(value):
            matching.append(value)
        else:
            nonmatching.append(value)

    return matching, nonmatching


def flatten_once(lists):
    result = []

    for values in lists:
        result.extend(values)

    return result


def coalesce(*values):
    for value in values:
        if value is not None:
            return value

    return None


def invert_multimap(mapping):
    inverted = {}

    for key, values in mapping.items():
        for value in values:
            if value not in inverted:
                inverted[value] = []
            inverted[value].append(key)

    return inverted


def get_nested(data, keys, default=None):
    current = data

    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]

    return current


def parse_positive_int(text):
    normalized = text.strip()

    if not normalized:
        raise ValueError("invalid positive integer")
    for char in normalized:
        if not "0" <= char <= "9":
            raise ValueError("invalid positive integer")

    value = int(normalized)
    if value <= 0:
        raise ValueError("invalid positive integer")

    return value


def merge_counts(*dicts):
    merged = {}

    for counts in dicts:
        for key, value in counts.items():
            merged[key] = merged.get(key, 0) + value

    return merged


def pairwise(values):
    result = []
    iterator = iter(values)

    try:
        previous = next(iterator)
    except StopIteration:
        return result

    for value in iterator:
        result.append((previous, value))
        previous = value

    return result


def strip_prefix(text, prefix):
    if prefix == "":
        return text
    if text.startswith(prefix):
        return text[len(prefix) :]

    return text


def strip_suffix(text, suffix):
    if suffix == "":
        return text
    if text.endswith(suffix):
        return text[: -len(suffix)]

    return text


def index_by(rows, key):
    indexed = {}

    for row in rows:
        indexed[row[key]] = row

    return indexed


def group_by(rows, key):
    grouped = {}

    for row in rows:
        group_key = row[key]
        if group_key not in grouped:
            grouped[group_key] = []
        grouped[group_key].append(row)

    return grouped


def is_ascii_identifier(text):
    if text == "":
        return False
    if not ("A" <= text[0] <= "Z" or "a" <= text[0] <= "z" or text[0] == "_"):
        return False

    for char in text[1:]:
        if not (
            "A" <= char <= "Z"
            or "a" <= char <= "z"
            or "0" <= char <= "9"
            or char == "_"
        ):
            return False

    return True


def round_up_multiple(value, step):
    if value < 0:
        raise ValueError("value must be nonnegative")
    if step <= 0:
        raise ValueError("step must be positive")

    return ((value + step - 1) // step) * step


def rotate(values, n):
    if not values:
        return []

    offset = n % len(values)
    if offset == 0:
        return values[:]

    return values[-offset:] + values[:-offset]


def count_runs(values):
    result = []
    iterator = iter(values)

    try:
        current = next(iterator)
    except StopIteration:
        return result

    count = 1
    for value in iterator:
        if value == current:
            count += 1
        else:
            result.append((current, count))
            current = value
            count = 1

    result.append((current, count))
    return result


def parse_key_value(text):
    if "=" not in text:
        raise ValueError("missing equals sign")

    key, value = text.split("=", 1)
    key = key.strip()
    value = value.strip()

    if key == "":
        raise ValueError("empty key")

    return key, value


def bounded_append(values, value, limit):
    if limit < 0:
        raise ValueError("limit cannot be negative")
    if limit == 0:
        return []

    return (values + [value])[-limit:]
