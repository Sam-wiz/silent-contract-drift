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
    def test_keeps_lowercase_ascii_letters_and_digits(self):
        self.assertEqual(slugify("abc123"), "abc123")

    def test_lowercases_ascii_letters(self):
        self.assertEqual(slugify("Order Settlement V2"), "order-settlement-v2")

    def test_replaces_other_runs_with_single_dash(self):
        self.assertEqual(slugify("alpha___beta   gamma!!!delta"), "alpha-beta-gamma-delta")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify(" -- Alpha -- Beta -- "), "alpha-beta")

    def test_returns_empty_for_empty_or_all_separators(self):
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify(" / _ + "), "")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")


class StableUniqueTests(unittest.TestCase):
    def test_returns_distinct_strings_in_first_occurrence_order(self):
        self.assertEqual(
            stable_unique(["beta", "alpha", "beta", "gamma", "alpha"]),
            ["beta", "alpha", "gamma"],
        )

    def test_accepts_any_iterable(self):
        strings = (item for item in ["a", "b", "a", "c", "b"])
        self.assertEqual(stable_unique(strings), ["a", "b", "c"])

    def test_treats_case_sensitive_strings_as_distinct(self):
        self.assertEqual(stable_unique(["One", "one", "One"]), ["One", "one"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])


