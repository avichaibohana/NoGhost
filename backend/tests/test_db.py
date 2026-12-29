"""Unit tests for the Supabase connection settings (AB#119).

These tests never touch the network: they only check how SUPABASE_URL and
SUPABASE_KEY are read and validated. Run from the backend directory:

    python -m unittest discover -s tests
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import db  # noqa: E402


class SupabaseSettingsTests(unittest.TestCase):
    def test_missing_variables_are_not_configured(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(db.is_supabase_configured())
            with self.assertRaises(db.SupabaseConfigError):
                db.get_supabase_settings()
            self.assertIsNone(db.get_supabase_client_or_none())

    def test_placeholder_values_are_not_configured(self):
        env = {
            "SUPABASE_URL": "https://your-project-ref.supabase.co",
            "SUPABASE_KEY": "your-supabase-anon-key",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(db.is_supabase_configured())

    def test_non_https_url_is_rejected(self):
        env = {
            "SUPABASE_URL": "http://example.supabase.co",
            "SUPABASE_KEY": "test-key",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertFalse(db.is_supabase_configured())
            with self.assertRaises(db.SupabaseConfigError):
                db.get_supabase_settings()

    def test_valid_settings_are_returned(self):
        env = {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_KEY": "test-key",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertTrue(db.is_supabase_configured())
            self.assertEqual(
                db.get_supabase_settings(),
                ("https://example.supabase.co", "test-key"),
            )

    def test_error_message_never_contains_the_key(self):
        env = {"SUPABASE_URL": "not-a-url", "SUPABASE_KEY": "super-secret-value"}
        with mock.patch.dict(os.environ, env, clear=True):
            with self.assertRaises(db.SupabaseConfigError) as ctx:
                db.get_supabase_settings()
            self.assertNotIn("super-secret-value", str(ctx.exception))


class _FakeQuery:
    def __init__(self, rows):
        self._rows = rows

    def select(self, *_args, **_kwargs):
        return self

    def limit(self, *_args, **_kwargs):
        return self

    def execute(self):
        return mock.Mock(data=self._rows)


class _FakeClient:
    def __init__(self, rows):
        self._rows = rows
        self.requested_table = None

    def table(self, name):
        self.requested_table = name
        return _FakeQuery(self._rows)


class DatabaseCheckTests(unittest.TestCase):
    def test_check_query_returns_status_without_row_data(self):
        client = _FakeClient(rows=[{"id": 1, "requester_name": "test"}])
        result = db.check_database_connection(client=client, table="visits")
        self.assertEqual(client.requested_table, "visits")
        self.assertEqual(
            result,
            {
                "status": "ok",
                "database": "supabase",
                "table": "visits",
                "rows_returned": 1,
            },
        )

    def test_check_query_on_empty_table_is_ok(self):
        result = db.check_database_connection(client=_FakeClient(rows=[]))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["rows_returned"], 0)

    def test_check_table_can_come_from_environment(self):
        client = _FakeClient(rows=[])
        with mock.patch.dict(
            os.environ, {"SUPABASE_CHECK_TABLE": "users"}, clear=True
        ):
            result = db.check_database_connection(client=client)
        self.assertEqual(result["table"], "users")


if __name__ == "__main__":
    unittest.main()
