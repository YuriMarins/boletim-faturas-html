from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ar_digest.dates import WeekWindow, weekly_window  # noqa: E402


class WeeklyWindowTests(unittest.TestCase):
    def test_previous_monday_week_is_inclusive(self):
        result = weekly_window(date(2026, 8, 5), week_offset=-1)
        self.assertEqual(result, WeekWindow(date(2026, 7, 27), date(2026, 8, 2)))
        self.assertTrue(result.contains(date(2026, 8, 2)))

    def test_sunday_week_start(self):
        result = weekly_window(date(2026, 8, 5), week_offset=0, week_starts_on=6)
        self.assertEqual(result.start, date(2026, 8, 2))
        self.assertEqual(result.end, date(2026, 8, 8))

    def test_window_must_have_seven_days(self):
        with self.assertRaises(ValueError):
            WeekWindow(date(2026, 8, 1), date(2026, 8, 1))


if __name__ == "__main__":
    unittest.main()

