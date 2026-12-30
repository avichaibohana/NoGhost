"""AB#134: boundary unit tests for the 10-minute check-in window."""
import os, sys, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from no_show import is_overdue_no_show

NOW = datetime(2027, 1, 5, 10, 0, 0, tzinfo=timezone.utc)

def at(delta, **kw):
    b = {"id": "b", "status": "active", "checked_in_at": None,
         "starts_at": (NOW - delta).isoformat()}
    b.update(kw); return b

class TestBoundaries(unittest.TestCase):
    def test_just_under_ten_minutes_stays_active(self):
        self.assertFalse(is_overdue_no_show(at(timedelta(minutes=9, seconds=59)), now=NOW))
    def test_exactly_ten_minutes_is_overdue(self):
        # Matches AB#135 cutoff: starts_at <= now - 10 minutes.
        self.assertTrue(is_overdue_no_show(at(timedelta(minutes=10)), now=NOW))
    def test_just_over_ten_minutes_is_overdue(self):
        self.assertTrue(is_overdue_no_show(at(timedelta(minutes=10, seconds=1)), now=NOW))
    def test_future_booking_not_overdue(self):
        self.assertFalse(is_overdue_no_show(at(timedelta(minutes=-30)), now=NOW))
    def test_starting_now_not_overdue(self):
        self.assertFalse(is_overdue_no_show(at(timedelta(0)), now=NOW))
    def test_z_suffix_and_naive_datetimes(self):
        z = at(timedelta(minutes=11))
        z["starts_at"] = z["starts_at"].replace("+00:00", "Z")
        self.assertTrue(is_overdue_no_show(z, now=NOW))
        naive = at(timedelta(minutes=11))
        naive["starts_at"] = naive["starts_at"].replace("+00:00", "")
        self.assertTrue(is_overdue_no_show(naive, now=NOW.replace(tzinfo=None)))
    def test_checked_in_at_boundary_not_overdue(self):
        b = at(timedelta(minutes=10), checked_in_at=NOW.isoformat())
        self.assertFalse(is_overdue_no_show(b, now=NOW))

if __name__ == "__main__":
    unittest.main()
