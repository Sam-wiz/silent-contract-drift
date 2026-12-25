import unittest

from app.utils import (
    bounded_append,
    chunks,
    clamp,
    coalesce,
    count_runs,
    flatten_once,
    get_nested,
    group_by,
    index_by,
    invert_multimap,
    is_ascii_identifier,
    merge_counts,
    pairwise,
    partition,
    parse_bool,
    parse_key_value,
    parse_positive_int,
    parse_tags,
    round_up_multiple,
    rotate,
    safe_filename,
    slugify,
    stable_unique,
    strip_prefix,
    strip_suffix,
)


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_preserves_digits(self):
        self.assertEqual(slugify("Invoice ABC 123"), "invoice-abc-123")

    def test_replaces_other_runs_with_single_dash(self):
        self.assertEqual(slugify("one___two / three"), "one-two-three")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify(" -- Hello, world! -- "), "hello-world")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")

    def test_returns_empty_string_when_no_slug_characters(self):
        self.assertEqual(slugify("你好 !!!"), "")


class StableUniqueTests(unittest.TestCase):
    def test_returns_distinct_strings_in_first_occurrence_order(self):
        values = ["paid", "open", "paid", "void", "open", "settled"]
        self.assertEqual(stable_unique(values), ["paid", "open", "void", "settled"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])

    def test_accepts_generators(self):
        values = (value for value in ["a", "b", "a", "c", "b"])
        self.assertEqual(stable_unique(values), ["a", "b", "c"])

    def test_string_comparison_is_case_sensitive(self):
        self.assertEqual(stable_unique(["USD", "usd", "USD"]), ["USD", "usd"])


