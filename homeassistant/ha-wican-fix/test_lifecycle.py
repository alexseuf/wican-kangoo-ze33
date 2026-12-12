#!/usr/bin/env python3
"""Exercise the actual patched setup callback with a minimal HA stand-in."""
import ast
import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace
from patch_sensor import patch_source

source = patch_source(Path(sys.argv[1]).read_text())
module = ast.parse(source)
setup = next(node for node in module.body if isinstance(node, ast.AsyncFunctionDef)
             and node.name == "async_setup_entry")
tree = ast.Module(body=[setup], type_ignores=[])
listeners = []
pending = []
class Entry:
    def __init__(self, ident, token, stored=()):
        self.entry_id = ident
        self.runtime_data = SimpleNamespace(webhook_id=token)
        self.data = {"pid_keys": list(stored), "config": {}}
        self.cleanups = []
    def async_on_unload(self, cb):
        self.cleanups.append(cb)
    def unload(self):
        callbacks, self.cleanups = self.cleanups, []
        for cb in callbacks:
            cb()
def subscribe(hass, domain, cb):
    listeners.append(cb)
    return lambda: listeners.remove(cb)
def change_entry(entry, data):
    entry.data = data
hass = SimpleNamespace(config_entries=SimpleNamespace(async_update_entry=change_entry))
def desc(**kwargs):
    return kwargs
def entity(entry, key, description):
    return (entry.entry_id, key)
def add(entities):
    pending.extend(entities)
env = dict(HomeAssistant=object, WiCANConfigEntry=object, AddEntitiesCallback=object,
           WiCANSensorEntity=lambda *args: None, SENSOR_DESCRIPTIONS=(),
           WiCANSensorEntityDescription=desc, WiCANPidSensorEntity=entity,
           _normalize_device_class=lambda c,u: c, LOGGER=SimpleNamespace(debug=lambda *a: None),
           callback=lambda f:f, async_dispatcher_connect=subscribe, DOMAIN="wican")
exec(compile(tree, "sensor_setup", "exec"), env)
async def test():
    setup_entry = env["async_setup_entry"]
    a, b = Entry("a","token-a",["wifi_rssi","wifi_rssi"]), Entry("b","token-b")
    await setup_entry(hass,a,add)
    await setup_entry(hass,b,add)
    assert pending == [("a","wifi_rssi")]
    old_callback = listeners[0]
    payload = {"autopid_data":{"wifi_rssi":-58}, "config":{"wifi_rssi":{"unit":"dBm"}}}
    for listener in list(listeners):
        listener("token-b",payload)
        listener("token-b",payload)
    assert pending == [("a","wifi_rssi"),("b","wifi_rssi")]
    a.unload()
    assert len(listeners)==1
    await setup_entry(hass,a,add)
    assert len(listeners)==2
    old_callback("token-a",{"autopid_data":{"ghost":1}})
    assert ("a","ghost") not in pending
    assert a.data["pid_keys"] == ["wifi_rssi","wifi_rssi"]
    for listener in list(listeners):
        listener("token-a",payload)
    assert pending == [("a","wifi_rssi"),("b","wifi_rssi"),("a","wifi_rssi")]
    a.unload()
    b.unload()
    assert not listeners
asyncio.run(test())
print("PASS: restoration, duplicate prevention, webhook isolation, unload and stale callback")
