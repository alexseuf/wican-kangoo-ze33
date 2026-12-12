# Work packages

- [x] AP00: repository and initial documentation.
- [ ] AP01: initial port audit recorded (ESP-IDF 5.5.2, C3 target, ADC and GPIO hazards); complete call-site audit and implement board variant.
- [ ] AP02: actual revision V1.1 identified from supplied photographs; upload full-board photos (annotated termination crops committed), confirm USB power and CAN enable logic, check shorts to ground. Flash confirmed: 4 MiB on ESP32-D0WDQ6-V3 rev. 3.1. CAN termination removal completed: 135 ohms -> 70 kilohms (operator measurement).
- [ ] AP03: passive diagnostic updated, CI workflow configured; baseline CI passed; RGB build artifact and checksums verified (run 48957472308). COM3, chip and flash verified; full flash backed up locally. With approval, passive image flashed and serial listen-only boot verified on USB. Check LED color/timing and isolated bench CAN reception.
- [ ] AP04: port WiCAN to ESP32 with explicit board variant; disable unsupported voltage sensing and sleep; integrate reusable RGB component with upstream logical power/client/RX events (passive RGB source added).
- [ ] AP05: passive CI/manifest/checksums configured; passive ESP-IDF 5.5.2 CI verified. Local Windows setup is incomplete: EIM failed its PowerShell prerequisite check, and manual setup encountered a Git submodule shell error and a tool extraction error at a long path. Verify a local passive rebuild, then add full WiCAN CI and bench WLAN tests.
- [ ] AP06: MQTT and stale data handling on bench.
- [ ] AP07: operator-approved passive capture on stationary vehicle.
- [ ] AP08: operator-approved official Kangoo read-only profile test.
- [ ] AP09: evaluate Zoe cell requests and response layout; validate all cell values, min/max/delta, sum vs pack voltage.
- [ ] AP10: Home Assistant MQTT entities and dashboard.
- [ ] AP11: verify end-of-charge behavior and 12 V power budget before unattended use.
- [ ] AP12: after functional USB-powered software, validate and log LV_V (PID 222005), compare with physical OBD pin 16 measurements, assess supply transients and qualify a protected, fused OBD-powered solution. Verify V1.1 ratings, current draw, sleep behavior and backfeed; require operator approval before vehicle supply changes.

## Current WiCAN-LILYGO investigation

- [ ] With OBD and vehicle CAN disconnected, capture COM3 boot output and identify the selected image, reset reason, heap evidence and any panic or watchdog. Decode any application backtrace with the matching CI ELF.
- [ ] Read the live partition table and OTA boot metadata. Determine why v0.07 is running before deciding whether v0.08 needs USB installation. Preserve configuration and the filesystem. Check HTTP, uptime and CAN diagnostics on the disconnected adapter.
