#!/usr/bin/env python3
"""Local lifecycle fix for HA WiCAN f7f0b20; no replacement of the config entry."""
import argparse
import hashlib
import os
from pathlib import Path
import tempfile

UPSTREAM_BLOB = "ac572e64471e130eef9eb12488b10c3e21354e2f"

def blob_id(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unexpected upstream anchor: {old[:90]!r}")
    return text.replace(old, new, 1)

def patch_source(text):
    if blob_id(text.encode("utf-8")) != UPSTREAM_BLOB:
        raise ValueError("Unsupported sensor.py revision. No change made.")
    text = replace_once(text, "DYNAMIC_PID_SENSORS = {}\n\n", "")
    text = replace_once(text, "    DYNAMIC_PID_SENSORS[config_entry.entry_id] = {}",
                        "    sensors = {}\n    active = True\n    own_webhook_id = config_entry.runtime_data.webhook_id")
    text = replace_once(text, '    pid_keys = config_entry.data.get("pid_keys", [])',
                        '    pid_keys = dict.fromkeys(config_entry.data.get("pid_keys", []))')
    text = replace_once(text, "        DYNAMIC_PID_SENSORS[config_entry.entry_id][pid_key] = entity",
                        "        sensors[pid_key] = entity")
    text = replace_once(text, "    async def _async_process_pid_update(webhook_id, data):\n        pid_data",
                        "    @callback\n    def handle_pid_update(webhook_id, data):\n        if not active or webhook_id != own_webhook_id:\n            return\n        pid_data")
    text = replace_once(text, "        sensors = DYNAMIC_PID_SENSORS[config_entry.entry_id]\n", "")
    text = replace_once(text, "                    native_unit_of_measurement=unit,\n                )",
                        '                    native_unit_of_measurement=unit,\n                    state_class="measurement" if unit is not None else None,\n                )')
    text = replace_once(text, "            sensors[pid_key]._async_handle_event(webhook_id, data)\n", "")
    old = '''    def handle_pid_update(webhook_id, data):
        hass.loop.call_soon_threadsafe(
            hass.async_create_task,
            _async_process_pid_update(webhook_id, data),
        )

    # Connect the dispatcher signal to handle_pid_update
    async_dispatcher_connect(
        hass,
        DOMAIN,
        handle_pid_update
    )'''
    new = '''    # Webhooks arrive on HA's event loop. A synchronous callback reserves each
    # PID once, scoped to this setup generation and its own webhook.
    unsubscribe = async_dispatcher_connect(hass, DOMAIN, handle_pid_update)

    @callback
    def cleanup():
        nonlocal active
        active = False
        unsubscribe()
        sensors.clear()

    config_entry.async_on_unload(cleanup)'''
    text = replace_once(text, old, new)
    # A webhook may arrive before the newly created entity is added.
    # After subscription, use the actual coordinator payload instead of
    # waiting for a second webhook or showing a restored value over live data.
    anchor = "        await super().async_added_to_hass()"
    pos = text.rfind(anchor)
    if pos < 0:
        raise ValueError("Missing dynamic entity initialization")
    text = text[:pos] + text[pos:].replace(anchor, anchor + '''
        if self._pid_key in (self.coordinator.data or {}).get("autopid_data", {}):
            self._handle_coordinator_update()''', 1)
    compile(text, "sensor.py", "exec")
    return text

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sensor", type=Path)
    parser.add_argument("--check", action="store_true", help="Validate without changing anything")
    args = parser.parse_args()
    path = args.sensor
    original = path.read_bytes()
    try:
        result = patch_source(original.decode("utf-8")).encode("utf-8")
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")
    if args.check:
        print("Exact upstream blob matched; candidate compiles. Nothing changed.")
        return
    backup = path.with_name("sensor.py.upstream-f7f0b20.bak")
    if backup.exists() and backup.read_bytes() != original:
        parser.exit(2, "Existing backup differs; no change made.\n")
    if not backup.exists():
        with backup.open("xb") as f:
            f.write(original)
    # Same-directory atomic replacement; keep original permissions.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        f.write(result)
    try:
        os.chmod(temp, path.stat().st_mode & 0o777)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Patched {path}; backup {backup}. Restart Home Assistant Core once.")

if __name__ == "__main__":
    main()
