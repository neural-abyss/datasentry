import tempfile
import unittest
from pathlib import Path
from datasentry.profile import profile_csv


class ProfileTests(unittest.TestCase):
    def profile(self, content):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.csv"
            path.write_text(content, encoding="utf-8")
            return profile_csv(path)

    def test_missing_values(self):
        self.assertEqual({k:v for k,v in self.profile("id,name\n1,Ada\n2,\n").items() if k != "column_profiles"}, {
            "row_count": 2, "columns": ["id", "name"],
            "null_counts": {"id": 0, "name": 1}})

    def test_empty_dataset(self):
        self.assertEqual(self.profile("id\n")["row_count"], 0)

    def test_ragged_row(self):
        with self.assertRaises(ValueError):
            self.profile("id,name\n1\n")

    def test_duplicate_header(self):
        with self.assertRaises(ValueError):
            self.profile("id,id\n1,2\n")
