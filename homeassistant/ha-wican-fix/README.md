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

## LILYGO firmware diagnostics (2026-12-13)

Source contract: [v0.18 webhook](https://github.com/alexseuf/wican-kangoo-ze33/blob/2573b5f33dc63b7f80a1654eb873f3b5f6e1aec9/firmware/status-webhook/lilygo_webhook.c) carries a compact status object plus AutoPID. The detailed CAN/TWAI, polling, LBC and stage heap objects are only in GET /check_status; OTA and heap snapshot fields in GET /firmware. Do not invent missing fields or add these large objects to the existing ESP32 webhook. Live HA reported firmware 0.17; v0.18 was the latest published release, v0.19 a separate test candidate. The existing 117 vehicle sensors are left unchanged.

New overlay adds diagnostic sensors to the existing wican entry only for LILYGO hardware. Existing IDs and history are retained. Push fields are accepted from the existing validated dispatcher only, missing data clears the value and ages expire. Detailed local GET fields are mapped by a strict allowlist, require a recent real push, local configured host, bounded responses, no redirects and matching device identity/version. No POST, ECU queries, CAN mode change, firmware update or remote activation. A single shared request pair serves all direct sensors. HTTP errors, missing fields and stale data become unavailable, never zero. No raw payload, private addresses or identifiers in the export. The dashboard automatically finds the new diagnostic entities by the lilygo_diag_ name prefix.

The automatic HTTP poll is **disabled by default** because v0.18 had severe heap pressure during OTA. After disconnected validation, an explicit update_entity action on one direct diagnostic sensor reads the two endpoints; the optional installer flag --enable-http-polling enables at most one pair per 120 seconds while fresh pushes continue. The first GET is still additional load, so do not manually refresh or enable periodic polling during OTA, and keep it off until runtime qualification. A busy/maintenance result prevents the larger status request. Missing /firmware or identity causes the direct fields to be unavailable. No claim of on-device test is made.

### Install from HA SSH terminal

Fetch patch_sensor.py, install_diagnostics.py, lilygo_diagnostic_fields.py and lilygo_diagnostics.py from the same commit in this directory into one temporary directory. Then run:

```sh
python3 install_diagnostics.py --check /config/custom_components/wican
python3 install_diagnostics.py /config/custom_components/wican
ha core restart
````
The check requires the previously installed lifecycle patch and its exact upstream backup; it refuses unknown source revisions, mismatched local module files or backup. No config-entry removal. To roll back, restore sensor.py.pre-lilygo-diagnostics.bak as sensor.py and restart Core; the two unreferenced overlay modules may remain. To enable optional periodic HTTP later, rerun with --enable-http-polling and restart. To disable again, rerun without the flag. The published overlay is new, not a byte-for-byte export of the local Python installation. The existing lifecycle and registry patch remain in this folder.

Validation: exact upstream patch compile, installer checks, and mapping regression tests are included in CI; live installation and sensor readback still pending. Live dashboard save and readback completed; the public export omits the private router tracker as before. See integration-inventory.json for the sanitized live entity inventory.
