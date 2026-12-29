"""Tests for GET /rooms without network access.

The Supabase client is replaced with a fake that records the query and
returns canned rows, so the endpoint shape the frontend expects
({"rooms": [...]}) is verified offline.
"""
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import main  # noqa: E402
from fastapi import HTTPException  # noqa: E402


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
        self.selected = None
        self.ordered_by = None

    def select(self, columns):
        self.selected = columns
        return self

    def order(self, column):
        self.ordered_by = column
        return self

    def execute(self):
        return mock.Mock(data=self.rows)


class FakeSupabase:
    def __init__(self, rows):
        self.query = FakeQuery(rows)
        self.table_name = None

    def table(self, name):
        self.table_name = name
        return self.query


class ListRoomsTest(unittest.TestCase):
    def test_returns_rooms_envelope_ordered_by_room_number(self):
        rows = [
            {"room_number": "101", "status": "available", "is_active": True},
            {"room_number": "102", "status": "occupied", "is_active": True},
        ]
        fake = FakeSupabase(rows)
        with mock.patch.object(
            main, "get_supabase_client_or_none", return_value=fake
        ):
            result = main.list_rooms()
        self.assertEqual(result, {"rooms": rows})
        self.assertEqual(fake.table_name, "rooms")
        self.assertEqual(fake.query.ordered_by, "room_number")
        for field in ("room_number", "capacity", "status", "is_active"):
            self.assertIn(field, fake.query.selected)

    def test_unconfigured_supabase_returns_503(self):
        with mock.patch.object(
            main, "get_supabase_client_or_none", return_value=None
        ):
            with self.assertRaises(HTTPException) as ctx:
                main.list_rooms()
        self.assertEqual(ctx.exception.status_code, 503)

    def test_query_failure_returns_502(self):
        fake = FakeSupabase([])
        fake.query.execute = mock.Mock(side_effect=RuntimeError("boom"))
        with mock.patch.object(
            main, "get_supabase_client_or_none", return_value=fake
        ):
            with self.assertRaises(HTTPException) as ctx:
                main.list_rooms()
        self.assertEqual(ctx.exception.status_code, 502)


if __name__ == "__main__":
    unittest.main()
