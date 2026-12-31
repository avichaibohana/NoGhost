import unittest
from active_booking import EMPTY_MESSAGE, booking_lines, booking_view, extract_booking

BOOKING = {"id": "b1", "room_name": "חדר למידה א", "status": "active",
           "starts_at": "2027-01-05T10:00:00+00:00",
           "ends_at": "2027-01-05T12:00:00+00:00"}

class TestActiveBooking(unittest.TestCase):
    def test_extracts_pr17_envelope(self):
        self.assertEqual(extract_booking({"booking": BOOKING}), BOOKING)
        self.assertIsNone(extract_booking({"booking": None}))
        self.assertIsNone(extract_booking({}))

    def test_view_fields(self):
        view = booking_view({"booking": BOOKING})
        self.assertEqual(view["room_name"], "חדר למידה א")
        self.assertEqual(view["date"], "05/01/2027")
        self.assertEqual(view["start_time"], "10:00")
        self.assertEqual(view["end_time"], "12:00")
        self.assertEqual(view["status_label"], "פעילה")

    def test_room_number_fallback_and_status_label(self):
        b = dict(BOOKING, room_name=None, room_number="101", status="checked_in")
        view = booking_view(b)
        self.assertEqual(view["room_name"], "חדר 101")
        self.assertEqual(view["status_label"], "אושרה הגעה")

    def test_empty_state_message(self):
        self.assertEqual(booking_lines({"booking": None}), [EMPTY_MESSAGE])
        self.assertEqual(len(booking_lines(BOOKING)), 4)

if __name__ == "__main__":
    unittest.main()
