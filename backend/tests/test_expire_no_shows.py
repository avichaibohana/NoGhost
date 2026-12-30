import os, sys, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import expire_no_show_bookings

class Resp:
    def __init__(self, data): self.data = data
class Query:
    def __init__(self, table, store): self.table, self.store, self.updates = table, store, None
    def select(self, *a): return self
    def eq(self, *a): return self
    def is_(self, *a): return self
    def lte(self, *a): return self
    def update(self, values): self.updates = values; return self
    def execute(self):
        if self.updates is not None:
            self.store.setdefault(self.table, []).append(self.updates)
            return Resp([])
        return Resp(self.store.get("rows", []))
class Fake:
    def __init__(self, rows): self.store = {"rows": rows}
    def table(self, name): return Query(name, self.store)

class TestExpire(unittest.TestCase):
    def test_expires_old_and_releases_room(self):
        now = datetime(2027,1,5,10,0,tzinfo=timezone.utc)
        old = (now - timedelta(minutes=11)).isoformat()
        fake = Fake([{"id":"b1","room_id":"r1","starts_at":old,"status":"active","checked_in_at":None}])
        self.assertEqual(expire_no_show_bookings(fake, now=now), ["b1"])
        self.assertEqual(fake.store["bookings"], [{"status":"expired_no_show"}])
        self.assertEqual(fake.store["rooms"], [{"status":"available"}])
    def test_keeps_recent(self):
        now = datetime(2027,1,5,10,0,tzinfo=timezone.utc)
        recent = (now - timedelta(minutes=5)).isoformat()
        fake = Fake([{"id":"b2","room_id":"r2","starts_at":recent,"status":"active","checked_in_at":None}])
        self.assertEqual(expire_no_show_bookings(fake, now=now), [])
if __name__ == "__main__": unittest.main()
