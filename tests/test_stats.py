import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_stats as app


class StatsTests(unittest.TestCase):
    def test_placeholder(self):
        svg = app.render()
        ET.fromstring(svg)
        self.assertIn("WAITING FOR FIRST WORKFLOW RUN", svg)
        self.assertNotIn("2026-", svg)

    def test_full_calendar(self):
        start = dt.date(2025, 1, 5)
        weeks = [{"contributionDays": [
            {"date": (start + dt.timedelta(days=w*7+d)).isoformat(),
             "contributionLevel": list(app.LEVELS)[(w+d)%5]}
            for d in range(7)]} for w in range(53)]
        data = dict(repos=15, stars=1234, followers=20, contributions=987,
                    weeks=weeks, updated="2026-01-05")
        svg = app.render(data)
        root = ET.fromstring(svg)
        self.assertIn("1,234", svg)
        self.assertIn("UPDATED 2026-01-05 UTC", svg)
        self.assertNotIn("WAITING", svg)
        cells = [r for r in root.iter("{http://www.w3.org/2000/svg}rect")
                 if r.get("width") == "11" and r.get("height") == "11"]
        self.assertEqual(len(cells), 53*7)
        self.assertTrue(all(int(c.get("x"))+11 < 900 for c in cells))

    @patch.object(app, "api")
    def test_pagination_and_filter(self, api):
        public = {"private": False, "fork": False, "stargazers_count": 2}
        fork = {"private": False, "fork": True, "stargazers_count": 100}
        private = {"private": True, "fork": False, "stargazers_count": 100}
        api.side_effect = [
            {"followers": 4}, [public]*100, [public, fork, private],
            {"data": {"user": {"contributionsCollection": {"contributionCalendar":
                {"totalContributions": 3, "weeks": []}}}}}]
        result = app.fetch("SharpNetOps", "dummy")
        self.assertEqual((result["repos"], result["stars"], result["followers"]), (101, 202, 4))
        self.assertEqual(api.call_count, 4)

    @patch.object(app, "api")
    def test_graphql_error(self, api):
        api.side_effect = [{"followers": 0}, [], {"errors": [{"message": "mock failure"}]}]
        with self.assertRaises(RuntimeError):
            app.fetch("SharpNetOps", "dummy")


if __name__ == "__main__":
    unittest.main()
