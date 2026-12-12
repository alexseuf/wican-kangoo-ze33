# Work packages

- [x] AP00: repository and initial documentation.
- [ ] AP01: initial port audit recorded (ESP-IDF 5.5.2, C3 target, ADC and GPIO hazards); complete call-site audit and implement board variant.
- [ ] AP02: actual revision V1.1 identified from supplied photographs; upload full-board photos (annotated termination crops committed), confirm USB power and CAN enable logic, check shorts to ground. Flash confirmed: 4 MiB on ESP32-D0WDQ6-V3 rev. 3.1. CAN termination removal completed: 135 ohms -> 70 kilohms (operator measurement).
- [ ] AP03: passive diagnostic updated, CI workflow configured; baseline CI passed; RGB build artifact and checksums verified (run 48957472308). COM3, chip and flash verified; full flash backed up locally. With approval, passive image flashed and serial listen-only boot verified on USB. Check LED color/timing and isolated bench CAN reception.
- [ ] AP04: initial LILYGO ESP32 variant builds on the port branch, with fixed listen-only CAN, disabled transmit and automatic polling, no onboard ADC/sleep and logical RGB events. WiCAN USB boot verified. Isolated physical CAN reception verified at 500 kbit/s over SLCAN and MQTT. Measure GPIO rails and verify LED behavior.
- [ ] AP05: passive 4 MiB GitHub build, manifest, checksums and local Windows ESP-IDF 5.5.2 rebuild verified. Full WiCAN CI and 4 MiB flash package verified (run 48965135922). With approval, flashed and verified WiCAN USB boot, direct access-point association and web UI. MQTT connectivity and CAN RX over station WLAN verified.
- [ ] AP06: station WLAN and broker verified, including end-to-end CAN RX forwarding. Verify stale-data handling.
- [x] AP07: first operator-approved passive capture on the stationary Kangoo completed. 7,797 CAN frames across 7 identifiers in 30 seconds at 500 kbit/s via MQTT. Raw capture stays local.
- [ ] AP08: official profile identity and read-only service reviewed offline. Verify exact ECU addressing and response identity, ISO-TP completion, expression bounds and timeout behavior offline. Obtain separate operator approval before any active vehicle polling.
- [ ] AP09: evaluate Zoe cell requests and response layout; validate all cell values, min/max/delta, sum vs pack voltage.
- [ ] AP10: initial six-view Home Assistant dashboard deployed and exported. Operator Marketplace warning acceptance pending; install canonical MeatPi integration, verify webhook/AutoPID compatibility and bind actual validated entities; retain MQTT as alternative. Avoid stock firmware updates on LILYGO.
- [ ] AP11: verify end-of-charge behavior and 12 V power budget before unattended use.
- [ ] AP12: after functional USB-powered software, validate and log LV_V (PID 222005), compare with physical OBD pin 16 measurements, assess supply transients and qualify a protected, fused OBD-powered solution. Verify V1.1 ratings, current draw, sleep behavior and backfeed; require operator approval before vehicle supply changes.
