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


class Smoke(unittest.TestCase):
    def test_package_imports(self):
        import app.settlement
        self.assertTrue(callable(app.settlement.settle))


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_preserves_digits(self):
        self.assertEqual(slugify("Release V2 API"), "release-v2-api")

    def test_replaces_runs_of_non_slug_characters_with_single_dash(self):
        self.assertEqual(slugify(" one---two___three  four "), "one-two-three-four")

    def test_treats_non_ascii_as_separators(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("!!Ready?"), "ready")

    def test_empty_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify("— / ☃"), "")


class StableUniqueTests(unittest.TestCase):
    def test_returns_distinct_strings_in_first_occurrence_order(self):
        self.assertEqual(
            stable_unique(["beta", "alpha", "beta", "gamma", "alpha"]),
            ["beta", "alpha", "gamma"],
        )

    def test_keeps_already_unique_strings_unchanged(self):
        self.assertEqual(stable_unique(["a", "b", "c"]), ["a", "b", "c"])

    def test_accepts_generators(self):
        values = (value for value in ["x", "y", "x", "z"])
        self.assertEqual(stable_unique(values), ["x", "y", "z"])

    def test_empty_iterable_returns_empty_list(self):
        self.assertEqual(stable_unique([]), [])

    def test_string_distinctness_is_case_sensitive(self):
        self.assertEqual(stable_unique(["ID", "id", "ID"]), ["ID", "id"])


