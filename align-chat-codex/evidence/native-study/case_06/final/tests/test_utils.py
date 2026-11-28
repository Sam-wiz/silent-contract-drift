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
    parse_bool,
    parse_key_value,
    parse_positive_int,
    parse_tags,
    pairwise,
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
    def test_lowercases_and_preserves_ascii_letters_and_digits(self):
        self.assertEqual(slugify("Release 2026 Q3"), "release-2026-q3")

    def test_collapses_non_alphanumeric_runs_to_single_dash(self):
        self.assertEqual(slugify("  Align---Native / SDK!!! "), "align-native-sdk")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("---invoice---export---"), "invoice-export")

    def test_returns_empty_for_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" ?! -- "), "")

    def test_treats_non_ascii_as_separators(self):
        self.assertEqual(slugify("Cafe deja vu"), "cafe-deja-vu")
        self.assertEqual(slugify("Cafe deja vu".replace("e", "é", 1)), "caf-deja-vu")


class StableUniqueTests(unittest.TestCase):
    def test_returns_distinct_strings_in_first_occurrence_order(self):
        self.assertEqual(
            stable_unique(["alpha", "beta", "alpha", "gamma", "beta"]),
            ["alpha", "beta", "gamma"],
        )

    def test_accepts_any_iterable(self):
        values = (value for value in ["draft", "sent", "draft", "paid"])
        self.assertEqual(stable_unique(values), ["draft", "sent", "paid"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])

    def test_string_comparison_is_case_sensitive(self):
        self.assertEqual(stable_unique(["sku", "SKU", "sku"]), ["sku", "SKU"])


