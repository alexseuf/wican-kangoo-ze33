# Work packages

- [x] AP00: repository and initial documentation.
- [ ] AP01: initial port audit recorded (ESP-IDF 5.5.2, C3 target, ADC and GPIO hazards); complete call-site audit and implement board variant.
- [ ] AP02: actual revision V1.1 identified from supplied photographs; upload full-board photos (annotated termination crops committed), confirm USB power and CAN enable logic, check shorts to ground. Flash confirmed: 4 MiB on ESP32-D0WDQ6-V3 rev. 3.1. CAN termination removal completed: 135 ohms -> 70 kilohms (operator measurement).
- [ ] AP03: passive diagnostic updated, CI workflow configured; baseline CI passed; RGB build artifact and checksums verified (run 48957472308). COM3, chip and flash verified; full flash backed up locally. With approval, passive image flashed and serial listen-only boot verified on USB. Check LED color/timing and isolated bench CAN reception.
- [ ] AP04: initial LILYGO ESP32 variant builds on the port branch, with fixed listen-only CAN, disabled transmit and automatic polling, no onboard ADC/sleep and logical RGB events. WiCAN USB boot verified. Isolated physical CAN reception verified at 500 kbit/s over SLCAN and MQTT. Measure GPIO rails and verify LED behavior.
- [ ] AP05: passive 4 MiB GitHub build, manifest, checksums and local Windows ESP-IDF 5.5.2 rebuild verified. Full WiCAN CI and 4 MiB flash package verified (run 48965135922). With approval, flashed and verified WiCAN USB boot, direct access-point association and web UI. MQTT connectivity and CAN RX over station WLAN verified.
- [ ] AP06: station WLAN and broker verified, including end-to-end CAN RX forwarding. Verify stale-data handling.
- [x] AP07: first operator-approved passive capture on the stationary Kangoo completed. 7,797 CAN frames across 7 identifiers in 30 seconds at 500 kbit/s via MQTT. Raw capture stays local.
- [ ] AP08: official read-only profile reviewed offline. One separately approved single-shot EVC SoC read received a valid response and the probe returned to listen-only. Operator confirmed SoC against vehicle display. Validated decoder integrated as passive observer; v0.03 isolated bench variant implements guarded boot-only single-shot candidate request, CI 48987605923 passed for both variants; test isolated CAN fixture and confirm addressing before active vehicle phase, validate the remaining DIDs individually and retain strict response, timeout and stale-data handling before any automatic polling.
- [ ] AP09: evaluate Zoe cell requests and response layout; validate all cell values, min/max/delta, sum vs pack voltage.
- [ ] AP10: initial six-view dashboard deployed, official WiCAN integration f7f0b20 installed and configured, diagnostic entities bound, webhook registration successful. v0.01 build 48980217053 and operator OTA successful; local HA posts and RSSI/uptime verified with vehicle disconnected. v0.02 build 48982335227 passed; operator OTA and version/commit verified in HA diagnostics. Fresh status/RSSI and null voltage handling verified. Operator confirmed URL preservation with same-path HTTPS re-registration. Reload produced duplicate RSSI entity ID and stale RSSI. Local integration patch CI passed and operator installed; Core restart/reload verified fresh RSSI and no duplicate ID errors. SoC helper and dashboard prepared, v0.03 standard OTA reported by operator, firmware version/commit and actual SOC entity confirmed; verify valid sample and dashboard rendering after physical validation. Fork creation unavailable through connector. Verify AutoPID compatibility and bind actual validated entities; retain MQTT as alternative. Avoid stock firmware updates on LILYGO.
- [ ] AP11: verify end-of-charge behavior and 12 V power budget before unattended use.
- [ ] AP12: after functional USB-powered software, validate and log LV_V (PID 222005), compare with physical OBD pin 16 measurements, assess supply transients and qualify a protected, fused OBD-powered solution. Verify V1.1 ratings, current draw, sleep behavior and backfeed; require operator approval before vehicle supply changes.
- [ ] AP13: v0.04 overlay fixed, both CI variants built and measured (48990809751). Passive OTA installed on disconnected bench. Exact version, passive mode, disabled Bluetooth, gzip HTTP, JSON, RSSI, MQTT and HA webhook verified. Browser rendering and vehicle SoC data remain to be verified. Retain the original profile model and validate guarded transport before enabling active polling.

- [ ] AP14: minimal native WiCAN port v0.05 (commit f75339d). Verify build and OTA size; review restricted transmit path, native response validation and HA snapshots. Prepare original-format SOC-only profile with verified physical address; keep all unvalidated DIDs out of initial configuration. No separate vehicle-test firmware. No flash or active vehicle operation without approval. Record actual results.

- [ ] AP15: v0.06 diagnostic-only native WiCAN port (e8e1691, CI 49003844011). Verify CI and artifact/checksums, inspect status JSON and profile output after disconnected OTA with silent/SLCAN saved. Record TX rejection reason and first TWAI fault in a separately approved bounded stationary test, distinguish queued from physical TX and matching CAN address from valid SOC. Preserve send guard. No new firmware per vehicle PID. Confirm actual response validation and stable telemetry before unattended polling.

