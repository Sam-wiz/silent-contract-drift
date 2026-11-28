import unittest

from app.utils import (
    bounded_append,
    chunks,
    clamp,
    coalesce,
    count_runs,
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
    flatten_once,
    get_nested,
    round_up_multiple,
    rotate,
    safe_filename,
    slugify,
    stable_unique,
    strip_prefix,
    strip_suffix,
)


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters(self):
        self.assertEqual(slugify("Hello WORLD"), "hello-world")

    def test_replaces_other_runs_with_single_dash(self):
        self.assertEqual(slugify("alpha___ beta...gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  /Alpha Beta!/  "), "alpha-beta")

    def test_preserves_digits(self):
        self.assertEqual(slugify("Release 2026 v2"), "release-2026-v2")

    def test_returns_empty_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" --! \t\n "), "")

    def test_treats_non_ascii_as_separators(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")


class StableUniqueTests(unittest.TestCase):
    def test_preserves_first_occurrence_order(self):
        values = ["alpha", "beta", "alpha", "gamma", "beta"]
        self.assertEqual(stable_unique(values), ["alpha", "beta", "gamma"])

    def test_handles_empty_iterable(self):
        self.assertEqual(stable_unique([]), [])

    def test_accepts_any_iterable(self):
        values = (value for value in ["a", "b", "a", "c", "b"])
        self.assertEqual(stable_unique(values), ["a", "b", "c"])

    def test_treats_strings_case_sensitively(self):
        self.assertEqual(stable_unique(["A", "a", "A"]), ["A", "a"])


class ParseBoolTests(unittest.TestCase):
    def test_parses_true_values_case_insensitively(self):
        self.assertIs(parse_bool("true"), True)
        self.assertIs(parse_bool("YES"), True)
        self.assertIs(parse_bool("1"), True)

    def test_parses_false_values_case_insensitively(self):
        self.assertIs(parse_bool("false"), False)
        self.assertIs(parse_bool("NO"), False)
        self.assertIs(parse_bool("0"), False)

    def test_strips_surrounding_whitespace(self):
        self.assertIs(parse_bool("  yes\t\n"), True)
        self.assertIs(parse_bool("\n no  "), False)

    def test_rejects_unknown_values(self):
        with self.assertRaises(ValueError):
            parse_bool("on")

    def test_rejects_empty_values(self):
        with self.assertRaises(ValueError):
            parse_bool("   ")


class ChunksTests(unittest.TestCase):
    def test_splits_into_lists_at_most_size(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_exact_multiple_has_no_empty_tail(self):
        self.assertEqual(chunks(["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]])

    def test_size_larger_than_input_returns_one_chunk(self):
        self.assertEqual(chunks([1, 2], 5), [[1, 2]])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(chunks([], 3), [])

    def test_rejects_zero_size(self):
        with self.assertRaises(ValueError):
            chunks([1, 2], 0)

    def test_rejects_negative_size(self):
        with self.assertRaises(ValueError):
            chunks([1, 2], -1)


class ClampTests(unittest.TestCase):
    def test_returns_value_inside_bounds(self):
        self.assertEqual(clamp(5, 1, 10), 5)

    def test_bounds_to_lower_limit(self):
        self.assertEqual(clamp(-3, 0, 10), 0)

    def test_bounds_to_upper_limit(self):
        self.assertEqual(clamp(15, 0, 10), 10)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_allows_equal_lower_and_upper(self):
        self.assertEqual(clamp(12, 7, 7), 7)

    def test_rejects_lower_greater_than_upper(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_preserves_allowed_ascii_characters(self):
        self.assertEqual(safe_filename("Report-2026_v1.2.txt"), "Report-2026_v1.2.txt")

    def test_replaces_each_disallowed_character_with_underscore(self):
        self.assertEqual(safe_filename("a b/c:name"), "a_b_c_name")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("café-Δ.txt"), "caf_-_.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")

    def test_whitespace_only_is_replaced_not_unnamed(self):
        self.assertEqual(safe_filename(" \t"), "__")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text(self):
        self.assertEqual(parse_tags("alpha,beta,gamma"), ["alpha", "beta", "gamma"])

    def test_strips_whitespace_around_tags(self):
        self.assertEqual(parse_tags(" alpha, beta\t,\ngamma "), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags(",alpha,, ,beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_text_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])


class PartitionTests(unittest.TestCase):
    def test_splits_matching_and_nonmatching_values(self):
        matching, nonmatching = partition(lambda value: value % 2 == 0, [1, 2, 3, 4, 5])
        self.assertEqual(matching, [2, 4])
        self.assertEqual(nonmatching, [1, 3, 5])

    def test_preserves_order_within_each_result(self):
        matching, nonmatching = partition(lambda value: value.startswith("a"), ["ant", "bee", "ape", "cat"])
        self.assertEqual(matching, ["ant", "ape"])
        self.assertEqual(nonmatching, ["bee", "cat"])

    def test_all_matching_returns_empty_nonmatching(self):
        self.assertEqual(partition(lambda value: value > 0, [1, 2, 3]), ([1, 2, 3], []))

    def test_none_matching_returns_empty_matching(self):
        self.assertEqual(partition(lambda value: value > 10, [1, 2, 3]), ([], [1, 2, 3]))

    def test_empty_list_returns_two_empty_lists(self):
        self.assertEqual(partition(lambda value: True, []), ([], []))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_of_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_without_output_elements(self):
        self.assertEqual(flatten_once([[1], [], [2, 3], []]), [1, 2, 3])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_accepts_iterable_of_lists(self):
        groups = (group for group in [["a"], ["b", "c"]])
        self.assertEqual(flatten_once(groups), ["a", "b", "c"])

    def test_flattens_only_one_level(self):
        self.assertEqual(flatten_once([[[1]], [[2], [3]]]), [[1], [2], [3]])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_value(self):
        self.assertEqual(coalesce(None, "first", "second"), "first")

    def test_returns_none_when_all_values_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_when_called_without_values(self):
        self.assertIsNone(coalesce())

    def test_keeps_false_value(self):
        self.assertIs(coalesce(None, False, True), False)

    def test_keeps_zero_value(self):
        self.assertEqual(coalesce(None, 0, 1), 0)

    def test_keeps_empty_string_value(self):
        self.assertEqual(coalesce(None, "", "fallback"), "")


class InvertMultimapTests(unittest.TestCase):
    def test_inverts_values_to_lists_of_keys(self):
        mapping = {"a": ["x", "y"], "b": ["y", "z"]}
        self.assertEqual(invert_multimap(mapping), {"x": ["a"], "y": ["a", "b"], "z": ["b"]})

    def test_preserves_source_key_order_for_each_value(self):
        mapping = {"first": ["shared"], "second": ["other", "shared"], "third": ["shared"]}
        self.assertEqual(invert_multimap(mapping)["shared"], ["first", "second", "third"])

    def test_retains_duplicate_values_for_same_key(self):
        self.assertEqual(invert_multimap({"a": ["x", "x"]}), {"x": ["a", "a"]})

    def test_ignores_empty_value_lists(self):
        self.assertEqual(invert_multimap({"a": [], "b": ["x"]}), {"x": ["b"]})

    def test_empty_mapping_returns_empty_mapping(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_traverses_nested_dicts(self):
        data = {"order": {"customer": {"id": "cus_123"}}}
        self.assertEqual(get_nested(data, ["order", "customer", "id"]), "cus_123")

    def test_returns_default_when_key_is_absent(self):
        self.assertIsNone(get_nested({"a": {}}, ["a", "missing"]))

    def test_returns_custom_default_when_key_is_absent(self):
        self.assertEqual(get_nested({"a": {}}, ["a", "missing"], default="fallback"), "fallback")

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        self.assertEqual(get_nested({"a": "not-a-dict"}, ["a", "b"], default=0), 0)

    def test_empty_keys_returns_input(self):
        data = {"a": {"b": 1}}
        self.assertIs(get_nested(data, []), data)

    def test_can_return_none_value_when_key_exists(self):
        self.assertIsNone(get_nested({"a": {"b": None}}, ["a", "b"], default="fallback"))


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_positive_ascii_digit_string(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_surrounding_whitespace(self):
        self.assertEqual(parse_positive_int("  42\t\n"), 42)

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            parse_positive_int("0")

    def test_rejects_signed_values(self):
        with self.assertRaises(ValueError):
            parse_positive_int("+1")
        with self.assertRaises(ValueError):
            parse_positive_int("-1")

    def test_rejects_decimal_points(self):
        with self.assertRaises(ValueError):
            parse_positive_int("1.5")

    def test_rejects_empty_or_blank_values(self):
        with self.assertRaises(ValueError):
            parse_positive_int("")
        with self.assertRaises(ValueError):
            parse_positive_int("   ")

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
        self.assertEqual(merge_counts({"a": 1}, {"a": 2}, {"a": 3}), {"a": 6})

    def test_disjoint_keys_are_copied(self):
        self.assertEqual(merge_counts({"a": 1}, {"b": 2}), {"a": 1, "b": 2})

    def test_no_dicts_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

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
    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_single_item_returns_empty_list(self):
        self.assertEqual(pairwise(["only"]), [])

    def test_two_items_return_one_pair(self):
        self.assertEqual(pairwise(["a", "b"]), [("a", "b")])

    def test_returns_adjacent_pairs_preserving_order(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("prelude", "pre"), "lude")

    def test_leaves_text_unchanged_when_prefix_absent(self):
        self.assertEqual(strip_prefix("prelude", "post"), "prelude")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("preprelude", "pre"), "prelude")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("text", ""), "text")

    def test_prefix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_prefix("text", "text"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("filename.txt", ".txt"), "filename")

    def test_leaves_text_unchanged_when_suffix_absent(self):
        self.assertEqual(strip_suffix("filename.txt", ".csv"), "filename.txt")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("archive.tar.tar", ".tar"), "archive.tar")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("text", ""), "text")

    def test_suffix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_suffix("text", "text"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_dictionaries_by_supplied_key(self):
        items = [{"id": "a", "value": 1}, {"id": "b", "value": 2}]
        self.assertEqual(index_by(items, "id"), {"a": items[0], "b": items[1]})

    def test_later_duplicates_win(self):
        first = {"id": "a", "value": 1}
        second = {"id": "a", "value": 2}
        self.assertEqual(index_by([first, second], "id"), {"a": second})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            index_by([{"id": "a"}, {"value": 2}], "id")

    def test_empty_list_returns_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})


class GroupByTests(unittest.TestCase):
    def test_groups_dictionaries_by_supplied_key(self):
        first = {"type": "book", "title": "A"}
        second = {"type": "game", "title": "B"}
        third = {"type": "book", "title": "C"}
        self.assertEqual(group_by([first, second, third], "type"), {"book": [first, third], "game": [second]})

    def test_preserves_element_order_within_groups(self):
        items = [
            {"status": "open", "id": 1},
            {"status": "open", "id": 2},
            {"status": "closed", "id": 3},
            {"status": "open", "id": 4},
        ]
        grouped = group_by(items, "status")
        self.assertEqual([item["id"] for item in grouped["open"]], [1, 2, 4])

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"type": "book"}, {"title": "missing type"}], "type")

    def test_empty_list_returns_empty_dict(self):
        self.assertEqual(group_by([], "type"), {})


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letter_start(self):
        self.assertTrue(is_ascii_identifier("alpha_123"))
        self.assertTrue(is_ascii_identifier("Zed"))

    def test_accepts_underscore_start(self):
        self.assertTrue(is_ascii_identifier("_private"))

    def test_rejects_empty_text(self):
        self.assertFalse(is_ascii_identifier(""))

    def test_rejects_digit_start(self):
        self.assertFalse(is_ascii_identifier("1alpha"))

    def test_rejects_dash_or_space_in_body(self):
        self.assertFalse(is_ascii_identifier("alpha-beta"))
        self.assertFalse(is_ascii_identifier("alpha beta"))

    def test_rejects_non_ascii_letters(self):
        self.assertFalse(is_ascii_identifier("éclair"))
        self.assertFalse(is_ascii_identifier("alphaé"))


class RoundUpMultipleTests(unittest.TestCase):
    def test_returns_value_when_already_multiple(self):
        self.assertEqual(round_up_multiple(12, 3), 12)

    def test_rounds_up_to_next_step_multiple(self):
        self.assertEqual(round_up_multiple(13, 5), 15)

    def test_zero_rounds_to_zero(self):
        self.assertEqual(round_up_multiple(0, 5), 0)

    def test_step_one_returns_value(self):
        self.assertEqual(round_up_multiple(7, 1), 7)

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            round_up_multiple(-1, 5)

    def test_rejects_zero_step(self):
        with self.assertRaises(ValueError):
            round_up_multiple(10, 0)

    def test_rejects_negative_step(self):
        with self.assertRaises(ValueError):
            round_up_multiple(10, -5)


class RotateTests(unittest.TestCase):
    def test_rotates_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])

    def test_allows_negative_n(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 3), [])

    def test_zero_rotation_returns_equal_new_list(self):
        values = [1, 2, 3]
        rotated = rotate(values, 0)

        self.assertEqual(rotated, [1, 2, 3])
        self.assertIsNot(rotated, values)

    def test_large_rotation_wraps(self):
        self.assertEqual(rotate(["a", "b", "c"], 4), ["c", "a", "b"])

    def test_does_not_mutate_input(self):
        values = [1, 2, 3]
        rotate(values, 2)
        self.assertEqual(values, [1, 2, 3])


