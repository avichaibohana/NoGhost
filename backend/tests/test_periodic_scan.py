import os, sys, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from no_show import run_periodic_scan, scan_no_shows
from tests.test_no_show_query import Fake

NOW = datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc)

def row(id_, minutes_ago, **kw):
    r = {"id": id_, "status": "active", "checked_in_at": None,
         "starts_at": (NOW - timedelta(minutes=minutes_ago)).isoformat()}
    r.update(kw); return r

class TestScan(unittest.TestCase):
    def test_scan_expires_only_overdue(self):
        fake = Fake([row("old", 20), row("new", 3),
                     row("in", 20, checked_in_at=NOW.isoformat()),
                     row("cx", 20, status="cancelled")])
        calls = []
        summary = scan_no_shows(fake, now=NOW,
                                expire=lambda s, now=None: calls.append(1) or ["old"])
        self.assertEqual(summary["scanned"], 2)
        self.assertEqual(summary["overdue_booking_ids"], ["old"])
        self.assertEqual(summary["expired_booking_ids"], ["old"])
        self.assertEqual(len(calls), 1)

    def test_scan_without_overdue_skips_expire(self):
        fake = Fake([row("new", 3)])
        summary = scan_no_shows(fake, now=NOW,
                                expire=lambda s, now=None: self.fail("expire called"))
        self.assertEqual(summary["expired_booking_ids"], [])

    def test_periodic_scan_runs_bounded_iterations(self):
        fake = Fake([row("new", 3)])
        sleeps = []
        summaries = run_periodic_scan(fake, interval_seconds=30, iterations=3,
                                      expire=lambda s, now=None: [],
                                      sleep=sleeps.append)
        self.assertEqual(len(summaries), 3)
        self.assertEqual(sleeps, [30, 30])

if __name__ == "__main__":
    unittest.main()