class ParseBoolTests(unittest.TestCase):
    def test_parses_true_values(self):
        for value in ("true", "yes", "1"):
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), True)

    def test_parses_false_values(self):
        for value in ("false", "no", "0"):
            with self.subTest(value=value):
                self.assertIs(parse_bool(value), False)

    def test_strips_whitespace_and_ignores_case(self):
        self.assertIs(parse_bool("  YES\n"), True)
        self.assertIs(parse_bool("\tFalse "), False)

    def test_rejects_unknown_values(self):
        for value in ("", "maybe", "2", "truthy"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_bool(value)


class ChunksTests(unittest.TestCase):
    def test_splits_list_into_lists_of_at_most_size(self):
        self.assertEqual(chunks([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_exact_multiple_has_no_empty_tail(self):
        self.assertEqual(chunks(["a", "b", "c", "d"], 2), [["a", "b"], ["c", "d"]])

    def test_size_larger_than_input_returns_single_chunk(self):
        self.assertEqual(chunks([1, 2], 10), [[1, 2]])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(chunks([], 3), [])

    def test_rejects_non_positive_size(self):
        for size in (0, -1):
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    chunks([1, 2, 3], size)


class ClampTests(unittest.TestCase):
    def test_returns_value_when_within_bounds(self):
        self.assertEqual(clamp(5, 1, 10), 5)

    def test_bounds_value_to_lower_limit(self):
        self.assertEqual(clamp(-3, 0, 10), 0)

    def test_bounds_value_to_upper_limit(self):
        self.assertEqual(clamp(12, 0, 10), 10)

    def test_bounds_are_inclusive(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_rejects_lower_greater_than_upper(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 1)


class SafeFilenameTests(unittest.TestCase):
    def test_preserves_ascii_letters_digits_and_safe_punctuation(self):
        self.assertEqual(safe_filename("Report-2026_v1.2.txt"), "Report-2026_v1.2.txt")

    def test_replaces_each_unsafe_character_with_underscore(self):
        self.assertEqual(safe_filename("report final/2026?.txt"), "report_final_2026_.txt")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(safe_filename("café résumé.txt"), "caf__r_sum_.txt")

    def test_empty_input_returns_unnamed(self):
        self.assertEqual(safe_filename(""), "unnamed")

    def test_all_unsafe_non_empty_input_returns_underscores(self):
        self.assertEqual(safe_filename(" /:*"), "____")


class ParseTagsTests(unittest.TestCase):
    def test_splits_comma_separated_text_and_strips_whitespace(self):
        self.assertEqual(parse_tags("alpha, beta ,gamma"), ["alpha", "beta", "gamma"])

    def test_discards_empty_values(self):
        self.assertEqual(parse_tags("alpha,, , beta,"), ["alpha", "beta"])

    def test_deduplicates_preserving_first_occurrence_order(self):
        self.assertEqual(parse_tags("beta,alpha,beta,gamma,alpha"), ["beta", "alpha", "gamma"])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(parse_tags(""), [])

    def test_deduplication_is_case_sensitive(self):
        self.assertEqual(parse_tags("Tag, tag,Tag"), ["Tag", "tag"])


class PartitionTests(unittest.TestCase):
    def test_splits_values_by_predicate(self):
        self.assertEqual(partition(lambda value: value % 2 == 0, [1, 2, 3, 4]), ([2, 4], [1, 3]))

    def test_preserves_order_within_each_result(self):
        values = ["apple", "ant", "banana", "apricot", "berry"]
        self.assertEqual(
            partition(lambda value: value.startswith("a"), values),
            (["apple", "ant", "apricot"], ["banana", "berry"]),
        )

    def test_empty_input_returns_empty_lists(self):
        self.assertEqual(partition(bool, []), ([], []))

    def test_all_matching_values(self):
        self.assertEqual(partition(lambda value: value > 0, [1, 2, 3]), ([1, 2, 3], []))

    def test_no_matching_values(self):
        self.assertEqual(partition(lambda value: value > 10, [1, 2, 3]), ([], [1, 2, 3]))


class FlattenOnceTests(unittest.TestCase):
    def test_flattens_one_level_from_lists(self):
        self.assertEqual(flatten_once([[1, 2], [3], [4, 5]]), [1, 2, 3, 4, 5])

    def test_includes_empty_lists_by_ignoring_their_contents(self):
        self.assertEqual(flatten_once([[1], [], [2, 3], []]), [1, 2, 3])

    def test_empty_outer_iterable_returns_empty_list(self):
        self.assertEqual(flatten_once([]), [])

    def test_accepts_generator_of_lists(self):
        values = (item for item in [["a"], ["b", "c"]])
        self.assertEqual(flatten_once(values), ["a", "b", "c"])

    def test_flattens_only_one_level(self):
        self.assertEqual(flatten_once([[[1, 2]], [[3]]]), [[1, 2], [3]])


class CoalesceTests(unittest.TestCase):
    def test_returns_first_non_none_argument(self):
        self.assertEqual(coalesce(None, "fallback", "ignored"), "fallback")

    def test_returns_none_when_all_arguments_are_none(self):
        self.assertIsNone(coalesce(None, None))

    def test_returns_none_with_no_arguments(self):
        self.assertIsNone(coalesce())

    def test_keeps_falsey_zero(self):
        self.assertEqual(coalesce(None, 0, 1), 0)

    def test_keeps_falsey_false_and_empty_string(self):
        self.assertIs(coalesce(None, False, True), False)
        self.assertEqual(coalesce(None, "", "fallback"), "")


class InvertMultimapTests(unittest.TestCase):
    def test_inverts_values_to_lists_of_keys(self):
        self.assertEqual(
            invert_multimap({"a": [1, 2], "b": [2, 3]}),
            {1: ["a"], 2: ["a", "b"], 3: ["b"]},
        )

    def test_preserves_source_key_order(self):
        self.assertEqual(
            invert_multimap({"first": ["x"], "second": ["x"], "third": ["x"]}),
            {"x": ["first", "second", "third"]},
        )

    def test_retains_duplicate_values_for_same_key(self):
        self.assertEqual(invert_multimap({"a": ["x", "x", "y"]}), {"x": ["a", "a"], "y": ["a"]})

    def test_empty_value_lists_contribute_nothing(self):
        self.assertEqual(invert_multimap({"a": [], "b": ["x"]}), {"x": ["b"]})

    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(invert_multimap({}), {})


class GetNestedTests(unittest.TestCase):
    def test_traverses_nested_dict_by_keys(self):
        data = {"user": {"profile": {"name": "Ada"}}}
        self.assertEqual(get_nested(data, ["user", "profile", "name"]), "Ada")

    def test_returns_none_for_absent_key_by_default(self):
        self.assertIsNone(get_nested({"user": {}}, ["user", "profile"]))

    def test_returns_custom_default_for_absent_key(self):
        self.assertEqual(get_nested({"user": {}}, ["user", "profile"], default="missing"), "missing")

    def test_returns_default_when_intermediate_value_is_not_dict(self):
        self.assertEqual(get_nested({"user": {"profile": "Ada"}}, ["user", "profile", "name"], "missing"), "missing")

    def test_empty_keys_returns_input(self):
        data = {"user": {"name": "Ada"}}
        self.assertIs(get_nested(data, []), data)

    def test_stored_none_is_returned_when_key_exists(self):
        self.assertIsNone(get_nested({"user": {"name": None}}, ["user", "name"], default="missing"))


class ParsePositiveIntTests(unittest.TestCase):
    def test_parses_positive_ascii_digit_string(self):
        self.assertEqual(parse_positive_int("123"), 123)

    def test_strips_whitespace_before_parsing(self):
        self.assertEqual(parse_positive_int("  42\n"), 42)

    def test_rejects_zero(self):
        with self.assertRaises(ValueError):
            parse_positive_int("0")

    def test_rejects_signs(self):
        for value in ("+1", "-1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_decimal_points(self):
        with self.assertRaises(ValueError):
            parse_positive_int("1.0")

    def test_rejects_empty_or_non_digit_text(self):
        for value in ("", "   ", "12a"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_positive_int(value)

    def test_rejects_non_ascii_digits(self):
        with self.assertRaises(ValueError):
            parse_positive_int("١٢")


class MergeCountsTests(unittest.TestCase):
    def test_sums_values_for_equal_keys(self):
        self.assertEqual(merge_counts({"a": 2, "b": 1}, {"a": 3, "c": 4}), {"a": 5, "b": 1, "c": 4})

    def test_accepts_any_number_of_dicts(self):
        self.assertEqual(merge_counts({"a": 1}, {"a": 2}, {"a": 3, "b": 4}), {"a": 6, "b": 4})

    def test_no_dicts_returns_empty_dict(self):
        self.assertEqual(merge_counts(), {})

    def test_empty_dicts_contribute_nothing(self):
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
    def test_returns_adjacent_pairs(self):
        self.assertEqual(pairwise([1, 2, 3, 4]), [(1, 2), (2, 3), (3, 4)])

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(pairwise([]), [])

    def test_single_element_input_returns_empty_list(self):
        self.assertEqual(pairwise(["only"]), [])

    def test_two_elements_returns_one_pair(self):
        self.assertEqual(pairwise(["a", "b"]), [("a", "b")])

    def test_accepts_generator_input(self):
        values = (value for value in [1, 2, 3])
        self.assertEqual(pairwise(values), [(1, 2), (2, 3)])

    def test_strings_are_iterated_by_character(self):
        self.assertEqual(pairwise("abc"), [("a", "b"), ("b", "c")])


class StripPrefixTests(unittest.TestCase):
    def test_removes_prefix_when_present(self):
        self.assertEqual(strip_prefix("pre_value", "pre_"), "value")

    def test_leaves_text_unchanged_when_prefix_absent(self):
        self.assertEqual(strip_prefix("value", "pre_"), "value")

    def test_removes_prefix_at_most_once(self):
        self.assertEqual(strip_prefix("ababvalue", "ab"), "abvalue")

    def test_empty_prefix_leaves_input_unchanged(self):
        self.assertEqual(strip_prefix("value", ""), "value")

    def test_prefix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_prefix("value", "value"), "")


class StripSuffixTests(unittest.TestCase):
    def test_removes_suffix_when_present(self):
        self.assertEqual(strip_suffix("value.txt", ".txt"), "value")

    def test_leaves_text_unchanged_when_suffix_absent(self):
        self.assertEqual(strip_suffix("value.txt", ".csv"), "value.txt")

    def test_removes_suffix_at_most_once(self):
        self.assertEqual(strip_suffix("valueabab", "ab"), "valueab")

    def test_empty_suffix_leaves_input_unchanged(self):
        self.assertEqual(strip_suffix("value", ""), "value")

    def test_suffix_equal_to_text_returns_empty_string(self):
        self.assertEqual(strip_suffix("value", "value"), "")


class IndexByTests(unittest.TestCase):
    def test_indexes_list_of_dicts_by_key(self):
        records = [{"id": "a", "name": "Ada"}, {"id": "b", "name": "Bob"}]
        self.assertEqual(index_by(records, "id"), {"a": records[0], "b": records[1]})

    def test_later_duplicates_win(self):
        records = [{"id": "a", "name": "old"}, {"id": "a", "name": "new"}]
        self.assertEqual(index_by(records, "id"), {"a": records[1]})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            index_by([{"id": "a"}, {"name": "missing"}], "id")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(index_by([], "id"), {})

    def test_result_uses_original_record_objects(self):
        record = {"id": "a", "name": "Ada"}
        indexed = index_by([record], "id")
        self.assertIs(indexed["a"], record)


class GroupByTests(unittest.TestCase):
    def test_groups_list_of_dicts_by_key(self):
        records = [
            {"kind": "fruit", "name": "apple"},
            {"kind": "veg", "name": "carrot"},
            {"kind": "fruit", "name": "pear"},
        ]
        self.assertEqual(group_by(records, "kind"), {"fruit": [records[0], records[2]], "veg": [records[1]]})

    def test_preserves_element_order_within_groups(self):
        records = [{"group": "a", "n": 1}, {"group": "a", "n": 2}, {"group": "a", "n": 3}]
        self.assertEqual(group_by(records, "group"), {"a": records})

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            group_by([{"kind": "fruit"}, {"name": "missing"}], "kind")

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(group_by([], "kind"), {})

    def test_result_uses_original_record_objects(self):
        record = {"kind": "fruit", "name": "apple"}
        grouped = group_by([record], "kind")
        self.assertIs(grouped["fruit"][0], record)


class IsAsciiIdentifierTests(unittest.TestCase):
    def test_accepts_ascii_letter_start(self):
        self.assertTrue(is_ascii_identifier("Name_123"))

    def test_accepts_underscore_start(self):
        self.assertTrue(is_ascii_identifier("_private"))

    def test_rejects_empty_string(self):
        self.assertFalse(is_ascii_identifier(""))

    def test_rejects_digit_start(self):
        self.assertFalse(is_ascii_identifier("1name"))

    def test_rejects_punctuation_or_whitespace(self):
        for value in ("name-value", "name value", "name.value"):
            with self.subTest(value=value):
                self.assertFalse(is_ascii_identifier(value))

    def test_rejects_non_ascii_letters(self):
        self.assertFalse(is_ascii_identifier("café"))


class RoundUpMultipleTests(unittest.TestCase):
    def test_zero_rounds_to_zero(self):
        self.assertEqual(round_up_multiple(0, 5), 0)

    def test_exact_multiple_is_unchanged(self):
        self.assertEqual(round_up_multiple(12, 4), 12)

    def test_rounds_up_to_next_multiple(self):
        self.assertEqual(round_up_multiple(13, 4), 16)

    def test_step_larger_than_value_rounds_to_step(self):
        self.assertEqual(round_up_multiple(3, 10), 10)

    def test_rejects_negative_value(self):
        with self.assertRaises(ValueError):
            round_up_multiple(-1, 5)

    def test_rejects_nonpositive_step(self):
        for step in (0, -2):
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    round_up_multiple(5, step)


class RotateTests(unittest.TestCase):
    def test_rotates_list_right_by_n_positions(self):
        self.assertEqual(rotate([1, 2, 3, 4], 1), [4, 1, 2, 3])

    def test_allows_negative_n_for_left_rotation(self):
        self.assertEqual(rotate([1, 2, 3, 4], -1), [2, 3, 4, 1])

    def test_large_n_wraps_by_list_length(self):
        self.assertEqual(rotate([1, 2, 3, 4], 6), [3, 4, 1, 2])

    def test_zero_rotation_returns_equal_new_list(self):
        values = [1, 2, 3]
        rotated = rotate(values, 0)
        self.assertEqual(rotated, values)
        self.assertIsNot(rotated, values)

    def test_empty_list_returns_empty_list(self):
        self.assertEqual(rotate([], 3), [])

    def test_does_not_mutate_input(self):
        values = [1, 2, 3]
        rotate(values, 1)
        self.assertEqual(values, [1, 2, 3])


class CountRunsTests(unittest.TestCase):
    def test_counts_adjacent_equal_values(self):
        self.assertEqual(
            count_runs(["a", "a", "b", "a", "a", "a"]),
            [("a", 2), ("b", 1), ("a", 3)],
        )

    def test_empty_input_returns_empty_list(self):
        self.assertEqual(count_runs([]), [])

    def test_single_value_returns_one_run(self):
        self.assertEqual(count_runs(["x"]), [("x", 1)])

    def test_all_equal_values_form_one_run(self):
        self.assertEqual(count_runs([1, 1, 1]), [(1, 3)])

    def test_no_adjacent_equal_values_have_count_one(self):
        self.assertEqual(count_runs([1, 2, 1]), [(1, 1), (2, 1), (1, 1)])

    def test_accepts_generator_input(self):
        values = (value for value in [1, 1, 2])
        self.assertEqual(count_runs(values), [(1, 2), (2, 1)])


class ParseKeyValueTests(unittest.TestCase):
    def test_splits_at_first_equals_and_strips_parts(self):
        self.assertEqual(parse_key_value(" name = value "), ("name", "value"))

    def test_keeps_later_equals_in_value(self):
        self.assertEqual(parse_key_value("token=a=b=c"), ("token", "a=b=c"))

    def test_allows_empty_value(self):
        self.assertEqual(parse_key_value("name="), ("name", ""))

    def test_strips_empty_value_whitespace(self):
        self.assertEqual(parse_key_value("name=   "), ("name", ""))

    def test_rejects_absent_equals(self):
        with self.assertRaises(ValueError):
            parse_key_value("name value")

    def test_rejects_empty_key(self):
        for text in ("=value", "   = value"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_key_value(text)


class BoundedAppendTests(unittest.TestCase):
    def test_appends_value_when_within_limit(self):
        self.assertEqual(bounded_append([1, 2], 3, 5), [1, 2, 3])

    def test_keeps_last_limit_elements_after_append(self):
        self.assertEqual(bounded_append([1, 2, 3], 4, 2), [3, 4])

    def test_limit_one_returns_only_appended_value(self):
        self.assertEqual(bounded_append(["old"], "new", 1), ["new"])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(bounded_append([1, 2], 3, 0), [])

    def test_negative_limit_raises_value_error(self):
        with self.assertRaises(ValueError):
            bounded_append([1, 2], 3, -1)

    def test_returns_new_list_without_mutating_input(self):
        values = [1, 2]
        result = bounded_append(values, 3, 3)
        self.assertEqual(result, [1, 2, 3])
        self.assertEqual(values, [1, 2])
        self.assertIsNot(result, values)
