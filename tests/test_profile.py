# SPDX-License-Identifier: GPL-3.0-only
import json
import unittest
from pathlib import Path


class BaselineProfileTest(unittest.TestCase):
    def test_baseline(self):
        p = json.loads((Path(__file__).resolve().parents[1] / "vehicle_profiles/kangoo-ze-upstream.json").read_text())
        self.assertEqual(set(p), {"car_model", "init", "pids"})
        self.assertEqual(p["init"], "ATSP6;")
        self.assertEqual(len(p["pids"]), 10)
        names = set()
        requests = set()
        for row in p["pids"]:
            self.assertEqual(set(row), {"pid", "parameters"})
            self.assertRegex(row["pid"], r"\A22[0-9A-F]{4}\Z")
            self.assertNotIn(row["pid"], requests)
            requests.add(row["pid"])
            self.assertTrue(row["parameters"])
            for name, expr in row["parameters"].items():
                self.assertNotIn(name, names)
                self.assertTrue(expr)
                names.add(name)
        self.assertTrue({"SOC", "SOH", "HV_V", "HV_A", "BATT_TEMP"} <= names)


if __name__ == "__main__":
    unittest.main()
