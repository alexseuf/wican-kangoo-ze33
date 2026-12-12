#!/usr/bin/env python3
"""Exercise the real patched webhook with a stand-in HA registry."""
import ast
import asyncio
from http import HTTPStatus
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from patch_sensor import patch_registry_source


class ConfigEntryError(Exception):
    pass


upstream = Path(sys.argv.pop(1)).read_text(encoding="utf-8")
tree = ast.parse(patch_registry_source(upstream))
helper = next(node for node in tree.body if getattr(node, "name", "") == "_sync_wican_firmware_version")
handler = next(node for node in ast.walk(tree) if getattr(node, "name", "") == "handle_webhook")
future = ast.parse("from __future__ import annotations").body[0]
code = compile(ast.Module(body=[future, helper, handler], type_ignores=[]), "<patched webhook>", "exec")


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.entry = SimpleNamespace(
            entry_id="test-entry",
            data={"device_id": "expected", "fw_version": "0.04"},
            runtime_data=SimpleNamespace(),
        )
        self.device = SimpleNamespace(id="device", config_entries={"test-entry"}, sw_version="0.03")
        self.changes = []
        self.devices = {("wican", "expected"): self.device}

        def registry_update(device_id, *, sw_version):
            self.changes.append((device_id, sw_version))
            self.device.sw_version = sw_version

        registry = SimpleNamespace(
            async_get_device=lambda *, identifiers: self.devices.get(next(iter(identifiers))),
            async_update_device=registry_update,
        )
        self.hass = SimpleNamespace(
            config_entries=SimpleNamespace(async_update_entry=lambda entry, *, data: setattr(entry, "data", data))
        )

        def accept(data):
            incoming = data["status"].get("device_id")
            if incoming and incoming != self.entry.data.get("device_id"):
                raise ConfigEntryError

        env = {
            "coordinator": SimpleNamespace(handle_webhook_data=accept),
            "entry": self.entry,
            "dr": SimpleNamespace(async_get=lambda hass: registry),
            "ConfigEntryError": ConfigEntryError,
            "HTTPStatus": HTTPStatus,
            "Response": SimpleNamespace,
            "DOMAIN": "wican",
            "_LOGGER": SimpleNamespace(info=lambda *args: None, error=lambda *args: None, debug=lambda *args: None),
            "_extract_request_ip": lambda request: None,
            "async_dispatcher_send": lambda *args: None,
        }
        exec(code, env)
        self.handler = env["handle_webhook"]

    def push(self, **status):
        async def receive_json():
            return {"status": status}
        return asyncio.run(self.handler(self.hass, "webhook", SimpleNamespace(json=receive_json)))

    def test_repairs_old_registry_even_when_config_entry_already_matches(self):
        self.assertEqual(self.push(device_id="expected", fw_version="0.04").status, 204)
        self.assertEqual(self.changes, [("device", "0.04")])
        self.push(device_id="expected", fw_version="0.04")
        self.assertEqual(len(self.changes), 1)

    def test_foreign_payload_is_rejected_before_updating_metadata(self):
        self.assertEqual(self.push(device_id="foreign", fw_version="0.99").status, 403)
        self.assertEqual(self.entry.data, {"device_id": "expected", "fw_version": "0.04"})
        self.assertFalse(self.changes)

    def test_ignores_missing_version_and_other_entries_devices(self):
        self.push(device_id="expected")
        self.device.config_entries = {"another-entry"}
        self.push(device_id="expected", fw_version="0.04")
        self.assertFalse(self.changes)

    def test_falls_back_to_original_entry_identifier(self):
        self.devices = {("wican", "test-entry"): self.device}
        self.push(device_id="expected", fw_version="0.04")
        self.assertEqual(self.changes, [("device", "0.04")])


if __name__ == "__main__":
    unittest.main()