class CountRunsTests(unittest.TestCase):
    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_single_value_has_count_one(self):
        self.assertEqual(count_runs(["a"]), [("a", 1)])

    def test_counts_consecutive_equal_values(self):
        self.assertEqual(count_runs(["a", "a", "b", "b", "b", "c"]), [("a", 2), ("b", 3), ("c", 1)])

    def test_non_adjacent_equal_values_are_separate_runs(self):
        self.assertEqual(count_runs(["a", "b", "a"]), [("a", 1), ("b", 1), ("a", 1)])

    def test_preserves_value_objects(self):
        first = {"id": 1}
        second = {"id": 2}
        self.assertEqual(count_runs([first, first, second]), [(first, 2), (second, 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_key_and_value_at_equals(self):
        self.assertEqual(parse_key_value("name=sam"), ("name", "sam"))

    def test_strips_both_parts(self):
        self.assertEqual(parse_key_value(" name = value "), ("name", "value"))

    def test_splits_at_first_equals_only(self):
        self.assertEqual(parse_key_value("token=a=b=c"), ("token", "a=b=c"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("name="), ("name", ""))

    def test_rejects_absent_equals(self):
        with self.assertRaises(ValueError):
            parse_key_value("name")

    def test_rejects_empty_key(self):
        with self.assertRaises(ValueError):
            parse_key_value("=value")
        with self.assertRaises(ValueError):
            parse_key_value("   =value")


class BoundedAppendTests(unittest.TestCase):
    def test_appends_without_trimming_when_under_limit(self):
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
