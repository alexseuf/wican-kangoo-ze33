# Local WiCAN HA sensor lifecycle fix

Upstream: meatpiHQ/ha-wican, pinned revision f7f0b20dc9b747f5ac98a127042c2a7e1a708097, sensor.py blob ac572e64471e130eef9eb12488b10c3e21354e2f. The connector has no repository-fork creation action. This folder contains a small local patch generator rather than copying the upstream project (GitHub reports no license). No separate fork has been created.

Problem: after unloading/reloading the config entry, the module-level dispatcher subscription remains alive. It references a mutable global per-entry dictionary and may create or register sensors for an old setup generation or another device. An actual duplicate unique-ID error occurred, followed by RSSI updates stopping while uptime continued.

Changes: closure-owned sensor mapping; deduplicate stored PID keys; synchronous callback filtered to the config entry webhook ID; cleanup on unload; initial live coordinator sample after registration; measurement state class for numeric dynamic sensors with units. Existing unique IDs and config entry retained. No firmware, global HA network or database changes.

Install only on exact upstream file with Python 3, from HA SSH terminal:
```sh
python3 patch_sensor.py --check /config/custom_components/wican/sensor.py
python3 patch_sensor.py /config/custom_components/wican/sensor.py
```
Then restart HA Core once (not just reload) to remove old leaked callbacks and import the modified code. Backup is sensor.py.upstream-f7f0b20.bak in the same directory. To roll back, restore that file and restart Core. Do not remove the integration/config entry. Future marketplace updates may overwrite this local patch; review updates before applying. Tests use actual upstream source with a mocked lifecycle, not a live Home Assistant instance. Validate RSSI and uptime after restart and again after one reload. No real installation claimed.

## Firmware version in the Home Assistant device registry

The dashboard uses the device registry software version. WiCAN f7f0b20 records
webhook firmware metadata in the config entry, but does not refresh the existing
registry device. This can leave an older version visible while sensor values update.

The registry patch validates device identity before saving webhook metadata.
For each accepted report with a nonempty version, it updates the associated
registry device if needed. No new registry device or config entry is created.

Install on the exact upstream `__init__.py` independently of the sensor patch:

```sh
python3 patch_sensor.py --registry --check /config/custom_components/wican/__init__.py
python3 patch_sensor.py --registry /config/custom_components/wican/__init__.py
```

Restart Home Assistant Core once to import the change. The next valid WiCAN
webhook refreshes the version. The backup is `__init__.py.upstream-f7f0b20.bak`.
The original sensor lifecycle patch and its backup are unaffected.