class ParseBoolTests(unittest.TestCase):
    def test_parses_true_values_case_insensitively(self):
        self.assertIs(parse_bool("true"), True)
        self.assertIs(parse_bool("YES"), True)
        self.assertIs(parse_bool("1"), True)

    def test_parses_false_values_case_insensitively(self):
        self.assertIs(parse_bool("false"), False)
        self.assertIs(parse_bool("NO"), False)
        self.assertIs(parse_bool("0"), False)

    def test_strips_whitespace_before_parsing(self):
        self.assertIs(parse_bool("  yes\n"), True)
        self.assertIs(parse_bool("\tFalse  "), False)

    def test_raises_value_error_for_unknown_values(self):
        for value in ("", "truthy", "2", "on", "y"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_bool(value)


class ChunksTests(unittest.TestCase):
    def test_splits_list_into_chunks_of_at_most_size(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_exact_division_has_no_empty_trailing_chunk(self):
        self.assertEqual(chunks(["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]])

    def test_size_larger_than_list_returns_single_chunk(self):
        self.assertEqual(chunks(["only", "two"], 5), [["only", "two"]])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(chunks([], 3), [])

    def test_rejects_non_positive_size(self):
        for size in (0, -1):
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    chunks([1, 2, 3], size)


class ClampTests(unittest.TestCase):
    def test_returns_value_when_inside_bounds(self):
        self.assertEqual(clamp(5, 1, 10), 5)

    def test_bounds_value_to_lower_inclusively(self):
        self.assertEqual(clamp(-2, 0, 10), 0)
        self.assertEqual(clamp(0, 0, 10), 0)

    def test_bounds_value_to_upper_inclusively(self):
        self.assertEqual(clamp(12, 0, 10), 10)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_allows_equal_lower_and_upper(self):
        self.assertEqual(clamp(7, 3, 3), 3)

    def test_rejects_lower_greater_than_upper(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_preserves_allowed_ascii_filename_characters(self):
        self.assertEqual(safe_filename("Report-2026_Q3.final.txt"), "Report-2026_Q3.final.txt")

    def test_replaces_each_disallowed_character_with_underscore(self):
        self.assertEqual(safe_filename("invoice 123/final:paid"), "invoice_123_final_paid")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("cafe-\u00e9t\u00e9.txt"), "cafe-_t_.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")

    def test_non_empty_disallowed_input_does_not_use_fallback(self):
        self.assertEqual(safe_filename("???"), "___")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text(self):
        self.assertEqual(parse_tags("alpha,beta,gamma"), ["alpha", "beta", "gamma"])

    def test_strips_whitespace_around_tags(self):
        self.assertEqual(parse_tags(" alpha, beta\t,\ngamma "), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags("alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])


class PartitionTests(unittest.TestCase):
    def test_returns_matching_and_nonmatching_lists(self):
        matching, nonmatching = partition(lambda value: value % 2 == 0, [1, 2, 3, 4, 5])
        self.assertEqual(matching, [2, 4])
        self.assertEqual(nonmatching, [1, 3, 5])

    def test_preserves_order_within_each_partition(self):
        words = ["ant", "bear", "cat", "deer", "eel"]
        matching, nonmatching = partition(lambda word: len(word) == 3, words)
        self.assertEqual(matching, ["ant", "cat", "eel"])
        self.assertEqual(nonmatching, ["bear", "deer"])

    def test_empty_input_returns_two_empty_lists(self):
        self.assertEqual(partition(bool, []), ([], []))

    def test_all_matching_keeps_nonmatching_empty(self):
        self.assertEqual(partition(lambda value: value > 0, [1, 2, 3]), ([1, 2, 3], []))

    def test_all_nonmatching_keeps_matching_empty(self):
        self.assertEqual(partition(lambda value: value > 0, [-3, -2, -1]), ([], [-3, -2, -1]))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_from_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_without_output_values(self):
        self.assertEqual(flatten_once([[], ["a"], [], ["b", "c"]]), ["a", "b", "c"])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_preserves_deeper_nested_values(self):
        self.assertEqual(flatten_once([[[1, 2]], [[3]]]), [[1, 2], [3]])

    def test_accepts_iterable_of_lists(self):
        values = (group for group in [["draft"], ["sent", "paid"]])
        self.assertEqual(flatten_once(values), ["draft", "sent", "paid"])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_argument(self):
        self.assertEqual(coalesce(None, "fallback", "later"), "fallback")

    def test_returns_none_when_all_arguments_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_when_called_without_arguments(self):
        self.assertIsNone(coalesce())

    def test_keeps_falsey_values(self):
        self.assertEqual(coalesce(None, 0, 1), 0)
        self.assertEqual(coalesce(None, "", "fallback"), "")
        self.assertIs(coalesce(None, False, True), False)

    def test_returns_first_argument_when_not_none(self):
        self.assertEqual(coalesce("primary", "fallback"), "primary")


class InvertMultimapTests(unittest.TestCase):
    def test_inverts_values_to_lists_of_keys(self):
        self.assertEqual(
            invert_multimap({"a": [1, 2], "b": [2, 3]}),
            {1: ["a"], 2: ["a", "b"], 3: ["b"]},
        )

    def test_preserves_source_key_order_for_shared_values(self):
        source = {"first": ["tag"], "second": ["tag"], "third": ["tag"]}
        self.assertEqual(invert_multimap(source), {"tag": ["first", "second", "third"]})

    def test_retains_duplicate_values_for_same_key(self):
        self.assertEqual(invert_multimap({"a": ["x", "x"]}), {"x": ["a", "a"]})

    def test_ignores_keys_with_empty_value_lists(self):
        self.assertEqual(invert_multimap({"a": [], "b": ["x"]}), {"x": ["b"]})

    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_returns_nested_value_for_existing_key_path(self):
        data = {"account": {"settings": {"enabled": True}}}
        self.assertIs(get_nested(data, ["account", "settings", "enabled"]), True)

    def test_returns_default_when_key_is_absent(self):
        data = {"account": {"settings": {}}}
        self.assertIsNone(get_nested(data, ["account", "settings", "enabled"]))
        self.assertEqual(get_nested(data, ["account", "missing"], default="fallback"), "fallback")

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        data = {"account": {"settings": None}}
        self.assertEqual(get_nested(data, ["account", "settings", "enabled"], "fallback"), "fallback")

    def test_empty_keys_returns_input(self):
        data = {"account": {"id": "acct_1"}}
        self.assertIs(get_nested(data, []), data)

    def test_can_return_none_as_existing_leaf_value(self):
        data = {"account": {"deleted_at": None}}
        self.assertIsNone(get_nested(data, ["account", "deleted_at"], default="fallback"))


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_positive_ascii_digit_string(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_whitespace_before_parsing(self):
        self.assertEqual(parse_positive_int("  42\n"), 42)

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            parse_positive_int("0")

    def test_rejects_signs_and_decimal_points(self):
        for value in ("+1", "-1", "1.0"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_blank_and_non_digit_text(self):
        for value in ("", "  ", "12a", "1,000"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_non_ascii_digits(self):
        with self.assertRaises(ValueError):
            parse_positive_int("\u0661")


class MergeCountsTests(unittest.TestCase):
    def test_sums_values_for_equal_keys_across_dicts(self):
        self.assertEqual(
            merge_counts({"a": 2, "b": 1}, {"a": 3, "c": 4}, {"b": 5}),
            {"a": 5, "b": 6, "c": 4},
        )

    def test_preserves_distinct_keys(self):
        self.assertEqual(merge_counts({"a": 1}, {"b": 2}), {"a": 1, "b": 2})

    def test_no_inputs_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

    def test_empty_dicts_are_ignored(self):
        self.assertEqual(merge_counts({}, {"a": 1}, {}), {"a": 1})

    def test_returns_new_dict_without_mutating_inputs(self):
        first = {"a": 1}
        second = {"a": 2}
        merged = merge_counts(first, second)
        self.assertEqual(merged, {"a": 3})
        self.assertEqual(first, {"a": 1})
        self.assertEqual(second, {"a": 2})
        self.assertIsNot(merged, first)
        self.assertIsNot(merged, second)


class PairwiseTests(unittest.TestCase):
    def test_returns_adjacent_pairs_as_tuples(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])

    def test_zero_elements_yields_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_one_element_yields_empty_list(self):
        self.assertEqual(pairwise(["only"]), [])

    def test_two_elements_yields_one_pair(self):
        self.assertEqual(pairwise(["first", "second"]), [("first", "second")])

    def test_preserves_input_order(self):
        self.assertEqual(pairwise(["draft", "sent", "paid"]), [("draft", "sent"), ("sent", "paid")])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("invoice-123", "invoice-"), "123")

    def test_leaves_text_unchanged_when_prefix_absent(self):
        self.assertEqual(strip_prefix("invoice-123", "receipt-"), "invoice-123")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("pre-pre-value", "pre-"), "pre-value")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("invoice-123", ""), "invoice-123")

    def test_prefix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_prefix("archive", "archive"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("report.csv", ".csv"), "report")

    def test_leaves_text_unchanged_when_suffix_absent(self):
        self.assertEqual(strip_suffix("report.csv", ".txt"), "report.csv")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("archive.tar.tar", ".tar"), "archive.tar")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("report.csv", ""), "report.csv")

    def test_suffix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_suffix("archive", "archive"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_records_by_supplied_key(self):
        records = [{"id": "a", "name": "Alpha"}, {"id": "b", "name": "Beta"}]
        self.assertEqual(index_by(records, "id"), {"a": records[0], "b": records[1]})

    def test_later_duplicates_win(self):
        records = [{"id": "a", "name": "Old"}, {"id": "a", "name": "New"}]
        self.assertEqual(index_by(records, "id"), {"a": records[1]})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            index_by([{"id": "a"}, {"name": "Missing id"}], "id")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})

    def test_preserves_original_record_objects_as_values(self):
        record = {"id": "a", "name": "Alpha"}
        indexed = index_by([record], "id")
        self.assertIs(indexed["a"], record)


class GroupByTests(unittest.TestCase):
    def test_groups_records_by_supplied_key(self):
        records = [
            {"status": "open", "id": 1},
            {"status": "closed", "id": 2},
            {"status": "open", "id": 3},
        ]
        self.assertEqual(
            group_by(records, "status"),
            {"open": [records[0], records[2]], "closed": [records[1]]},
        )

    def test_preserves_element_order_within_groups(self):
        records = [{"team": "a", "id": 1}, {"team": "a", "id": 2}, {"team": "a", "id": 3}]
        self.assertEqual(group_by(records, "team"), {"a": records})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"status": "open"}, {"id": 2}], "status")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(group_by([], "status"), {})

    def test_preserves_original_record_objects_as_values(self):
        record = {"status": "open", "id": 1}
        grouped = group_by([record], "status")
        self.assertIs(grouped["open"][0], record)


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letter_or_underscore_start(self):
        self.assertTrue(is_ascii_identifier("name"))
        self.assertTrue(is_ascii_identifier("_private"))
        self.assertTrue(is_ascii_identifier("Name_123"))

    def test_rejects_digit_start(self):
        self.assertFalse(is_ascii_identifier("1name"))

    def test_rejects_empty_string(self):
        self.assertFalse(is_ascii_identifier(""))

    def test_rejects_non_identifier_characters(self):
        for value in ("has-dash", "has space", "has.dot"):
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        self.assertFalse(is_ascii_identifier("caf\u00e9"))
        self.assertFalse(is_ascii_identifier("\u00e9clair"))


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
        for step in (0, -3):
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    round_up_multiple(10, step)


