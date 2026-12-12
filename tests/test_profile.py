# SPDX-License-Identifier: GPL-3.0-only
import json
import re
import unittest
from pathlib import Path

class BaselineProfileTest(unittest.TestCase):
    def test_baseline(self):
        p = json.loads((Path(__file__).resolve().parents[1] / "vehicle_profiles/kangoo-ze-upstream.json").read_text())
        self.assertEqual(p["init"], "ATSP6;")
        self.assertEqual(len(p["pids"]), 10)
        names = set()
        for row in p["pids"]:
            self.assertRegex(row["pid"], r"^22[0-9A-F]{4}$")
            for name, expr in row["parameters"].items():
                self.assertNotIn(name, names)
                self.assertTrue(expr)
                names.add(name)
        self.assertTrue({"SOC", "SOH", "HV_V", "HV_A", "BATT_TEMP"} <= names)

if __name__ == "__main__":
    unittest.main()
