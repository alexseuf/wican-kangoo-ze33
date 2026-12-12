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

class CorrectedProfileTest(unittest.TestCase):
    def test_corrected_profile(self):
        root = Path(__file__).resolve().parents[1]
        old = json.loads((root / "vehicle_profiles/kangoo-ze33-verified-car-data.json").read_text())
        profile = json.loads((root / "vehicle_profiles/kangoo-ze33-v011-car-data.json").read_text())
        car = profile["cars"][0]
        self.assertEqual(car["init"], "ATSP6;ATSH7E4;ATCRA7EC;")
        params = {p["pid"]: p["parameters"][0] for p in car["pids"]}
        self.assertEqual(len(car["pids"]), 10)
        self.assertEqual(len(params), 10)
        self.assertEqual(params["223203"]["expression"], "[B4:B5]*0.5")
        self.assertEqual(params["223203"]["unit"], "V")
        self.assertEqual(params["22320C"]["unit"], "kWh")
        self.assertEqual(params["22320C"]["class"], "energy")
        self.assertEqual(params["222001"]["unit"], "°C")
        for p in old["cars"][0]["pids"]:
            if p["pid"] not in ("22320C", "222001"):
                self.assertEqual(params[p["pid"]], p["parameters"][0])

if __name__ == "__main__":
    unittest.main()
