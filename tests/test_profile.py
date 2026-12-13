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

class CellsProfileTest(unittest.TestCase):
    def test_cells(self):
        root=Path(__file__).resolve().parents[1]
        car=json.loads((root/"vehicle_profiles/kangoo-ze33-v012-cells.json").read_text())["cars"][0]
        self.assertEqual(car["car_model"], "Renault: Kangoo Z.E. 33 - Cells (experimental)")
        groups={p["pid"]:p for p in car["pids"]}
        def offset(i):
            return i+2 if i<6 else 8+((i-6)//7)*8+1+(i-6)%7
        for pid,count,start in [("2141",62,1),("2142",34,63)]:
            p=groups[pid]
            self.assertEqual(len(p["parameters"]),count)
            for i,param in enumerate(p["parameters"]):
                hi,lo=offset(2+i*2),offset(3+i*2)
                expr=f"[B{hi}:B{lo}]*0.001" if lo==hi+1 else f"(B{hi}*256+B{lo})*0.001"
                self.assertEqual(param["name"],f"HV_C_V_{start+i:03}")
                self.assertEqual(param["expression"],expr)
                self.assertEqual(param["period"],"60000")
        self.assertEqual([x["expression"] for x in groups["2104"]["parameters"]],["B6","B10","B13","B17"])
        self.assertEqual(groups["2233F6"]["parameters"][0]["expression"],"B4-40")
        self.assertEqual(groups["2233F6"]["parameters"][0]["min"],"-39")

class CounterProfileTest(unittest.TestCase):
    def test_optional_extension(self):
        root=Path(__file__).resolve().parents[1]/"vehicle_profiles"
        old=json.loads((root/"kangoo-ze33-v012-cells.json").read_text())["cars"][0]
        new=json.loads((root/"kangoo-ze33-v020-bms-counters.json").read_text())["cars"][0]
        self.assertEqual(new["init"],old["init"])
        self.assertEqual(new["pids"][:-2],old["pids"])
        self.assertEqual(len(new["pids"]),16)
        self.assertEqual(sum(len(x["parameters"]) for x in new["pids"]),114)
        self.assertEqual([x["pid"] for x in new["pids"][-2:]],["2166","2161"])
        for group in new["pids"][-2:]:
            self.assertEqual(group["pid_init"],"ATSH79B;ATFCSH79B;ATFCSD300000;ATFCSM1;ATCRA7BB;")
            self.assertTrue(all(x["period"]=="300000" for x in group["parameters"]))
        self.assertEqual([(x["name"],x["expression"]) for g in new["pids"][-2:] for x in g["parameters"]],
                         [("BMS_QUICK_CHARGE_COUNT","[B4:B5]"),("BMS_NORMAL_CHARGE_COUNT","[B6:B7]"),
                          ("BMS_SOH_MIN","B13*0.5")])

if __name__ == "__main__":
    unittest.main()