class RotateTests(unittest.TestCase):
    def test_rotates_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])
        self.assertEqual(rotate([1, 2, 3, 4], 2), [3, 4, 1, 2])

    def test_allows_negative_n(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_large_n_wraps_by_length(self):
        self.assertEqual(rotate(["a", "b", "c"], 4), ["c", "a", "b"])

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 3), [])
        self.assertEqual(rotate([], -3), [])

    def test_zero_rotation_returns_new_list_with_same_values(self):
        values = [1, 2, 3]
        rotated = rotate(values, 0)
        self.assertEqual(rotated, values)
        self.assertIsNot(rotated, values)


class CountRunsTests(unittest.TestCase):
    def test_counts_consecutive_equal_values(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "a"]), [("a", 2), ("b", 3), ("a", 1)])

    def test_empty_input_yields_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_single_value_yields_single_run(self):
        self.assertEqual(count_runs([42]), [(42, 1)])

    def test_non_adjacent_equal_values_are_separate_runs(self):
        self.assertEqual(count_runs([1, 2, 1, 1]), [(1, 1), (2, 1), (1, 2)])

    def test_accepts_iterable_input(self):
        values = (value for value in ["x", "x", "y"])
        self.assertEqual(count_runs(values), [("x", 2), ("y", 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_at_first_equals_sign(self):
        self.assertEqual(parse_key_value("token=a=b=c"), ("token", "a=b=c"))

    def test_strips_key_and_value(self):
        self.assertEqual(parse_key_value("  mode = enabled  "), ("mode", "enabled"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("empty="), ("empty", ""))
        self.assertEqual(parse_key_value("empty=   "), ("empty", ""))

    def test_rejects_absent_equals_sign(self):
        with self.assertRaises(ValueError):
            parse_key_value("missing")

    def test_rejects_empty_key_after_stripping(self):
        for value in ("=value", "   = value"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_key_value(value)


class BoundedAppendTests(unittest.TestCase):
    def test_appends_value_when_under_limit(self):
        self.assertEqual(bounded_append([1, 2], 3, 5), [1, 2, 3])

    def test_returns_last_limit_elements_after_append(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 2), [3, 4])

    def test_zero_limit_yields_empty_list(self):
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


if __name__ == "__main__":
    unittest.main()
