"""Tests for duplicate-booking prevention (AB#78, tasks 137/138).

Offline: the Supabase client is a fake that answers the conflict query
with canned rows and records inserts, so the server-side rule "one user,
one active booking at a time" is verified without network access.
"""
import pathlib
import sys
import unittest
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import main  # noqa: E402
from fastapi import HTTPException  # noqa: E402

START = datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc)
END = datetime(2027, 1, 5, 11, 0, tzinfo=timezone.utc)


class FakeQuery:
    def __init__(self, fake, table_name):
        self.fake = fake
        self.table_name = table_name
        self.filters = {}
        self.inserted = None

    def select(self, columns):
        return self

    def eq(self, column, value):
        self.filters[column] = value
        return self

    def in_(self, column, values):
        self.filters[column] = values
        return self

    def lt(self, column, value):
        self.filters[f"{column}__lt"] = value
        return self

    def gt(self, column, value):
        self.filters[f"{column}__gt"] = value
        return self

    def insert(self, record):
        self.inserted = record
        return self

    def execute(self):
        if self.inserted is not None:
            if self.fake.insert_error:
                raise self.fake.insert_error
            self.fake.inserted.append(self.inserted)
            return mock.Mock(data=[{"id": "new-booking", **self.inserted}])
        self.fake.conflict_filters = self.filters
        return mock.Mock(data=self.fake.conflict_rows)


class FakeSupabase:
    def __init__(self, conflict_rows=None, insert_error=None):
        self.conflict_rows = conflict_rows or []
        self.insert_error = insert_error
        self.inserted = []
        self.conflict_filters = None

    def table(self, name):
        return FakeQuery(self, name)


def payload(**overrides):
    data = {
        "user_id": "user-1",
        "room_id": "room-2",
        "starts_at": START,
        "ends_at": END,
    }
    data.update(overrides)
    return main.BookingCreate(**data)


class DuplicatePreventionTests(unittest.TestCase):
    def run_create(self, fake, **overrides):
        with mock.patch.object(
            main, "get_supabase_client_or_none", return_value=fake
        ):
            return main.create_booking(payload(**overrides))

    def test_second_room_same_time_is_blocked(self):
        """AB#137: active booking exists -> 409, nothing inserted."""
        fake = FakeSupabase(
            conflict_rows=[{"id": "b1", "room_id": "room-1", "status": "active"}]
        )
        with self.assertRaises(HTTPException) as ctx:
            self.run_create(fake)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("הזמנה פעילה", ctx.exception.detail)
        self.assertEqual(fake.inserted, [])
        # The check is scoped to this user, active statuses, overlap window.
        self.assertEqual(fake.conflict_filters["user_id"], "user-1")
        self.assertEqual(
            fake.conflict_filters["status"], ["active", "checked_in"]
        )
        self.assertEqual(fake.conflict_filters["starts_at__lt"], END.isoformat())
        self.assertEqual(fake.conflict_filters["ends_at__gt"], START.isoformat())

    def test_no_conflict_creates_booking(self):
        fake = FakeSupabase(conflict_rows=[])
        result = self.run_create(fake)
        self.assertEqual(result["booking"]["id"], "new-booking")
        self.assertEqual(fake.inserted[0]["status"], "active")
        self.assertEqual(fake.inserted[0]["room_id"], "room-2")

    def test_same_room_overlap_from_db_is_409(self):
        """AB#138: DB exclusion constraint rejection surfaces as 409."""
        fake = FakeSupabase(
            insert_error=Exception(
                'violates exclusion constraint "bookings_no_overlap"'
            )
        )
        with self.assertRaises(HTTPException) as ctx:
            self.run_create(fake)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("החדר כבר מוזמן", ctx.exception.detail)

    def test_end_before_start_is_422(self):
        fake = FakeSupabase()
        with self.assertRaises(HTTPException) as ctx:
            self.run_create(fake, ends_at=START)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertEqual(fake.inserted, [])

    def test_unconfigured_supabase_is_503(self):
        with mock.patch.object(
            main, "get_supabase_client_or_none", return_value=None
        ):
            with self.assertRaises(HTTPException) as ctx:
                main.create_booking(payload())
        self.assertEqual(ctx.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
