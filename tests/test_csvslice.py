import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.csvslice import (
    SliceError,
    matches,
    parse_columns,
    parse_predicate,
    project,
    render_csv,
    render_json,
    select,
)

HEADER = ["id", "name", "status"]
ROWS = [
    {"id": "1", "name": "alpha", "status": "active"},
    {"id": "2", "name": "beta", "status": "paused"},
    {"id": "3", "name": "gamma", "status": "active"},
]


class ParsePredicateTest(unittest.TestCase):
    def test_splits_column_and_value(self):
        self.assertEqual(parse_predicate("status=active"), ("status", "active"))

    def test_keeps_equals_signs_in_value(self):
        self.assertEqual(parse_predicate("note=a=b"), ("note", "a=b"))

    def test_empty_value_is_allowed(self):
        self.assertEqual(parse_predicate("note="), ("note", ""))

    def test_missing_separator_raises(self):
        with self.assertRaises(SliceError):
            parse_predicate("status")

    def test_empty_column_raises(self):
        with self.assertRaises(SliceError):
            parse_predicate("=active")


class ParseColumnsTest(unittest.TestCase):
    def test_none_stays_none(self):
        self.assertIsNone(parse_columns(None))

    def test_strips_spaces(self):
        self.assertEqual(parse_columns(" id , name "), ["id", "name"])

    def test_duplicates_raise(self):
        with self.assertRaises(SliceError):
            parse_columns("id,id")

    def test_blank_list_raises(self):
        with self.assertRaises(SliceError):
            parse_columns(" , ")


class MatchesTest(unittest.TestCase):
    def test_no_predicates_matches_everything(self):
        self.assertTrue(matches(ROWS[0], []))

    def test_all_predicates_must_hold(self):
        self.assertTrue(matches(ROWS[0], [("status", "active"), ("id", "1")]))
        self.assertFalse(matches(ROWS[0], [("status", "active"), ("id", "2")]))


class SelectTest(unittest.TestCase):
    def test_projects_in_requested_order(self):
        result = select(HEADER, ROWS, [("status", "active")], ["name", "id"])
        self.assertEqual(
            result,
            [{"name": "alpha", "id": "1"}, {"name": "gamma", "id": "3"}],
        )

    def test_defaults_to_full_header(self):
        result = select(HEADER, ROWS, [], None)
        self.assertEqual(list(result[0]), HEADER)

    def test_limit_stops_early(self):
        result = select(HEADER, ROWS, [], ["id"], limit=2)
        self.assertEqual([row["id"] for row in result], ["1", "2"])

    def test_missing_cells_become_empty(self):
        self.assertEqual(
            project({"id": "9"}, ["id", "name"], HEADER),
            {"id": "9", "name": ""},
        )


class RenderTest(unittest.TestCase):
    def test_csv_header_written_without_rows(self):
        self.assertEqual(render_csv([], ["id"], HEADER), "id\n")

    def test_json_is_a_list_of_objects(self):
        self.assertEqual(
            render_json([{"id": "1"}]),
            '[\n  {\n    "id": "1"\n  }\n]\n',
        )


if __name__ == "__main__":
    unittest.main()
