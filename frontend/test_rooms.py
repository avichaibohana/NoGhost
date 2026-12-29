"""Unit tests for the room status logic (AB#128 / AB#130 checks).

Run from the frontend folder:  python -m unittest test_rooms -v
"""

import unittest

from rooms import (
    SAMPLE_ROOMS,
    count_available,
    extract_rooms,
    normalize_status,
    room_details,
    room_title,
)


class StatusMappingTests(unittest.TestCase):
    def test_available_can_be_booked(self):
        style = normalize_status("available")
        self.assertEqual(style["label"], "פנוי")
        self.assertTrue(style["can_book"])

    def test_table_statuses_are_not_bookable(self):
        for status in ("occupied", "cleaning", "maintenance", "out_of_service"):
            self.assertFalse(normalize_status(status)["can_book"], status)

    def test_acceptance_criteria_aliases(self):
        self.assertEqual(normalize_status("reserved")["label"], "משוריין")
        self.assertEqual(normalize_status("lecture")["label"], "תפוס בהרצאה")
        self.assertEqual(normalize_status("disabled")["label"], "מושבת")

    def test_inactive_room_is_out_of_service(self):
        style = normalize_status("available", is_active=False)
        self.assertEqual(style["label"], "מושבת")
        self.assertFalse(style["can_book"])

    def test_unknown_and_missing_status(self):
        self.assertEqual(normalize_status("???")["label"], "לא ידוע")
        self.assertFalse(normalize_status(None)["can_book"])
        self.assertFalse(normalize_status("")["can_book"])

    def test_status_is_case_and_space_insensitive(self):
        self.assertTrue(normalize_status(" Available ")["can_book"])


class RoomDataTests(unittest.TestCase):
    def test_extract_rooms_from_list_and_envelope(self):
        rooms = [{"room_number": "101"}]
        self.assertEqual(extract_rooms(rooms), rooms)
        self.assertEqual(extract_rooms({"rooms": rooms}), rooms)
        self.assertEqual(extract_rooms({"nope": 1}), [])
        self.assertEqual(extract_rooms("junk"), [])

    def test_title_and_details(self):
        room = {"room_number": "101", "name": "חדר למידה",
                "building": "בניין ראשי", "floor": 1, "capacity": 6}
        self.assertEqual(room_title(room), "חדר 101 · חדר למידה")
        self.assertEqual(room_details(room), "בניין ראשי · קומה 1 · עד 6 אנשים")
        self.assertEqual(room_title({}), "חדר ללא מספר")
        self.assertEqual(room_details({}), "")

    def test_sample_rooms_cover_every_status(self):
        labels = {
            normalize_status(room["status"], room["is_active"])["label"]
            for room in SAMPLE_ROOMS
        }
        self.assertTrue(
            {"פנוי", "משוריין", "תפוס בהרצאה", "מושבת"}.issubset(labels)
        )
        self.assertEqual(count_available(SAMPLE_ROOMS), 1)


if __name__ == "__main__":
    unittest.main()