class ParseBoolTests(unittest.TestCase):
    def test_parses_truthy_strings(self):
        for value in ["true", "yes", "1"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), True)

    def test_parses_falsy_strings(self):
        for value in ["false", "no", "0"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), False)

    def test_strips_whitespace_and_ignores_case(self):
        self.assertIs(parse_bool("  YeS\n"), True)
        self.assertIs(parse_bool("\tFALSE  "), False)

    def test_rejects_unknown_values(self):
        for value in ["", "truthy", "2", "none"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_bool(value)


class ChunksTests(unittest.TestCase):
    def test_splits_list_into_chunks_of_at_most_size(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_exact_multiple_has_no_empty_tail(self):
        self.assertEqual(chunks(["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]])

    def test_size_larger_than_input_returns_single_chunk(self):
        self.assertEqual(chunks([1, 2], 5), [[1, 2]])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(chunks([], 3), [])

    def test_rejects_non_positive_size(self):
        for size in [0, -1]:
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    chunks([1, 2, 3], size)


class ClampTests(unittest.TestCase):
    def test_returns_value_when_inside_bounds(self):
        self.assertEqual(clamp(5, 1, 10), 5)

    def test_bounds_to_lower_limit_inclusively(self):
        self.assertEqual(clamp(-2, 0, 10), 0)
        self.assertEqual(clamp(0, 0, 10), 0)

    def test_bounds_to_upper_limit_inclusively(self):
        self.assertEqual(clamp(12, 0, 10), 10)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_allows_equal_lower_and_upper(self):
        self.assertEqual(clamp(3, 5, 5), 5)

    def test_rejects_inverted_bounds(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_preserves_ascii_letters_digits_and_allowed_punctuation(self):
        self.assertEqual(safe_filename("Report-2026_09.09.csv"), "Report-2026_09.09.csv")

    def test_replaces_each_disallowed_character_with_underscore(self):
        self.assertEqual(safe_filename("bad name?/x"), "bad_name__x")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("café-東京.txt"), "caf_-__.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")

    def test_only_disallowed_non_empty_input_returns_underscores(self):
        self.assertEqual(safe_filename("  "), "__")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text(self):
        self.assertEqual(parse_tags("alpha,beta,gamma"), ["alpha", "beta", "gamma"])

    def test_strips_whitespace(self):
        self.assertEqual(parse_tags(" alpha, beta ,\tgamma\n"), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags(",alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])


class PartitionTests(unittest.TestCase):
    def test_splits_matching_and_nonmatching_values_preserving_order(self):
        matching, nonmatching = partition(lambda value: value % 2 == 0, [1, 2, 3, 4, 5])
        self.assertEqual(matching, [2, 4])
        self.assertEqual(nonmatching, [1, 3, 5])

    def test_empty_input_returns_two_empty_lists(self):
        self.assertEqual(partition(bool, []), ([], []))

    def test_all_matching_values(self):
        self.assertEqual(partition(lambda value: value > 0, [1, 2, 3]), ([1, 2, 3], []))

    def test_all_nonmatching_values(self):
        self.assertEqual(partition(lambda value: value.startswith("x"), ["a", "b"]), ([], ["a", "b"]))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_from_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_without_adding_values(self):
        self.assertEqual(flatten_once([[1], [], [2, 3], []]), [1, 2, 3])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_accepts_outer_generators(self):
        values = (chunk for chunk in [["a"], ["b", "c"]])
        self.assertEqual(flatten_once(values), ["a", "b", "c"])

    def test_flattens_only_one_level(self):
        self.assertEqual(flatten_once([[[1]], [[2], [3]]]), [[1], [2], [3]])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_value(self):
        self.assertEqual(coalesce(None, "fallback", "later"), "fallback")

    def test_returns_none_when_all_values_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_when_no_values_are_provided(self):
        self.assertIsNone(coalesce())

    def test_keeps_falsey_values(self):
        for value in [False, 0, "", [], {}]:
            with self.subTest(value=value):
                self.assertIs(coalesce(None, value, "fallback"), value)


class InvertMultimapTests(unittest.TestCase):
    def test_inverts_values_to_keys_preserving_source_order(self):
        mapping = {"a": ["red", "blue"], "b": ["blue"], "c": ["red"]}
        self.assertEqual(invert_multimap(mapping), {"red": ["a", "c"], "blue": ["a", "b"]})

    def test_retains_duplicate_values_within_a_key(self):
        self.assertEqual(invert_multimap({"a": ["red", "red"]}), {"red": ["a", "a"]})

    def test_retains_duplicate_values_across_keys(self):
        mapping = {"a": ["red"], "b": ["red", "red"]}
        self.assertEqual(invert_multimap(mapping), {"red": ["a", "b", "b"]})

    def test_empty_value_lists_do_not_add_entries(self):
        self.assertEqual(invert_multimap({"a": [], "b": ["blue"]}), {"blue": ["b"]})

    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_traverses_nested_dicts_by_keys(self):
        mapping = {"order": {"customer": {"id": "cus_123"}}}
        self.assertEqual(get_nested(mapping, ["order", "customer", "id"]), "cus_123")

    def test_returns_none_for_absent_key_by_default(self):
        mapping = {"order": {"customer": {}}}
        self.assertIsNone(get_nested(mapping, ["order", "customer", "id"]))

    def test_returns_custom_default_for_absent_key(self):
        mapping = {"order": {}}
        self.assertEqual(get_nested(mapping, ["order", "total"], default=0), 0)

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        mapping = {"order": {"customer": "cus_123"}}
        self.assertEqual(get_nested(mapping, ["order", "customer", "id"], default="missing"), "missing")

    def test_empty_keys_returns_input(self):
        mapping = {"order": {"id": "ord_123"}}
        self.assertIs(get_nested(mapping, []), mapping)


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_stripped_ascii_digits_greater_than_zero(self):
        self.assertEqual(parse_positive_int("  42\n"), 42)

    def test_preserves_numeric_value_with_leading_zeroes(self):
        self.assertEqual(parse_positive_int("007"), 7)

    def test_rejects_zero(self):
        for value in ["0", "000"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_signs_and_decimal_points(self):
        for value in ["+1", "-1", "1.0"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_empty_or_non_digit_text(self):
        for value in ["", "   ", "12a"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_non_ascii_digits(self):
        with self.assertRaises(ValueError):
            parse_positive_int("１２")


class MergeCountsTests(unittest.TestCase):
    def test_sums_values_for_equal_keys(self):
        self.assertEqual(merge_counts({"a": 2, "b": 1}, {"a": 3, "c": 4}), {"a": 5, "b": 1, "c": 4})

    def test_accepts_any_number_of_dicts(self):
        result = merge_counts({"a": 1}, {"a": 2, "b": 3}, {"b": 4})
        self.assertEqual(result, {"a": 3, "b": 7})

    def test_no_inputs_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

    def test_empty_dicts_do_not_change_result(self):
        self.assertEqual(merge_counts({}, {"a": 1}, {}), {"a": 1})

    def test_returns_new_dict_without_mutating_inputs(self):
        first = {"a": 1}
        second = {"a": 2}
        result = merge_counts(first, second)
        self.assertEqual(result, {"a": 3})
        self.assertEqual(first, {"a": 1})
        self.assertEqual(second, {"a": 2})
        self.assertIsNot(result, first)
        self.assertIsNot(result, second)


class PairwiseTests(unittest.TestCase):
    def test_returns_adjacent_pairs_as_tuples(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])

    def test_two_values_returns_one_pair(self):
        self.assertEqual(pairwise(["a", "b"]), [("a", "b")])

    def test_one_value_returns_empty_list(self):
        self.assertEqual(pairwise(["a"]), [])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_accepts_tuple_input(self):
        self.assertEqual(pairwise(("x", "y", "z")), [("x", "y"), ("y", "z")])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("acct_123", "acct_"), "123")

    def test_leaves_text_unchanged_when_prefix_is_absent(self):
        self.assertEqual(strip_prefix("acct_123", "cus_"), "acct_123")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("test_test_value", "test_"), "test_value")

    def test_empty_prefix_leaves_text_unchanged(self):
        self.assertEqual(strip_prefix("acct_123", ""), "acct_123")

    def test_prefix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_prefix("prefix", "prefix"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("report.csv", ".csv"), "report")

    def test_leaves_text_unchanged_when_suffix_is_absent(self):
        self.assertEqual(strip_suffix("report.csv", ".txt"), "report.csv")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("archive.tar.tar", ".tar"), "archive.tar")

    def test_empty_suffix_leaves_text_unchanged(self):
        self.assertEqual(strip_suffix("report.csv", ""), "report.csv")

    def test_suffix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_suffix("suffix", "suffix"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_dictionaries_by_supplied_key(self):
        items = [{"id": "a", "name": "Alpha"}, {"id": "b", "name": "Beta"}]
        self.assertEqual(index_by(items, "id"), {"a": items[0], "b": items[1]})

    def test_later_duplicates_win(self):
        first = {"id": "a", "name": "Old"}
        second = {"id": "a", "name": "New"}
        self.assertEqual(index_by([first, second], "id"), {"a": second})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            index_by([{"id": "a"}, {"name": "Missing"}], "id")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})


class GroupByTests(unittest.TestCase):
    def test_groups_dictionaries_by_supplied_key(self):
        items = [
            {"status": "open", "id": 1},
            {"status": "closed", "id": 2},
            {"status": "open", "id": 3},
        ]
        self.assertEqual(group_by(items, "status"), {"open": [items[0], items[2]], "closed": [items[1]]})

    def test_preserves_element_order_within_groups(self):
        items = [{"type": "a", "id": 1}, {"type": "a", "id": 2}, {"type": "a", "id": 3}]
        self.assertEqual(group_by(items, "type"), {"a": items})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"status": "open"}, {"id": 2}], "status")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(group_by([], "status"), {})


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letters_and_underscore_as_first_character(self):
        for value in ["name", "Name", "_name"]:
            with self.subTest(value=value):
                self.assertTrue(is_ascii_identifier(value))

    def test_accepts_ascii_digits_after_first_character(self):
        self.assertTrue(is_ascii_identifier("name_123"))

    def test_rejects_empty_input(self):
        self.assertFalse(is_ascii_identifier(""))

    def test_rejects_digit_as_first_character(self):
        self.assertFalse(is_ascii_identifier("1name"))

    def test_rejects_non_identifier_ascii_characters(self):
        for value in ["has-dash", "has space", "has.dot"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        self.assertFalse(is_ascii_identifier("café"))


class RoundUpMultipleTests(unittest.TestCase):
    def test_returns_value_when_already_multiple(self):
        self.assertEqual(round_up_multiple(12, 3), 12)

    def test_rounds_up_to_next_step_multiple(self):
        self.assertEqual(round_up_multiple(13, 5), 15)

    def test_zero_rounds_to_zero_for_positive_step(self):
        self.assertEqual(round_up_multiple(0, 7), 0)

    def test_step_one_returns_value(self):
        self.assertEqual(round_up_multiple(9, 1), 9)

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            round_up_multiple(-1, 5)

    def test_rejects_nonpositive_step(self):
        for step in [0, -2]:
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    round_up_multiple(10, step)


class RotateTests(unittest.TestCase):
    def test_rotates_list_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])

    def test_allows_negative_n_for_left_rotation(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_large_n_wraps_around(self):
        self.assertEqual(rotate([1, 2, 3], 5), [2, 3, 1])

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 3), [])

    def test_zero_rotation_returns_new_list(self):
        values = [1, 2, 3]
        result = rotate(values, 0)
        self.assertEqual(result, values)
        self.assertIsNot(result, values)


