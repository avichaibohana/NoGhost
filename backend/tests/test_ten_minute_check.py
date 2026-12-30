import os, sys, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from no_show import find_overdue_no_shows, is_overdue_no_show

NOW = datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc)

def booking(minutes_ago, **kw):
    b = {"id": "b", "status": "active", "checked_in_at": None,
         "starts_at": (NOW - timedelta(minutes=minutes_ago)).isoformat()}
    b.update(kw); return b

class TestTenMinuteCheck(unittest.TestCase):
    def test_over_limit_marked_for_cancellation(self):
        self.assertTrue(is_overdue_no_show(booking(11), now=NOW))
    def test_under_limit_stays_active(self):
        self.assertFalse(is_overdue_no_show(booking(9), now=NOW))
    def test_checked_in_never_overdue(self):
        self.assertFalse(is_overdue_no_show(
            booking(30, checked_in_at=NOW.isoformat()), now=NOW))
    def test_non_active_never_overdue(self):
        for status in ("checked_in", "cancelled", "completed", "expired_no_show"):
            self.assertFalse(is_overdue_no_show(booking(30, status=status), now=NOW))
    def test_find_filters_list(self):
        rows = [booking(20), booking(2)]
        self.assertEqual(len(find_overdue_no_shows(rows, now=NOW)), 1)

if __name__ == "__main__":
    unittest.main()
