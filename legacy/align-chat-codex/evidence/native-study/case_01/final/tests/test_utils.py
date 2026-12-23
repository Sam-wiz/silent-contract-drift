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
    parse_bool,
    parse_key_value,
    parse_positive_int,
    parse_tags,
    partition,
    round_up_multiple,
    rotate,
    safe_filename,
    slugify,
    stable_unique,
    strip_prefix,
    strip_suffix,
)


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Order ABC 123"), "order-abc-123")

    def test_replaces_separator_runs_with_single_dash(self):
        self.assertEqual(slugify("alpha___ beta!!!gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  --Alpha--  "), "alpha")

    def test_returns_empty_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" /--/ "), "")

    def test_treats_non_ascii_as_separators(self):
        self.assertEqual(slugify("Café Привет 東京 42"), "caf-42")


class StableUniqueTests(unittest.TestCase):
    def test_returns_distinct_strings_in_first_occurrence_order(self):
        values = ["paid", "new", "paid", "hold", "new", "closed"]
        self.assertEqual(stable_unique(values), ["paid", "new", "hold", "closed"])

    def test_accepts_iterables_that_are_not_lists(self):
        values = (value for value in ["a", "b", "a", "c"])
        self.assertEqual(stable_unique(values), ["a", "b", "c"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])

    def test_distinct_strings_are_case_sensitive(self):
        self.assertEqual(stable_unique(["Open", "open", "Open"]), ["Open", "open"])