class CountRunsTests(unittest.TestCase):
    def test_returns_consecutive_value_counts(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "a"]), [("a", 2), ("b", 3), ("a", 1)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_single_value_returns_count_one(self):
        self.assertEqual(count_runs(["a"]), [("a", 1)])

    def test_all_equal_values_return_one_run(self):
        self.assertEqual(count_runs([7, 7, 7]), [(7, 3)])

    def test_adjacent_equality_not_total_frequency(self):
        self.assertEqual(count_runs(["a", "b", "a"]), [("a", 1), ("b", 1), ("a", 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_text_at_first_equals_sign(self):
        self.assertEqual(parse_key_value("token=abc=123"), ("token", "abc=123"))

    def test_strips_key_and_value(self):
        self.assertEqual(parse_key_value("  name  =  Alice  "), ("name", "Alice"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("name="), ("name", ""))

    def test_rejects_absent_equals_sign(self):
        with self.assertRaises(ValueError):
            parse_key_value("name")

    def test_rejects_empty_key(self):
        for value in ["=value", "   = value"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_key_value(value)


class BoundedAppendTests(unittest.TestCase):
    def test_appends_value_when_under_limit(self):
        self.assertEqual(bounded_append([1, 2], 3, 5), [1, 2, 3])

    def test_keeps_last_limit_elements_after_append(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 2), [3, 4])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 0), [])

    def test_rejects_negative_limit(self):
        with self.assertRaises(ValueError):
            bounded_append([1, 2], 3, -1)

    def test_returns_new_list_without_mutating_input(self):
        values = [1, 2]
        result = bounded_append(values, 3, 2)
        self.assertEqual(result, [2, 3])
        self.assertEqual(values, [1, 2])
        self.assertIsNot(result, values)