class ParseBoolTests(unittest.TestCase):
    def test_parses_true_values(self):
        for value in ["true", "TRUE", "Yes", "1"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), True)

    def test_parses_false_values(self):
        for value in ["false", "FALSE", "No", "0"]:
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), False)

    def test_strips_whitespace_before_parsing(self):
        self.assertIs(parse_bool("  yes\t"), True)
        self.assertIs(parse_bool("\n no  "), False)

    def test_rejects_unrecognized_values(self):
        for value in ["", "y", "t", "2", "truthy", "none"]:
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
        self.assertEqual(clamp(-3, 0, 10), 0)

    def test_returns_upper_bound_when_value_is_too_high(self):
        self.assertEqual(clamp(12, 0, 10), 10)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_rejects_lower_bound_above_upper_bound(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_keeps_ascii_letters_digits_dot_dash_and_underscore(self):
        self.assertEqual(safe_filename("Report-01_draft.txt"), "Report-01_draft.txt")

    def test_replaces_each_disallowed_character_with_underscore(self):
        self.assertEqual(safe_filename("sales report: q1/q2"), "sales_report__q1_q2")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("café.txt"), "caf_.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text(self):
        self.assertEqual(parse_tags("alpha,beta,gamma"), ["alpha", "beta", "gamma"])

    def test_strips_whitespace(self):
        self.assertEqual(parse_tags(" alpha, beta\t,\ngamma "), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags("alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])


class PartitionTests(unittest.TestCase):
    def test_splits_matching_and_nonmatching_items(self):
        self.assertEqual(
            partition(lambda value: value % 2 == 0, [1, 2, 3, 4, 5]),
            ([2, 4], [1, 3, 5]),
        )

    def test_preserves_order_within_each_group(self):
        self.assertEqual(
            partition(lambda value: value.startswith("a"), ["ax", "by", "az", "bz"]),
            (["ax", "az"], ["by", "bz"]),
        )

    def test_all_matching_returns_empty_nonmatching(self):
        self.assertEqual(partition(lambda value: value > 0, [1, 2, 3]), ([1, 2, 3], []))

    def test_no_matching_returns_empty_matching(self):
        self.assertEqual(partition(lambda value: value > 10, [1, 2, 3]), ([], [1, 2, 3]))

    def test_empty_list_returns_two_empty_lists(self):
        self.assertEqual(partition(bool, []), ([], []))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_from_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_without_output_items(self):
        self.assertEqual(flatten_once([[1], [], [2, 3], []]), [1, 2, 3])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_preserves_nested_lists_inside_inner_lists(self):
        self.assertEqual(flatten_once([[1, [2, 3]], [[4]]]), [1, [2, 3], [4]])

    def test_accepts_outer_iterable(self):
        groups = (group for group in [["a"], ["b", "c"]])
        self.assertEqual(flatten_once(groups), ["a", "b", "c"])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_argument(self):
        self.assertEqual(coalesce(None, "fallback", "later"), "fallback")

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
        self.assertEqual(
            invert_multimap({"a": ["x", "y"], "b": ["y"]}),
            {"x": ["a"], "y": ["a", "b"]},
        )

    def test_preserves_source_key_order_for_shared_values(self):
        self.assertEqual(
            invert_multimap({"first": ["tag"], "second": ["tag"], "third": ["tag"]}),
            {"tag": ["first", "second", "third"]},
        )

    def test_retains_duplicate_values_for_same_key(self):
        self.assertEqual(invert_multimap({"a": ["x", "x"]}), {"x": ["a", "a"]})

    def test_skips_keys_with_empty_value_lists(self):
        self.assertEqual(invert_multimap({"a": [], "b": ["x"]}), {"x": ["b"]})

    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_returns_nested_value_for_existing_key_path(self):
        data = {"order": {"customer": {"id": 42}}}
        self.assertEqual(get_nested(data, ["order", "customer", "id"]), 42)

    def test_returns_default_none_when_key_is_absent(self):
        data = {"order": {"customer": {}}}
        self.assertIsNone(get_nested(data, ["order", "customer", "id"]))

    def test_returns_custom_default_when_key_is_absent(self):
        data = {"order": {}}
        self.assertEqual(get_nested(data, ["order", "total"], default=0), 0)

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        data = {"order": {"customer": "anonymous"}}
        self.assertEqual(get_nested(data, ["order", "customer", "id"], "missing"), "missing")

    def test_empty_keys_returns_input(self):
        data = {"order": {"id": 42}}
        self.assertIs(get_nested(data, []), data)

    def test_preserves_falsey_existing_values(self):
        data = {"flags": {"active": False}, "counts": {"items": 0}}
        self.assertIs(get_nested(data, ["flags", "active"], default=True), False)
        self.assertEqual(get_nested(data, ["counts", "items"], default=10), 0)


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_positive_ascii_digits(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_whitespace_before_parsing(self):
        self.assertEqual(parse_positive_int("  42\n"), 42)

    def test_rejects_zero(self):
        for value in ["0", "000"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_signs_and_decimal_points(self):
        for value in ["+1", "-1", "1.0", "1."]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_empty_and_non_digit_strings(self):
        for value in ["", "   ", "12a", "one"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_non_ascii_digits(self):
        with self.assertRaises(ValueError):
            parse_positive_int("１２")


class MergeCountsTests(unittest.TestCase):
    def test_sums_values_for_equal_keys(self):
        self.assertEqual(
            merge_counts({"a": 1, "b": 2}, {"a": 3, "c": 4}),
            {"a": 4, "b": 2, "c": 4},
        )

    def test_accepts_any_number_of_dicts(self):
        self.assertEqual(
            merge_counts({"a": 1}, {"a": 2}, {"a": 3}, {"b": 4}),
            {"a": 6, "b": 4},
        )

    def test_no_dicts_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

    def test_includes_zero_and_negative_values(self):
        self.assertEqual(merge_counts({"a": 0, "b": -2}, {"b": 5}), {"a": 0, "b": 3})

    def test_returns_new_dict_without_mutating_inputs(self):
        first = {"a": 1}
        second = {"a": 2}
        merged = merge_counts(first, second)

        self.assertEqual(merged, {"a": 3})
        self.assertIsNot(merged, first)
        self.assertIsNot(merged, second)
        self.assertEqual(first, {"a": 1})
        self.assertEqual(second, {"a": 2})


class PairwiseTests(unittest.TestCase):
    def test_returns_adjacent_pairs_as_tuples(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])

    def test_two_items_returns_one_pair(self):
        self.assertEqual(pairwise(["a", "b"]), [("a", "b")])

    def test_one_item_returns_empty_list(self):
        self.assertEqual(pairwise([1]), [])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_accepts_iterable_input(self):
        values = (value for value in [1, 2, 3])
        self.assertEqual(pairwise(values), [(1, 2), (2, 3)])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("api:orders", "api:"), "orders")

    def test_leaves_text_unchanged_when_prefix_is_absent(self):
        self.assertEqual(strip_prefix("orders", "api:"), "orders")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("preprevalue", "pre"), "prevalue")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("orders", ""), "orders")

    def test_exact_prefix_match_returns_empty_string(self):
        self.assertEqual(strip_prefix("api:", "api:"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("orders.json", ".json"), "orders")

    def test_leaves_text_unchanged_when_suffix_is_absent(self):
        self.assertEqual(strip_suffix("orders", ".json"), "orders")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("value.txt.txt", ".txt"), "value.txt")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("orders", ""), "orders")

    def test_exact_suffix_match_returns_empty_string(self):
        self.assertEqual(strip_suffix(".json", ".json"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_dictionaries_by_supplied_key(self):
        rows = [{"id": "a", "name": "Alpha"}, {"id": "b", "name": "Beta"}]
        self.assertEqual(index_by(rows, "id"), {"a": rows[0], "b": rows[1]})

    def test_later_duplicates_win(self):
        rows = [{"id": "a", "name": "First"}, {"id": "a", "name": "Second"}]
        self.assertEqual(index_by(rows, "id"), {"a": rows[1]})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            index_by([{"id": "a"}, {"name": "Beta"}], "id")

    def test_empty_list_returns_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})

    def test_result_values_are_original_dictionaries(self):
        row = {"id": "a", "name": "Alpha"}
        indexed = index_by([row], "id")
        self.assertIs(indexed["a"], row)


class GroupByTests(unittest.TestCase):
    def test_groups_dictionaries_by_supplied_key(self):
        rows = [
            {"status": "open", "id": 1},
            {"status": "closed", "id": 2},
            {"status": "open", "id": 3},
        ]
        self.assertEqual(group_by(rows, "status"), {"open": [rows[0], rows[2]], "closed": [rows[1]]})

    def test_preserves_element_order_within_groups(self):
        rows = [
            {"team": "a", "name": "first"},
            {"team": "a", "name": "second"},
            {"team": "a", "name": "third"},
        ]
        self.assertEqual(group_by(rows, "team"), {"a": rows})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"id": 1}, {"name": "missing"}], "id")

    def test_empty_list_returns_empty_dict(self):
        self.assertEqual(group_by([], "id"), {})

    def test_group_values_are_original_dictionaries(self):
        row = {"status": "open", "id": 1}
        grouped = group_by([row], "status")
        self.assertIs(grouped["open"][0], row)


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letters_and_underscore_as_first_character(self):
        for value in ["name", "Name", "_name"]:
            with self.subTest(value=value):
                self.assertTrue(is_ascii_identifier(value))

    def test_accepts_ascii_digits_after_first_character(self):
        self.assertTrue(is_ascii_identifier("name_123"))

    def test_rejects_empty_string(self):
        self.assertFalse(is_ascii_identifier(""))

    def test_rejects_digit_as_first_character(self):
        self.assertFalse(is_ascii_identifier("1name"))

    def test_rejects_non_identifier_characters(self):
        for value in ["first-name", "first name", "name.value"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        for value in ["café", "名字", "éclair"]:
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))


