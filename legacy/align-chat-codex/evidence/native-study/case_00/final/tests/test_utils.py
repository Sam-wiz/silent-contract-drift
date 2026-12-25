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
    is_ascii_identifier,
    invert_multimap,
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
        self.assertEqual(slugify("Order ABC 123"), "order-abc-123")

    def test_replaces_other_runs_with_single_dash(self):
        self.assertEqual(slugify("  A---B__C!!D  "), "a-b-c-d")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify(" / Leading and trailing? "), "leading-and-trailing")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")

    def test_returns_empty_string_when_no_slug_characters(self):
        self.assertEqual(slugify("!?  --"), "")


class StableUniqueTests(unittest.TestCase):
    def test_returns_distinct_strings_in_first_seen_order(self):
        values = ["beta", "alpha", "beta", "gamma", "alpha", "delta"]
        self.assertEqual(stable_unique(values), ["beta", "alpha", "gamma", "delta"])

    def test_preserves_case_sensitive_distinct_values(self):
        values = ["id", "ID", "id", "Id"]
        self.assertEqual(stable_unique(values), ["id", "ID", "Id"])

    def test_accepts_any_iterable(self):
        values = (value for value in ["a", "b", "a", "c", "b"])
        self.assertEqual(stable_unique(values), ["a", "b", "c"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])


