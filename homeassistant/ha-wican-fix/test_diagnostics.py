#!/usr/bin/env python3
import math
import unittest
from lilygo_diagnostic_fields import FIELDS, decode

class MappingTest(unittest.TestCase):
    def test_unique_keys(self):
        self.assertEqual(len(FIELDS), len({field[0] for field in FIELDS}))
    def test_push(self):
        values = decode("push", {"fw_version": "0.18", "sta_connected": False,
                                 "uptime_sec": 0, "device_id": "private"})
        self.assertEqual(values["status_fw_version"], "0.18")
        self.assertEqual(values["status_sta_connected"], "off")
        self.assertEqual(values["status_uptime_sec"], 0)
        self.assertNotIn("device_id", values)
        self.assertIsNone(values["status_build_date"])
    def test_status(self):
        values = decode("status", {"can_diagnostics": {"twai": {"bus_error_count": 0},
                        "fault_latched": True}, "polling_diagnostics": {"state": "running"}})
        self.assertEqual(values["twai_bus_error_count"], 0)
        self.assertEqual(values["can_fault_latched"], "on")
        self.assertEqual(values["poll_state"], "running")
        self.assertIsNone(values["twai_rx_missed_count"])
    def test_invalid(self):
        values = decode("firmware", {"free_heap": math.nan, "progress": True,
                        "ota_diagnostics": {"received_bytes": "100"}})
        self.assertIsNone(values["ota_free_heap"])
        self.assertIsNone(values["ota_progress"])
        self.assertIsNone(values["ota_received_bytes"])
    def test_clear_missing(self):
        self.assertTrue(all(v is None for v in decode("status", {}).values()))
        self.assertTrue(all(v is None for v in decode("firmware", {}).values()))

if __name__ == "__main__":
    unittest.main()