class RoundUpMultipleTests(unittest.TestCase):
    def test_returns_value_when_already_multiple(self):
        self.assertEqual(round_up_multiple(12, 3), 12)

    def test_rounds_up_to_next_step_multiple(self):
        self.assertEqual(round_up_multiple(13, 5), 15)

    def test_zero_value_returns_zero_for_positive_step(self):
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

    def test_negative_n_rotates_left(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_large_n_wraps_by_list_length(self):
        self.assertEqual(rotate([1, 2, 3, 4], 6), [3, 4, 1, 2])

    def test_zero_n_returns_equal_new_list(self):
        items = [1, 2, 3]
        rotated = rotate(items, 0)
        self.assertEqual(rotated, [1, 2, 3])
        self.assertIsNot(rotated, items)

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 5), [])
        self.assertEqual(rotate([], -2), [])

    def test_does_not_mutate_input_list(self):
        items = [1, 2, 3]
        self.assertEqual(rotate(items, 1), [3, 1, 2])
        self.assertEqual(items, [1, 2, 3])


class CountRunsTests(unittest.TestCase):
    def test_counts_adjacent_equal_values(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "c"]), [("a", 2), ("b", 3), ("c", 1)])

    def test_non_adjacent_equal_values_are_separate_runs(self):
        self.assertEqual(count_runs(["a", "b", "a"]), [("a", 1), ("b", 1), ("a", 1)])

    def test_single_item_returns_one_run(self):
        self.assertEqual(count_runs([7]), [(7, 1)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_accepts_iterable_input(self):
        values = (value for value in [1, 1, 2])
        self.assertEqual(count_runs(values), [(1, 2), (2, 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_at_first_equals_sign(self):
        self.assertEqual(parse_key_value("name=value=with=equals"), ("name", "value=with=equals"))

    def test_strips_key_and_value(self):
        self.assertEqual(parse_key_value(" name = value "), ("name", "value"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("name="), ("name", ""))
        self.assertEqual(parse_key_value("name=   "), ("name", ""))

    def test_rejects_absent_equals_sign(self):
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

    def test_returns_last_limit_elements_after_append(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 2), [3, 4])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(bounded_append([1, 2], 3, 0), [])

    def test_rejects_negative_limit(self):
        with self.assertRaises(ValueError):
            bounded_append([1, 2], 3, -1)

    def test_does_not_mutate_input_list(self):
        items = [1, 2]
        self.assertEqual(bounded_append(items, 3, 2), [2, 3])
        self.assertEqual(items, [1, 2])

    def test_accepts_iterable_input(self):
        items = (value for value in [1, 2])
        self.assertEqual(bounded_append(items, 3, 3), [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
