import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main


class Resp:
    def __init__(self, data): self.data = data


class Query:
    def __init__(self, rows): self.rows, self.filters = rows, []
    def select(self, *a): return self
    def eq(self, f, v): self.filters.append(("eq", f, v)); return self
    def in_(self, f, vs): self.filters.append(("in", f, vs)); return self
    def order(self, *a): return self
    def limit(self, *a): return self
    def execute(self):
        rows = self.rows
        for kind, f, v in self.filters:
            rows = [r for r in rows if (r.get(f) == v if kind == "eq" else r.get(f) in v)]
        return Resp(rows)


class Fake:
    def __init__(self, bookings, rooms):
        self.data = {"bookings": bookings, "rooms": rooms}
    def table(self, name): return Query(self.data[name])


BOOKING = {"id": "b1", "user_id": "u1", "room_id": "r1", "status": "active",
           "starts_at": "2027-01-05T10:00:00+00:00",
           "ends_at": "2027-01-05T12:00:00+00:00", "checked_in_at": None}
ROOM = {"id": "r1", "room_number": "101", "name": "חדר למידה א"}


class TestActiveBooking(unittest.TestCase):
    def test_returns_booking_with_room_name(self):
        result = main.fetch_active_booking(Fake([BOOKING], [ROOM]), "u1")
        self.assertEqual(result["id"], "b1")
        self.assertEqual(result["room_name"], "חדר למידה א")
        self.assertEqual(result["room_number"], "101")

    def test_none_when_no_active_booking(self):
        done = dict(BOOKING, status="completed")
        self.assertIsNone(main.fetch_active_booking(Fake([done], [ROOM]), "u1"))
        self.assertIsNone(main.fetch_active_booking(Fake([BOOKING], [ROOM]), "other"))

    def test_endpoint_envelope_and_503(self):
        original = main.get_supabase_client_or_none
        try:
            main.get_supabase_client_or_none = lambda: Fake([BOOKING], [ROOM])
            self.assertEqual(main.active_booking("u1")["booking"]["id"], "b1")
            main.get_supabase_client_or_none = lambda: None
            with self.assertRaises(main.HTTPException) as ctx:
                main.active_booking("u1")
            self.assertEqual(ctx.exception.status_code, 503)
        finally:
            main.get_supabase_client_or_none = original


if __name__ == "__main__":
    unittest.main()
