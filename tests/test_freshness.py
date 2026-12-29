import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from datasentry.freshness import check_freshness


class TestFreshness(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "data.csv"
        self.now = datetime(
            2026, 1, 2, 12, tzinfo=timezone.utc
        )

    def check(self, contents, hours=2):
        self.path.write_text(contents, encoding="utf-8")
        return check_freshness(
            self.path, "updated_at", hours, now=self.now
        )

    def test_latest_timestamp_and_boundary(self):
        result = self.check(
            "id,updated_at\n"
            "1,2026-01-02T09:00:00Z\n"
            "2,2026-01-02T11:00:00+01:00\n"
        )
        self.assertEqual(result["status"], "fresh")
        self.assertEqual(result["age_hours"], 2)
        self.assertEqual(
            result["latest_timestamp"],
            "2026-01-02T10:00:00+00:00",
        )

    def test_stale(self):
        result = self.check(
            "updated_at\n2026-01-02T09:59:59Z\n"
        )
        self.assertEqual(result["status"], "stale")

    def test_missing_and_invalid(self):
        result = self.check(
            "id,updated_at\n"
            "1,\n"
            "2,invalid\n"
            "3,2026-01-02T11:00:00\n"
        )
        self.assertEqual(result["status"], "fresh")
        self.assertEqual(result["valid_count"], 1)
        self.assertEqual(result["missing_count"], 1)
        self.assertEqual(result["invalid_count"], 1)

    def test_no_valid_timestamps(self):
        for contents in (
            "updated_at\n",
            "id,updated_at\n1,invalid\n2,\n",
        ):
            with self.subTest(contents=contents):
                result = self.check(contents)
                self.assertEqual(result["status"], "unknown")
                self.assertIsNone(result["age_hours"])

    def test_future_timestamp(self):
        result = self.check(
            "updated_at\n2026-01-02T13:00:00Z\n"
        )
        self.assertEqual(
            result["status"], "future_timestamp"
        )

    def test_invalid_inputs(self):
        for contents in (
            "id\n1\n",
            "updated_at,updated_at\n",
            "updated_at\n1,2\n",
        ):
            with self.subTest(contents=contents):
                with self.assertRaises(ValueError):
                    self.check(contents)

        for hours in (-1, float("nan"), float("inf")):
            with self.subTest(hours=hours):
                with self.assertRaises(ValueError):
                    self.check("updated_at\n", hours)


if __name__ == "__main__":
    unittest.main()