- [ ] AP16: v0.07 minimal baseline (63134b2; CI 49006567409). Verify build and OTA binary checksum, disconnected silent boot, status cache and baseline fields. Keep native queue sizing for first comparison; measure losses before considering buffer change. Validate guarded native SOC on isolated bench before separate approved stationary vehicle test; preserve hardware bus-off and stop on new faults. No unattended polling until verified.

- [ ] AP17: v0.08 minimal receive queue correction c8f3880, CI 49020514734. Verify build and OTA binary checksum, disconnected boot and silent settings. Prior isolated bench test completed per operator; do not repeat unchanged test. Subsequent approved stationary SOC-only test: verify consecutive accepted requests, valid numeric SOC versus display, RX losses and invalid response behavior. Stop on faults; no unattended or driving tests. Keep native hardware bus-off and read-only test constraints.

- [ ] AP18 (priority): Follow docs/ota-diagnosis.md; investigate incomplete OTA transfer and intermittent HTTP resets, verify installed rollback support and slot states, measure internal heap/fragmentation, review abort/timeout/multipart/confirmation handling. Correct only verified OTA defects if needed; keep CAN functionality unchanged. Next necessary build: persistent ccache, compare timings, retain SHA256 and debug symbols.

- [ ] AP19: audit LILYGO against original WICAN_V210 (OBD V2.10) rather than V300, preserving target ID 5, ESP32 board configuration and pinned upstream commit. Check voltage/sleep and all revision-specific branches; minimize differences, retain approved constraints and native communication. Follow AGENTS.md. Do not start a build solely for the reference decision; coordinate with AP18.

- [ ] AP20: native GitHub release OTA per docs/online-ota.md, implementation 3c7a5eed7a4c96b5a7318206b0ed1f9f40c5b352. Verify CI and exact application binary, offline USB bootstrap, version check, interrupted download, SHA/image validation, rollback and health confirmation. Publish only an approved exact build. Test persistent compiler cache. No changes to CAN path.

- [ ] AP21: v0.10 dual OTA: verify build and browser SHA test, local raw BIN update / corruption / interruption / concurrent request / boot confirmation while disconnected, retain GitHub update. No vehicle changes.

- [ ] AP22: automatic GitHub OTA publication; verify initial v0.10 release and both assets, confirm next successful CI automatically publishes a new immutable version, failed builds never publish, device install remains manual. Runtime acceptance separate.


## v0.11 plan (operator request)
Publish redirect-free latest.json on ota-manifest branch after exact latest release verification. Firmware uses raw.githubusercontent.com manifest, native ESP HTTPS OTA remains, diagnostics distinguish HTTP/TLS/heap/bytes and redirects. Include corrected Kangoo ten-value profile as optional release asset and preserve saved configuration; HV_V scale 0.5 per upstream PR #946, HV_AV kWh per PR #481, both pending vehicle-specific validation. No CAN transport changes or automatic device installation.


## v0.12 optional LBC diagnostics
Experimental, separately selectable Kangoo 96-cell profile using native ELM327 and AutoPID. See branch lilygo-wican-port docs/kangoo-lbc.md and AP25. CI-verified automatic publication includes optional cell profile asset. Initial development run 49031895352 is superseded by the completed scope including confirmed OVMS inverter formula and freshness handling; do not publish that run. Preserve existing profile, no automatic installation or vehicle activation; disconnected memory/transport validation and explicit stationary diagnostic approval first.

- [x] Dashboard: version the deployed 96-cell matrix resource, adaptive plot and eight-view export (HA save/readback confirmed; public export excludes local tracker).
- [ ] Dashboard: verify browser rendering, responsive layout and a complete fresh 96-cell dataset; verify plot scale and min/max/delta/sum against actual validated data.

- [x] Alternative hardware research: compare three LILYGO boards and record original schematic excerpts, supply isolation/ADC and memory details (hardware/board-comparison.md).
- [ ] Optional future hardware evaluation (not approved for implementation): verify excerpt rendering, actual C5 pin mapping conflicts, ADC calibration/range and wake behavior, DC/USB backfeed, total standby current, CAN termination and automotive transient protection; only after operator selection audit target-specific WiCAN dependencies. No changes to current ESP32 firmware or vehicle power path.

- [x] HA v0.18 source/registry comparison, live diagnostic dashboard update and sanitized dashboard/entity inventory synchronization.
- [ ] Install and verify revision-checked LILYGO diagnostics overlay from HA terminal; validate accepted webhook metadata, actual entity IDs, unavailable/expiry and reload behavior. Test direct GET only on disconnected bench, avoid OTA and keep periodic polling off until qualified. Export verification of installed code after actual access; do not claim installed source sync from registry data alone.

- [x] Add live battery lifetime/charge history dashboard section; sync sanitized export.
- [ ] v0.20 candidate CI completion, isolated bench and explicit stationary ZE33 verification; confirm actual PID lengths/labels and HA entities before promotion. No firmware installed.

- [x] Verify approved v0.20 release and versioned OTA mirror plus latest.json, then report direct BIN link; vehicle validation remains pending. Independent mirrored-blob SHA256 matched; see STATUS.md for final workflow API-check failure and alternative verification.
