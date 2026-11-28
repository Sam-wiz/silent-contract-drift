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


class SlugifyTest(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Order 123 Ready"), "order-123-ready")

    def test_replaces_runs_of_non_slug_characters_with_single_dash(self):
        self.assertEqual(slugify("alpha___ beta!!!gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  --Alpha--  "), "alpha")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("Crème brûlée & Tea"), "cr-me-br-l-e-tea")

    def test_all_separators_returns_empty_string(self):
        self.assertEqual(slugify(" --- !!! "), "")


class StableUniqueTest(unittest.TestCase):
    def test_returns_distinct_strings_in_first_occurrence_order(self):
        values = ["alpha", "beta", "alpha", "gamma", "beta"]
        self.assertEqual(stable_unique(values), ["alpha", "beta", "gamma"])

    def test_accepts_generators(self):
        values = (value for value in ["a", "b", "a", "c"])
        self.assertEqual(stable_unique(values), ["a", "b", "c"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])

    def test_distinct_strings_are_case_sensitive(self):
        self.assertEqual(stable_unique(["ID", "id", "ID"]), ["ID", "id"])


class ParseBoolTest(unittest.TestCase):
    def test_parses_true_values_case_insensitively_after_stripping(self):
        for value in ["true", "TRUE", " yes ", "\tYes\n", "1"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), True)

    def test_parses_false_values_case_insensitively_after_stripping(self):
        for value in ["false", "FALSE", " no ", "\tNo\n", "0"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), False)

    def test_rejects_unknown_values(self):
        for value in ["", "truthy", "2", "y", "off"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_bool(value)


class ChunksTest(unittest.TestCase):
    def test_splits_list_into_fixed_size_chunks(self):
        self.assertEqual(chunks([1, 2, 3, 4], 2), [[1, 2], [3, 4]])

    def test_last_chunk_may_be_smaller(self):
        self.assertEqual(chunks(["a", "b", "c", "d", "e"], 2), [["a", "b"], ["c", "d"], ["e"]])

    def test_size_larger_than_list_returns_single_chunk(self):
        self.assertEqual(chunks([1, 2], 5), [[1, 2]])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(chunks([], 3), [])

    def test_rejects_non_positive_size(self):
        for size in [0, -1]:
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    chunks([1, 2, 3], size)


class ClampTest(unittest.TestCase):
    def test_returns_value_when_inside_bounds(self):
        self.assertEqual(clamp(5, 1, 10), 5)

    def test_returns_lower_bound_when_value_is_too_low(self):
        self.assertEqual(clamp(-2, 0, 10), 0)

    def test_returns_upper_bound_when_value_is_too_high(self):
        self.assertEqual(clamp(15, 0, 10), 10)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_rejects_inverted_bounds(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTest(unittest.TestCase):
    def test_preserves_ascii_letters_digits_and_allowed_punctuation(self):
        self.assertEqual(safe_filename("Report-01_final.v2"), "Report-01_final.v2")

    def test_replaces_each_disallowed_character_with_underscore(self):
        self.assertEqual(safe_filename("bad name?/x"), "bad_name__x")

    def test_non_ascii_characters_are_replaced(self):
        self.assertEqual(safe_filename("résumé.pdf"), "r_sum_.pdf")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")


class ParseTagsTest(unittest.TestCase):
    def test_splits_comma_separated_text_and_strips_whitespace(self):
        self.assertEqual(parse_tags("alpha, beta,\tgamma\n"), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags("alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("red, blue, red, green, blue"), ["red", "blue", "green"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])

    def test_all_empty_values_return_empty_list(self):
        self.assertEqual(parse_tags(" ,,\t,\n "), [])


class PartitionTest(unittest.TestCase):
    def test_splits_matching_and_nonmatching_values_preserving_order(self):
        matching, nonmatching = partition(lambda value: value % 2 == 0, [1, 2, 3, 4, 5, 6])
        self.assertEqual(matching, [2, 4, 6])
        self.assertEqual(nonmatching, [1, 3, 5])

    def test_all_matching_values_leave_nonmatching_empty(self):
        self.assertEqual(partition(lambda value: value.startswith("a"), ["ant", "arc"]), (["ant", "arc"], []))

    def test_no_matching_values_leave_matching_empty(self):
        self.assertEqual(partition(lambda value: value > 10, [1, 2, 3]), ([], [1, 2, 3]))

    def test_empty_input_returns_two_empty_lists(self):
        self.assertEqual(partition(lambda value: True, []), ([], []))


class FlattenOnceTest(unittest.TestCase):
    def test_flattens_one_level_from_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_inner_lists_without_output_values(self):
        self.assertEqual(flatten_once([[1], [], [2, 3], []]), [1, 2, 3])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_accepts_outer_iterable(self):
        values = (part for part in [["a"], ["b", "c"]])
        self.assertEqual(flatten_once(values), ["a", "b", "c"])

    def test_only_flattens_one_level(self):
        self.assertEqual(flatten_once([[[1]], [2]]), [[1], 2])


class CoalesceTest(unittest.TestCase):
    def test_returns_first_non_none_value(self):
        self.assertEqual(coalesce(None, None, "value", "later"), "value")

    def test_keeps_zero_as_value(self):
        self.assertEqual(coalesce(None, 0, 1), 0)

    def test_keeps_empty_string_as_value(self):
        self.assertEqual(coalesce(None, "", "fallback"), "")

    def test_keeps_false_as_value(self):
        self.assertIs(coalesce(None, False, True), False)

    def test_returns_none_when_all_values_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_when_called_without_arguments(self):
        self.assertIsNone(coalesce())


class InvertMultimapTest(unittest.TestCase):
    def test_inverts_values_to_keys_preserving_source_order(self):
        mapping = {"a": ["x", "y"], "b": ["y", "z"], "c": ["x"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["a", "c"], "y": ["a", "b"], "z": ["b"]})

    def test_retains_duplicate_values_for_same_key(self):
        self.assertEqual(invert_multimap({"a": ["x", "x", "y"]}), {"x": ["a", "a"], "y": ["a"]})

    def test_retains_duplicate_values_across_keys(self):
        mapping = {"a": ["x"], "b": ["x", "x"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["a", "b", "b"]})

    def test_empty_value_lists_add_no_entries(self):
        self.assertEqual(invert_multimap({"a": [], "b": ["x"]}), {"x": ["b"]})

    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTest(unittest.TestCase):
    def test_returns_nested_value_for_key_path(self):
        data = {"user": {"profile": {"name": "Ava"}}}
        self.assertEqual(get_nested(data, ["user", "profile", "name"]), "Ava")

    def test_returns_none_when_key_is_absent(self):
        data = {"user": {"profile": {}}}
        self.assertIsNone(get_nested(data, ["user", "profile", "name"]))

    def test_returns_default_when_key_is_absent(self):
        data = {"user": {"profile": {}}}
        self.assertEqual(get_nested(data, ["user", "profile", "name"], "unknown"), "unknown")

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        data = {"user": {"profile": None}}
        self.assertEqual(get_nested(data, ["user", "profile", "name"], "unknown"), "unknown")

    def test_empty_keys_returns_input(self):
        data = {"user": {"name": "Ava"}}
        self.assertIs(get_nested(data, []), data)

    def test_none_leaf_value_is_returned_when_key_exists(self):
        data = {"user": {"deleted_at": None}}
        self.assertIsNone(get_nested(data, ["user", "deleted_at"], "missing"))


class ParsePositiveIntTest(unittest.TestCase):
    def test_parses_positive_ascii_digit_string(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_whitespace_before_parsing(self):
        self.assertEqual(parse_positive_int(" \t42\n"), 42)

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            parse_positive_int("0")

    def test_rejects_signs(self):
        for value in ["+1", "-1"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_decimal_points(self):
        for value in ["1.0", "1."]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_non_ascii_digits(self):
        with self.assertRaises(ValueError):
            parse_positive_int("١")

    def test_rejects_empty_or_non_digit_text(self):
        for value in ["", "  ", "12a"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)


class MergeCountsTest(unittest.TestCase):
    def test_sums_values_for_equal_keys(self):
        self.assertEqual(merge_counts({"a": 2, "b": 1}, {"a": 3, "c": 4}), {"a": 5, "b": 1, "c": 4})

    def test_accepts_any_number_of_dicts(self):
        self.assertEqual(merge_counts({"a": 1}, {"a": 2}, {"a": 3, "b": 4}), {"a": 6, "b": 4})

    def test_empty_dicts_do_not_change_result(self):
        self.assertEqual(merge_counts({}, {"a": 1}, {}), {"a": 1})

    def test_no_inputs_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

    def test_returns_new_dict_without_mutating_inputs(self):
        first = {"a": 1}
        second = {"a": 2}
        merged = merge_counts(first, second)

        self.assertEqual(merged, {"a": 3})
        self.assertEqual(first, {"a": 1})
        self.assertEqual(second, {"a": 2})
        self.assertIsNot(merged, first)


class PairwiseTest(unittest.TestCase):
    def test_returns_adjacent_pairs_for_multiple_values(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])

    def test_two_values_return_one_pair(self):
        self.assertEqual(pairwise(["a", "b"]), [("a", "b")])

    def test_single_value_returns_empty_list(self):
        self.assertEqual(pairwise([1]), [])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_accepts_iterables(self):
        values = (value for value in [1, 2, 3])
        self.assertEqual(pairwise(values), [(1, 2), (2, 3)])


class StripPrefixTest(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("app_utils", "app_"), "utils")

    def test_leaves_text_unchanged_when_prefix_absent(self):
        self.assertEqual(strip_prefix("app_utils", "lib_"), "app_utils")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("pre_pre_value", "pre_"), "pre_value")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("value", ""), "value")

    def test_prefix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_prefix("value", "value"), "")


class StripSuffixTest(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("report.csv", ".csv"), "report")

    def test_leaves_text_unchanged_when_suffix_absent(self):
        self.assertEqual(strip_suffix("report.csv", ".txt"), "report.csv")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("archive.tar.tar", ".tar"), "archive.tar")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("value", ""), "value")

    def test_suffix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_suffix("value", "value"), "")