class ParseBoolTests(unittest.TestCase):
    def test_parses_true_values_case_insensitively(self):
        for value in ["true", "TRUE", "Yes", "1"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), True)

    def test_parses_false_values_case_insensitively(self):
        for value in ["false", "FALSE", "No", "0"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), False)

    def test_strips_whitespace_before_parsing(self):
        self.assertIs(parse_bool("  yes\n"), True)
        self.assertIs(parse_bool("\t0  "), False)

    def test_raises_value_error_for_unknown_value(self):
        for value in ["", "y", "on", "2", "maybe"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_bool(value)


class ChunksTests(unittest.TestCase):
    def test_splits_list_into_lists_of_size(self):
        self.assertEqual(chunks([1, 2, 3, 4], 2), [[1, 2], [3, 4]])

    def test_last_chunk_may_be_smaller(self):
        self.assertEqual(chunks(["a", "b", "c", "d", "e"], 2), [["a", "b"], ["c", "d"], ["e"]])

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
    def test_returns_value_when_within_bounds(self):
        self.assertEqual(clamp(5, 1, 10), 5)

    def test_returns_lower_bound_when_value_is_too_low(self):
        self.assertEqual(clamp(-3, 0, 10), 0)

    def test_returns_upper_bound_when_value_is_too_high(self):
        self.assertEqual(clamp(15, 0, 10), 10)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_raises_value_error_when_lower_exceeds_upper(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_preserves_ascii_letters_digits_and_allowed_punctuation(self):
        self.assertEqual(safe_filename("Report-2026_09.09.txt"), "Report-2026_09.09.txt")

    def test_replaces_spaces_and_path_separators_with_underscores(self):
        self.assertEqual(safe_filename("my report/final\\v1"), "my_report_final_v1")

    def test_replaces_every_disallowed_character_individually(self):
        self.assertEqual(safe_filename("a??b"), "a__b")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("résumé東京.txt"), "r_sum___.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text(self):
        self.assertEqual(parse_tags("alpha,beta,gamma"), ["alpha", "beta", "gamma"])

    def test_strips_whitespace_around_tags(self):
        self.assertEqual(parse_tags(" alpha, beta \n,\tgamma "), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags("alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_text_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])


class PartitionTests(unittest.TestCase):
    def test_splits_values_by_predicate(self):
        matching, nonmatching = partition(lambda value: value % 2 == 0, [1, 2, 3, 4, 5])
        self.assertEqual(matching, [2, 4])
        self.assertEqual(nonmatching, [1, 3, 5])

    def test_preserves_order_in_both_outputs(self):
        values = ["paid", "pending", "posted", "failed", "processing"]
        matching, nonmatching = partition(lambda value: value.startswith("p"), values)
        self.assertEqual(matching, ["paid", "pending", "posted", "processing"])
        self.assertEqual(nonmatching, ["failed"])

    def test_empty_list_returns_two_empty_lists(self):
        self.assertEqual(partition(lambda value: True, []), ([], []))

    def test_all_matching_or_nonmatching(self):
        self.assertEqual(partition(lambda value: value > 0, [1, 2]), ([1, 2], []))
        self.assertEqual(partition(lambda value: value > 0, [-1, 0]), ([], [-1, 0]))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_of_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_without_effect(self):
        self.assertEqual(flatten_once([[], ["a"], [], ["b", "c"]]), ["a", "b", "c"])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_accepts_outer_iterable(self):
        values = (items for items in [[1], [2, 3]])
        self.assertEqual(flatten_once(values), [1, 2, 3])

    def test_flattens_only_one_level(self):
        self.assertEqual(flatten_once([[[1, 2]], [[3]]]), [[1, 2], [3]])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_argument(self):
        self.assertEqual(coalesce(None, None, "value", "fallback"), "value")

    def test_returns_none_when_all_arguments_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_when_called_without_arguments(self):
        self.assertIsNone(coalesce())

    def test_keeps_falsey_values(self):
        self.assertEqual(coalesce(None, 0, 1), 0)
        self.assertIs(coalesce(None, False, True), False)
        self.assertEqual(coalesce(None, "", "fallback"), "")


class InvertMultimapTests(unittest.TestCase):
    def test_inverts_key_to_values_into_value_to_keys(self):
        mapping = {"a": ["red", "blue"], "b": ["blue", "green"]}
        self.assertEqual(
            invert_multimap(mapping),
            {"red": ["a"], "blue": ["a", "b"], "green": ["b"]},
        )

    def test_preserves_source_key_order(self):
        mapping = {"first": ["x"], "second": ["x"], "third": ["x"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["first", "second", "third"]})

    def test_retains_duplicate_values_for_same_key(self):
        mapping = {"a": ["x", "x"], "b": ["x"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["a", "a", "b"]})

    def test_ignores_empty_value_lists(self):
        mapping = {"a": [], "b": ["x"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["b"]})

    def test_empty_mapping_returns_empty_mapping(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_traverses_nested_dict_by_keys(self):
        data = {"order": {"customer": {"name": "Ada"}}}
        self.assertEqual(get_nested(data, ["order", "customer", "name"]), "Ada")

    def test_returns_none_when_key_is_absent(self):
        data = {"order": {"customer": {}}}
        self.assertIsNone(get_nested(data, ["order", "customer", "name"]))

    def test_returns_default_when_key_is_absent(self):
        data = {"order": {}}
        self.assertEqual(get_nested(data, ["order", "total"], default=0), 0)

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        data = {"order": {"customer": None}}
        self.assertEqual(get_nested(data, ["order", "customer", "name"], default="unknown"), "unknown")

    def test_empty_keys_returns_input(self):
        data = {"order": {"id": "ord_123"}}
        self.assertIs(get_nested(data, []), data)


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_positive_ascii_digit_string(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_whitespace_before_parsing(self):
        self.assertEqual(parse_positive_int("  42\n"), 42)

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

    def test_rejects_empty_and_non_digit_text(self):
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
        self.assertEqual(merge_counts({"a": 1}, {"a": 2}, {"a": 3}), {"a": 6})

    def test_empty_or_no_dicts_returns_empty_dict(self):
        self.assertEqual(merge_counts({}), {})
        self.assertEqual(merge_counts(), {})

    def test_returns_new_dict_without_mutating_inputs(self):
        first = {"a": 1}
        second = {"a": 2, "b": 3}

        merged = merge_counts(first, second)

        self.assertEqual(merged, {"a": 3, "b": 3})
        self.assertEqual(first, {"a": 1})
        self.assertEqual(second, {"a": 2, "b": 3})
        self.assertIsNot(merged, first)
        self.assertIsNot(merged, second)


class PairwiseTests(unittest.TestCase):
    def test_returns_adjacent_pairs_as_tuples(self):
        self.assertEqual(pairwise(["a", "b", "c", "d"]), [("a", "b"), ("b", "c"), ("c", "d")])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_single_input_element_returns_empty_list(self):
        self.assertEqual(pairwise(["only"]), [])

    def test_accepts_iterables_that_are_not_lists(self):
        values = (value for value in [1, 2, 3])
        self.assertEqual(pairwise(values), [(1, 2), (2, 3)])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("order_123", "order_"), "123")

    def test_leaves_text_unchanged_when_prefix_absent(self):
        self.assertEqual(strip_prefix("invoice_123", "order_"), "invoice_123")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("api/api/orders", "api/"), "api/orders")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("order_123", ""), "order_123")

    def test_exact_prefix_match_returns_empty_string(self):
        self.assertEqual(strip_prefix("draft", "draft"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("report.csv", ".csv"), "report")

    def test_leaves_text_unchanged_when_suffix_absent(self):
        self.assertEqual(strip_suffix("report.txt", ".csv"), "report.txt")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("archive.tar.tar", ".tar"), "archive.tar")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("report.csv", ""), "report.csv")

    def test_exact_suffix_match_returns_empty_string(self):
        self.assertEqual(strip_suffix("draft", "draft"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_dictionaries_by_key(self):
        rows = [{"id": "a", "name": "Ada"}, {"id": "b", "name": "Grace"}]
        self.assertEqual(index_by(rows, "id"), {"a": rows[0], "b": rows[1]})

    def test_later_duplicates_win(self):
        first = {"id": "a", "name": "old"}
        second = {"id": "a", "name": "new"}
        self.assertEqual(index_by([first, second], "id"), {"a": second})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            index_by([{"id": "a"}, {"name": "missing"}], "id")

    def test_empty_list_returns_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})


class GroupByTests(unittest.TestCase):
    def test_groups_dictionaries_by_key(self):
        rows = [
            {"status": "open", "id": 1},
            {"status": "closed", "id": 2},
            {"status": "open", "id": 3},
        ]

        self.assertEqual(group_by(rows, "status"), {"open": [rows[0], rows[2]], "closed": [rows[1]]})

    def test_preserves_group_and_element_order(self):
        rows = [
            {"team": "b", "id": 1},
            {"team": "a", "id": 2},
            {"team": "b", "id": 3},
            {"team": "a", "id": 4},
        ]

        grouped = group_by(rows, "team")

        self.assertEqual(list(grouped), ["b", "a"])
        self.assertEqual(grouped["b"], [rows[0], rows[2]])
        self.assertEqual(grouped["a"], [rows[1], rows[3]])

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"status": "open"}, {"id": 2}], "status")

    def test_empty_list_returns_empty_dict(self):
        self.assertEqual(group_by([], "status"), {})


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letters_and_underscore_start(self):
        for value in ["name", "Name_1", "_private"]:
            with self.subTest(value=value):
                self.assertTrue(is_ascii_identifier(value))

    def test_rejects_empty_text(self):
        self.assertFalse(is_ascii_identifier(""))

    def test_rejects_digit_start(self):
        self.assertFalse(is_ascii_identifier("1name"))

    def test_rejects_non_identifier_characters(self):
        for value in ["user-name", "user name", "user.name"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        for value in ["éclair", "nameé", "東京"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))


