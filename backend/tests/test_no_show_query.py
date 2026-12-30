import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from no_show import fetch_active_bookings_without_checkin


class Resp:
    def __init__(self, data): self.data = data


class Query:
    """Fake Supabase query that actually applies the recorded filters."""

    def __init__(self, rows):
        self.rows = rows
        self.filters = []
        self.order_by = None

    def select(self, *a): return self
    def eq(self, field, value):
        self.filters.append(("eq", field, value)); return self
    def is_(self, field, value):
        self.filters.append(("is", field, value)); return self
    def order(self, field):
        self.order_by = field; return self

    def execute(self):
        rows = self.rows
        for kind, field, value in self.filters:
            if kind == "eq":
                rows = [r for r in rows if r.get(field) == value]
            elif value == "null":
                rows = [r for r in rows if r.get(field) is None]
        if self.order_by:
            rows = sorted(rows, key=lambda r: r[self.order_by])
        return Resp(rows)


class Fake:
    def __init__(self, rows): self.query = Query(rows)
    def table(self, name):
        assert name == "bookings"
        return self.query


ROWS = [
    {"id": "b2", "status": "active", "checked_in_at": None,
     "starts_at": "2027-01-05T10:00:00+00:00"},
    {"id": "b1", "status": "active", "checked_in_at": None,
     "starts_at": "2027-01-05T09:00:00+00:00"},
    {"id": "b3", "status": "checked_in",
     "checked_in_at": "2027-01-05T09:05:00+00:00",
     "starts_at": "2027-01-05T09:00:00+00:00"},
    {"id": "b4", "status": "active",
     "checked_in_at": "2027-01-05T09:05:00+00:00",
     "starts_at": "2027-01-05T09:00:00+00:00"},
    {"id": "b5", "status": "cancelled", "checked_in_at": None,
     "starts_at": "2027-01-05T09:00:00+00:00"},
    {"id": "b6", "status": "completed", "checked_in_at": None,
     "starts_at": "2027-01-05T09:00:00+00:00"},
    {"id": "b7", "status": "expired_no_show", "checked_in_at": None,
     "starts_at": "2027-01-05T09:00:00+00:00"},
]


class TestNoShowQuery(unittest.TestCase):
    def test_only_active_without_checkin_oldest_first(self):
        result = fetch_active_bookings_without_checkin(Fake(ROWS))
        self.assertEqual([r["id"] for r in result], ["b1", "b2"])

    def test_empty_table_returns_empty_list(self):
        self.assertEqual(fetch_active_bookings_without_checkin(Fake([])), [])


if __name__ == "__main__":
    unittest.main()