class IndexByTest(unittest.TestCase):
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

    def test_values_are_original_item_objects(self):
        item = {"id": "a", "name": "Alpha"}
        indexed = index_by([item], "id")
        self.assertIs(indexed["a"], item)


class GroupByTest(unittest.TestCase):
    def test_groups_dictionaries_by_supplied_key(self):
        items = [
            {"team": "red", "name": "Ava"},
            {"team": "blue", "name": "Ben"},
            {"team": "red", "name": "Cam"},
        ]
        self.assertEqual(group_by(items, "team"), {"red": [items[0], items[2]], "blue": [items[1]]})

    def test_preserves_element_order_within_groups(self):
        items = [{"kind": "task", "id": 1}, {"kind": "task", "id": 2}, {"kind": "task", "id": 3}]
        self.assertEqual(group_by(items, "kind"), {"task": items})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"kind": "task"}, {"id": 2}], "kind")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(group_by([], "kind"), {})

    def test_values_are_original_item_objects(self):
        item = {"kind": "task", "id": 1}
        grouped = group_by([item], "kind")
        self.assertIs(grouped["task"][0], item)


class IsAsciiIdentifierTest(unittest.TestCase):
    def test_accepts_ascii_letter_start(self):
        self.assertTrue(is_ascii_identifier("alpha_123"))
        self.assertTrue(is_ascii_identifier("Z"))

    def test_accepts_underscore_start(self):
        self.assertTrue(is_ascii_identifier("_private"))

    def test_rejects_digit_start(self):
        self.assertFalse(is_ascii_identifier("1alpha"))

    def test_rejects_disallowed_characters(self):
        for value in ["has-hyphen", "has space", "has.dot"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        self.assertFalse(is_ascii_identifier("éclair"))

    def test_rejects_empty_text(self):
        self.assertFalse(is_ascii_identifier(""))


class RoundUpMultipleTest(unittest.TestCase):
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
            round_up_multiple(-1, 5)

    def test_rejects_nonpositive_step(self):
        for step in [0, -3]:
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    round_up_multiple(10, step)


class RotateTest(unittest.TestCase):
    def test_rotates_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])

    def test_large_rotation_wraps_around(self):
        self.assertEqual(rotate([1, 2, 3, 4], 6), [3, 4, 1, 2])

    def test_negative_rotation_rotates_left(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 3), [])

    def test_zero_rotation_returns_new_equal_list(self):
        values = [1, 2, 3]
        rotated = rotate(values, 0)
        self.assertEqual(rotated, values)
        self.assertIsNot(rotated, values)

    def test_does_not_mutate_input(self):
        values = [1, 2, 3]
        rotate(values, 1)
        self.assertEqual(values, [1, 2, 3])