class RoundUpMultipleTests(unittest.TestCase):
    def test_rounds_up_to_next_step_multiple(self):
        self.assertEqual(round_up_multiple(11, 5), 15)

    def test_exact_multiple_is_unchanged(self):
        self.assertEqual(round_up_multiple(20, 5), 20)

    def test_zero_value_returns_zero(self):
        self.assertEqual(round_up_multiple(0, 7), 0)

    def test_step_one_returns_value(self):
        self.assertEqual(round_up_multiple(13, 1), 13)

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            round_up_multiple(-1, 5)

    def test_rejects_nonpositive_step(self):
        for step in [0, -2]:
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    round_up_multiple(10, step)


class RotateTests(unittest.TestCase):
    def test_rotates_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])
        self.assertEqual(rotate([1, 2, 3, 4], 2), [3, 4, 1, 2])

    def test_allows_negative_n_for_left_rotation(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_large_n_wraps_around(self):
        self.assertEqual(rotate([1, 2, 3, 4], 5), [4, 1, 2, 3])

    def test_zero_rotation_returns_new_equal_list(self):
        values = [1, 2, 3]
        rotated = rotate(values, 0)

        self.assertEqual(rotated, values)
        self.assertIsNot(rotated, values)

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 10), [])


class CountRunsTests(unittest.TestCase):
    def test_counts_adjacent_equal_values(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "c"]), [("a", 2), ("b", 3), ("c", 1)])

    def test_separated_equal_values_are_separate_runs(self):
        self.assertEqual(count_runs(["a", "b", "a"]), [("a", 1), ("b", 1), ("a", 1)])

    def test_single_value_has_count_one(self):
        self.assertEqual(count_runs([7]), [(7, 1)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_accepts_iterables_that_are_not_lists(self):
        values = (value for value in [1, 1, 2])
        self.assertEqual(count_runs(values), [(1, 2), (2, 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_at_first_equals_sign(self):
        self.assertEqual(parse_key_value("token=a=b=c"), ("token", "a=b=c"))

    def test_strips_key_and_value(self):
        self.assertEqual(parse_key_value("  name \t = \n Ada  "), ("name", "Ada"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("name="), ("name", ""))
        self.assertEqual(parse_key_value("name=   "), ("name", ""))

    def test_rejects_absent_equals(self):
        with self.assertRaises(ValueError):
            parse_key_value("name")

    def test_rejects_empty_key_after_stripping(self):
        for value in ["=value", "   =value"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_key_value(value)


class BoundedAppendTests(unittest.TestCase):
    def test_appends_value_when_under_limit(self):
        self.assertEqual(bounded_append([1, 2], 3, 5), [1, 2, 3])

    def test_keeps_last_limit_elements_after_append(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 2), [3, 4])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(bounded_append([1, 2], 3, 0), [])

    def test_rejects_negative_limit(self):
        with self.assertRaises(ValueError):
            bounded_append([1, 2], 3, -1)

    def test_returns_new_list_without_mutating_input(self):
        values = [1, 2]
        result = bounded_append(values, 3, 3)

        self.assertEqual(result, [1, 2, 3])
        self.assertEqual(values, [1, 2])
        self.assertIsNot(result, values)