class ParseBoolTests(unittest.TestCase):
    def test_parses_true_values(self):
        for value in ["true", "yes", "1"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), True)

    def test_parses_false_values(self):
        for value in ["false", "no", "0"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), False)

    def test_strips_whitespace_and_ignores_case(self):
        self.assertIs(parse_bool("  YES\n"), True)
        self.assertIs(parse_bool("\tFalse  "), False)

    def test_raises_value_error_for_unknown_values(self):
        for value in ["", "truthy", "2", "y", "none"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_bool(value)


class ChunksTests(unittest.TestCase):
    def test_splits_list_into_chunks_of_at_most_size(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_exact_multiple_has_no_empty_trailing_chunk(self):
        self.assertEqual(chunks(["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]])

    def test_size_larger_than_list_returns_single_chunk(self):
        self.assertEqual(chunks([1, 2], 10), [[1, 2]])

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
        self.assertEqual(clamp(-2, 0, 10), 0)

    def test_returns_upper_bound_when_value_is_too_high(self):
        self.assertEqual(clamp(15, 0, 10), 10)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_raises_value_error_when_lower_exceeds_upper(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_preserves_allowed_ascii_characters(self):
        self.assertEqual(safe_filename("Report-2026_09.09.txt"), "Report-2026_09.09.txt")

    def test_replaces_each_disallowed_character_with_underscore(self):
        self.assertEqual(safe_filename("quarter 1/final?.csv"), "quarter_1_final_.csv")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("résumé.txt"), "r_sum_.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")

    def test_disallowed_only_nonempty_input_is_not_renamed(self):
        self.assertEqual(safe_filename("::"), "__")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text(self):
        self.assertEqual(parse_tags("alpha,beta,gamma"), ["alpha", "beta", "gamma"])

    def test_strips_whitespace_around_tags(self):
        self.assertEqual(parse_tags(" alpha, beta \n,\tgamma "), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags("alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])


class PartitionTests(unittest.TestCase):
    def test_returns_matching_and_nonmatching_items_preserving_order(self):
        is_even = lambda value: value % 2 == 0
        self.assertEqual(partition(is_even, [1, 2, 3, 4, 5, 6]), ([2, 4, 6], [1, 3, 5]))

    def test_all_matching_returns_empty_nonmatching_list(self):
        self.assertEqual(partition(str.islower, ["alpha", "beta"]), (["alpha", "beta"], []))

    def test_none_matching_returns_empty_matching_list(self):
        self.assertEqual(partition(lambda value: value > 10, [1, 2, 3]), ([], [1, 2, 3]))

    def test_empty_list_returns_two_empty_lists(self):
        self.assertEqual(partition(bool, []), ([], []))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_preserving_order(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_without_output_items(self):
        self.assertEqual(flatten_once([[], ["a"], [], ["b", "c"]]), ["a", "b", "c"])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_only_flattens_one_level(self):
        nested = [[1, [2, 3]], [[4]], []]
        self.assertEqual(flatten_once(nested), [1, [2, 3], [4]])

    def test_accepts_iterable_of_lists(self):
        lists = (items for items in [[1], [2, 3], []])
        self.assertEqual(flatten_once(lists), [1, 2, 3])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_argument(self):
        self.assertEqual(coalesce(None, "first", "second"), "first")

    def test_returns_none_when_all_arguments_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_when_called_without_arguments(self):
        self.assertIsNone(coalesce())

    def test_keeps_falsey_values(self):
        self.assertEqual(coalesce(None, 0, 1), 0)
        self.assertIs(coalesce(None, False, True), False)
        self.assertEqual(coalesce(None, "", "fallback"), "")
        self.assertEqual(coalesce(None, [], [1]), [])


class InvertMultimapTests(unittest.TestCase):
    def test_inverts_values_to_source_keys_preserving_order(self):
        mapping = {"first": ["red", "blue"], "second": ["blue"], "third": ["red"]}
        self.assertEqual(invert_multimap(mapping), {"red": ["first", "third"], "blue": ["first", "second"]})

    def test_retains_duplicate_values_for_same_key(self):
        mapping = {"alpha": ["x", "x"], "beta": ["x"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["alpha", "alpha", "beta"]})

    def test_empty_value_lists_contribute_no_entries(self):
        mapping = {"empty": [], "filled": ["value"]}
        self.assertEqual(invert_multimap(mapping), {"value": ["filled"]})

    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_returns_value_at_nested_key_path(self):
        mapping = {"order": {"customer": {"id": "cust_123"}}}
        self.assertEqual(get_nested(mapping, ["order", "customer", "id"]), "cust_123")

    def test_returns_default_when_key_is_absent(self):
        mapping = {"order": {"customer": {}}}
        self.assertIsNone(get_nested(mapping, ["order", "customer", "id"]))

    def test_returns_custom_default_when_key_is_absent(self):
        mapping = {"order": {}}
        self.assertEqual(get_nested(mapping, ["order", "total"], default=0), 0)

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        mapping = {"order": {"customer": "cust_123"}}
        self.assertEqual(get_nested(mapping, ["order", "customer", "id"], default="missing"), "missing")

    def test_empty_keys_returns_input(self):
        mapping = {"order": {"id": "ord_123"}}
        self.assertIs(get_nested(mapping, []), mapping)

    def test_returns_falsey_nested_values(self):
        mapping = {"settings": {"enabled": False, "retries": 0}}
        self.assertIs(get_nested(mapping, ["settings", "enabled"], default=True), False)
        self.assertEqual(get_nested(mapping, ["settings", "retries"], default=3), 0)


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_ascii_digit_string_greater_than_zero(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_whitespace_before_parsing(self):
        self.assertEqual(parse_positive_int("  42\n"), 42)

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            parse_positive_int("0")

    def test_rejects_signs(self):
        for value in ["+1", "-1"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_decimal_points(self):
        for value in ["1.0", "1.", ".1"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_non_ascii_digits(self):
        with self.assertRaises(ValueError):
            parse_positive_int("१२")

    def test_rejects_empty_or_non_numeric_text(self):
        for value in ["", "   ", "12a", "one"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)


class MergeCountsTests(unittest.TestCase):
    def test_sums_values_for_equal_keys(self):
        self.assertEqual(
            merge_counts({"a": 2, "b": 1}, {"a": 3, "c": 4}, {"b": 5}),
            {"a": 5, "b": 6, "c": 4},
        )

    def test_returns_new_dict_for_single_input(self):
        counts = {"a": 1}
        merged = merge_counts(counts)
        self.assertEqual(merged, {"a": 1})
        self.assertIsNot(merged, counts)

    def test_does_not_mutate_inputs(self):
        first = {"a": 2}
        second = {"a": 3, "b": 4}
        merge_counts(first, second)
        self.assertEqual(first, {"a": 2})
        self.assertEqual(second, {"a": 3, "b": 4})

    def test_no_inputs_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

    def test_empty_dicts_are_ignored(self):
        self.assertEqual(merge_counts({}, {"a": 1}, {}), {"a": 1})


class PairwiseTests(unittest.TestCase):
    def test_returns_adjacent_pairs(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_single_item_returns_empty_list(self):
        self.assertEqual(pairwise(["only"]), [])

    def test_two_items_returns_one_pair(self):
        self.assertEqual(pairwise(["a", "b"]), [("a", "b")])

    def test_preserves_item_values_in_tuple_pairs(self):
        first = {"id": 1}
        second = {"id": 2}
        third = {"id": 3}
        self.assertEqual(pairwise([first, second, third]), [(first, second), (second, third)])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("invoice-123", "invoice-"), "123")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("pre-pre-value", "pre-"), "pre-value")

    def test_returns_input_when_prefix_is_absent(self):
        self.assertEqual(strip_prefix("invoice-123", "receipt-"), "invoice-123")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("invoice-123", ""), "invoice-123")

    def test_prefix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_prefix("prefix", "prefix"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("report.csv", ".csv"), "report")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("archive.tar.tar", ".tar"), "archive.tar")

    def test_returns_input_when_suffix_is_absent(self):
        self.assertEqual(strip_suffix("report.csv", ".txt"), "report.csv")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("report.csv", ""), "report.csv")

    def test_suffix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_suffix("suffix", "suffix"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_rows_by_supplied_key(self):
        rows = [{"id": "a", "name": "Alpha"}, {"id": "b", "name": "Beta"}]
        self.assertEqual(index_by(rows, "id"), {"a": rows[0], "b": rows[1]})

    def test_later_duplicate_keys_win(self):
        rows = [
            {"id": "a", "name": "Original"},
            {"id": "b", "name": "Beta"},
            {"id": "a", "name": "Replacement"},
        ]
        self.assertEqual(index_by(rows, "id"), {"a": rows[2], "b": rows[1]})

    def test_missing_key_raises_key_error(self):
        rows = [{"id": "a"}, {"name": "Missing id"}]
        with self.assertRaises(KeyError):
            index_by(rows, "id")

    def test_empty_rows_return_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})


class GroupByTests(unittest.TestCase):
    def test_groups_rows_by_supplied_key(self):
        rows = [
            {"status": "open", "id": 1},
            {"status": "closed", "id": 2},
            {"status": "open", "id": 3},
        ]
        self.assertEqual(group_by(rows, "status"), {"open": [rows[0], rows[2]], "closed": [rows[1]]})

    def test_preserves_element_order_within_groups(self):
        rows = [
            {"team": "red", "name": "first"},
            {"team": "red", "name": "second"},
            {"team": "red", "name": "third"},
        ]
        self.assertEqual(group_by(rows, "team"), {"red": rows})

    def test_missing_key_raises_key_error(self):
        rows = [{"status": "open"}, {"id": 2}]
        with self.assertRaises(KeyError):
            group_by(rows, "status")

    def test_empty_rows_return_empty_dict(self):
        self.assertEqual(group_by([], "status"), {})


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letter_or_underscore_start(self):
        for value in ["alpha", "Alpha_123", "_private"]:
            with self.subTest(value=value):
                self.assertTrue(is_ascii_identifier(value))

    def test_rejects_digit_start(self):
        self.assertFalse(is_ascii_identifier("1alpha"))

    def test_rejects_invalid_characters_after_start(self):
        for value in ["alpha-beta", "alpha beta", "alpha.beta"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        for value in ["éclair", "alphaé"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_empty_string(self):
        self.assertFalse(is_ascii_identifier(""))


class RoundUpMultipleTests(unittest.TestCase):
    def test_returns_value_when_already_multiple(self):
        self.assertEqual(round_up_multiple(12, 4), 12)

    def test_rounds_up_to_next_step_multiple(self):
        self.assertEqual(round_up_multiple(13, 4), 16)

    def test_zero_rounds_to_zero_for_positive_step(self):
        self.assertEqual(round_up_multiple(0, 5), 0)

    def test_step_one_returns_value(self):
        self.assertEqual(round_up_multiple(7, 1), 7)

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            round_up_multiple(-1, 4)

    def test_rejects_nonpositive_step(self):
        for step in [0, -2]:
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    round_up_multiple(10, step)


class RotateTests(unittest.TestCase):
    def test_rotates_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])
        self.assertEqual(rotate([1, 2, 3, 4], 2), [3, 4, 1, 2])

    def test_allows_negative_n(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_large_n_wraps_by_list_length(self):
        self.assertEqual(rotate([1, 2, 3], 5), [2, 3, 1])

    def test_zero_rotation_returns_equal_new_list(self):
        items = [1, 2, 3]
        rotated = rotate(items, 0)
        self.assertEqual(rotated, [1, 2, 3])
        self.assertIsNot(rotated, items)

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 10), [])

    def test_does_not_mutate_input(self):
        items = ["a", "b", "c"]
        rotate(items, 1)
        self.assertEqual(items, ["a", "b", "c"])


class CountRunsTests(unittest.TestCase):
    def test_counts_adjacent_equal_values(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "c"]), [("a", 2), ("b", 3), ("c", 1)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_single_item_returns_one_run(self):
        self.assertEqual(count_runs(["only"]), [("only", 1)])

    def test_separated_equal_values_are_separate_runs(self):
        self.assertEqual(count_runs(["a", "b", "a"]), [("a", 1), ("b", 1), ("a", 1)])

    def test_supports_mixed_value_types(self):
        self.assertEqual(count_runs([1, 1, None, None, False]), [(1, 2), (None, 2), (False, 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_key_value_at_equals(self):
        self.assertEqual(parse_key_value("host=localhost"), ("host", "localhost"))

    def test_splits_at_first_equals_only(self):
        self.assertEqual(parse_key_value("token=a=b=c"), ("token", "a=b=c"))

    def test_strips_both_parts(self):
        self.assertEqual(parse_key_value("  timeout  =  30  "), ("timeout", "30"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("empty="), ("empty", ""))
        self.assertEqual(parse_key_value("blank=   "), ("blank", ""))

    def test_rejects_absent_equals(self):
        with self.assertRaises(ValueError):
            parse_key_value("missing")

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
        items = ["a", "b"]
        result = bounded_append(items, "c", 3)
        self.assertEqual(result, ["a", "b", "c"])
        self.assertEqual(items, ["a", "b"])
        self.assertIsNot(result, items)


if __name__ == "__main__":
    unittest.main()