class CountRunsTest(unittest.TestCase):
    def test_counts_adjacent_equal_values(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "c"]), [("a", 2), ("b", 3), ("c", 1)])

    def test_non_adjacent_repeats_are_separate_runs(self):
        self.assertEqual(count_runs(["a", "b", "a"]), [("a", 1), ("b", 1), ("a", 1)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_single_value_returns_one_run(self):
        self.assertEqual(count_runs([5]), [(5, 1)])

    def test_accepts_iterables(self):
        values = (value for value in [1, 1, 2])
        self.assertEqual(count_runs(values), [(1, 2), (2, 1)])


class ParseKeyValueTest(unittest.TestCase):
    def test_splits_at_first_equals_sign(self):
        self.assertEqual(parse_key_value("path=a=b"), ("path", "a=b"))

    def test_strips_key_and_value(self):
        self.assertEqual(parse_key_value("  name  =  Ava  "), ("name", "Ava"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("name="), ("name", ""))

    def test_strips_empty_value_to_empty_string(self):
        self.assertEqual(parse_key_value("name=   "), ("name", ""))

    def test_rejects_absent_equals_sign(self):
        with self.assertRaises(ValueError):
            parse_key_value("name")

    def test_rejects_empty_key(self):
        for value in ["=value", "   =value"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_key_value(value)


class BoundedAppendTest(unittest.TestCase):
    def test_appends_value_and_keeps_last_limit_elements(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 3), [2, 3, 4])

    def test_limit_larger_than_result_keeps_all_elements(self):
        self.assertEqual(bounded_append([1, 2], 3, 5), [1, 2, 3])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(bounded_append([1, 2], 3, 0), [])

    def test_rejects_negative_limit(self):
        with self.assertRaises(ValueError):
            bounded_append([1], 2, -1)

    def test_returns_new_list_without_mutating_input(self):
        values = [1, 2]
        result = bounded_append(values, 3, 3)

        self.assertEqual(result, [1, 2, 3])
        self.assertEqual(values, [1, 2])
        self.assertIsNot(result, values)
