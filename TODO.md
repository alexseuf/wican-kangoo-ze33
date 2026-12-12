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

- [x] Capture the isolated COM3 boots before and after USB recovery. Verify the reset reason, running image and partition, and available heap evidence. No backtrace was captured.
- [x] Identify the incomplete v0.08 OTA image, recover v0.08 via USB in ota_1, preserve ota_0 and data sectors, and sample HTTP, uptime and CAN diagnostics offline.
- [ ] Investigate intermittent HTTP connection resets and isolate Wi-Fi, AP and transfer failures with the adapter disconnected. Determine the interruption mechanism before commissioning a new build.
- [ ] Review the isolated CAN error counters and normal-mode retry behavior before any separately approved stationary read-only vehicle test.

- [ ] AP18 (priority): Follow docs/ota-diagnosis.md; investigate incomplete OTA transfer and intermittent HTTP resets, verify installed rollback support and slot states, measure internal heap/fragmentation, review abort/timeout/multipart/confirmation handling. Correct only verified OTA defects if needed; keep CAN functionality unchanged. Next necessary build: persistent ccache, compare timings, retain SHA256 and debug symbols.

- [ ] AP19: audit LILYGO against original WICAN_V210 (OBD V2.10) rather than V300, preserving target ID 5, ESP32 board configuration and pinned upstream commit. Check voltage/sleep and all revision-specific branches; minimize differences, retain approved constraints and native communication. Follow AGENTS.md. Do not start a build solely for the reference decision; coordinate with AP18.

- [ ] AP20: implement native GitHub release OTA per docs/online-ota.md, verify CI and exact application binary, offline USB bootstrap, version check, interrupted download, SHA/image validation, rollback and health confirmation. Publish only an approved exact build. Test persistent compiler cache. No changes to CAN path.
  - [x] Verify the v0.09 CI artifact, bootstrap over USB, confirm OTA metadata and exercise the no-release version check.
  - [ ] Verify approved release installation, interrupted download behavior and rollback separately. Repeat vehicle SoC test only after stationary-test approval and with CAN evidence independent of HTTP.

- [ ] AP21: v0.10 dual OTA: verify build and browser SHA test, local raw BIN update / corruption / interruption / concurrent request / boot confirmation while disconnected, retain GitHub update. No vehicle changes.
  - [x] Verify passive reception and one native read-only SoC request on v0.09 at the stationary vehicle. Sustained polling and RX loss behavior remain open.
  - [x] Query the ten official Kangoo profile PIDs on v0.09 in a single bounded sweep. Nine values available; verify the raw HV_V response and upstream range handling before treating the missing voltage as a fault.
  - [x] Persist the nine-value profile and verify webhook delivery and the OBD-Messwerte dashboard view in Home Assistant.
  - [ ] Identify and validate an operating-state interlock and automatic stop before enabling unattended PID polling.

- [ ] AP22: automatic GitHub OTA publication; verify initial v0.10 release and both assets, confirm next successful CI automatically publishes a new immutable version, failed builds never publish, device install remains manual. Runtime acceptance separate.

- [ ] AP23: investigate v0.09 ESP_FAIL during first published v0.10 release check; see docs/online-ota.md. Capture local evidence before changes; keep TLS verification and CAN unchanged.

  - [x] Confirm public manifest fetch on PC and capture v0.09 /firmware after failure (see docs/online-ota.md).
  - [ ] Identify actual HTTP/TLS failure before selecting fix; do not infer heap exhaustion from low-water mark.
- [ ] Correct the passive boot-health dependency on MQTT in a future tested increment, preserving native CAN behavior. Diagnose the GitHub version-check ESP_FAIL separately.

- [ ] AP24: v0.11 verify redirect-free manifest publication, native online/local OTA diagnostics and corrected optional ten-value profile; verify HV_V and HV_AV on approved stationary test and update live HA metadata after profile import. No automatic changes to stored profile.
- [x] Install the verified v0.11 release via native local raw OTA; confirm both OTA records, preserved profile, and redirect-free GitHub manifest check.

- [ ] AP25: validate experimental LBC profile, synthetic native response checks, offline memory, scoped read-only gate and full stationary response; validate cell sum vs pack voltage, temperatures, freshness and HA mapping; inverter formula remains open. See docs/kangoo-lbc.md.
- [x] Verify corrected HV_V at the vehicle and its HA reading; corrected profile running cyclically.
- [ ] Correct stale HV_AV unit/class metadata in the existing HA entity while preserving its recorded history.


### v0.12 completion before publication
OVMS Kangoo EVC decoder case 0x33F6 explicitly subtracts 40 from CAN_BYTE(0) and skips raw zero. Added INVERTER_TEMP PID 2233F6, B4-40, min -39 rejects raw 0, max 215 follows byte encoding; 60s. The four LBC temperature values remain provisional raw OVMS mapping. Individual LBC values now expire at 75s in the HTTP/webhook snapshot even if polling stops, in addition to immediate invalidation on failed group. Summary requires both complete fresh groups. Live HA dashboard not installed, entity IDs are anticipated. Initial build 49031895352 superseded before release; new build with same unpublished v0.12 is the intended release. No vehicle requests made.

- [ ] AP25 dashboard: confirm actual generated cell entity IDs, receipt freshness, 96 values and 1 mV precision, firmware summary, Plotly chart render on desktop/mobile and temperature interpretation after approved validation.

- [ ] AP26 (v0.13): investigate and correct HV_V regression after v0.12 OTA; active catalog/version diagnostics, explicit legacy profile migration, native PID and HA validation, separate HV_AV metadata correction. See STATUS.md. Do not trigger firmware build solely for this documentation change.


### AP26: confirmed upstream browser profile serialization defect
Operator screenshot shows original catalog (no experimental Kangoo cell model), dropdown Not Selected, nine legacy parameter rows. v0.12 embeds downloadable JSON but does not insert it into original dropdown. Pinned upstream homepage_full.html loadLocalCarModels accepts {cars:[...]}; model change flattens each grouped PID into per-parameter UI rows. storeAutoTableData lines 2050–2078 then serializes every row as separate PID with one parameter, and starts /store_car_data POST without awaiting success before other settings saves. Thus UI import + save of v0.12 experimental 62/34/4 groups cannot satisfy lbc_eval_group's required grouped counts; do not activate that workflow in v0.12. Next firmware: expose embedded profiles in vehicle dropdown via explicit local import, preserve groups by exact PID + pid_init when storing (scope to experimental profile or ensure native multi-param regression), validate exact parameter sets and counts, await successful profile store before config save/reboot; validate body and write atomically, maintain backup and passive/disconnected update requirement. Test browser import/save/reload round-trip 10/14 grouped PIDs and 111 configured values (plus 6 derived). Corrected ten-value v0.11 profile is safe from this grouping defect (one parameter per PID); still require disconnected configuration and authorized stationary testing. Read-only /load_auto_pid_car_data can confirm saved profile and counts. No new firmware build requested here.


### AP26 confirmed stored legacy profile after v0.12
Operator GET /load_auto_pid_car_data confirms exactly nine single-parameter PIDs in Renault: Kangoo Z.E., init ATSP6;ATSH7E4;ATCRA7EC;. PID 223203 HV_V absent; HV_AV 22320C still declares kW/power; no LBC or inverter PIDs. BATT_TEMP displayed as Â°C in PowerShell; distinguish console decoding from actual UTF-8 bytes before changing encoding. This establishes missing configured HV_V rather than proven CAN failure; reason for catalog reverting remains open. Next increment must preserve grouping in UI, offer explicitly selectable corrected embedded profiles, validate storage round-trip and active configuration, retain user settings; no automatic experimental activation. No firmware changes in this documentation commit.


### AP26: v0.12 operator validation – partial LBC success
Manual direct JSON import preserved 14 PID entries / 111 configured values (62+34+4 grouped); readback after reboot exposed 117 metadata entries including 6 summaries. Operator supplied status: normal/auto_pid, polling config disabled, MQTT unexpectedly enabled; 14 PID attempts, 14 matching CAN responses, 17 driver-accepted TX frames, 0 rejected/TX failures/bus errors, cumulative 1219 RX misses and 6 overruns, 14 arbitration losses. Matching response does not prove complete ISO-TP. Heap free 75560, min 9960, largest internal 55296 bytes. Snapshot contained 11 EVC values including HV_V 364 V, HV_AV 15.67, inverter 0 C, BATT_TEMP 5 C. HA recorder at 2026-12-12 23:30:24 CET independently confirmed all 62 cells of 2141 (min 3.781 V cell 50, max 3.797 V cell 9, mean 3.789419 V, delta 16 mV); no numeric history for 2142 cells 63–96; four 2104 raw values 45/45/45/46; expired to unknown about 77 s later. All 117 measurement metadata and HA IDs exist. Temperature -40 offset is plausible against 5 C but OVMS Kangoo specifically uses unshifted raw values; verify actual encoding before applying and label raw/provisional. For 2142, record declared ISO-TP length, actual frame count/bytes, last sequence, header/PID, RX loss and specific reject reason. Current decoder assumes exact 70-byte payload incl service/PID; OVMS only indexes first 68 data bytes and does not prove exact length. Do not relax length or sequence checks blindly: if trailing bytes exist, validate entire transfer and minimum required payload before decoding. Also examine short final DLC support, timeout, response parser, expression/range failure. Keep native transport and one group request, no remote active CAN. Next firmware incorporate AP26 profile UI corrections and bounded diagnostics; perform disconnected memory/boot validation, then operator-controlled stationary test; no recurring polling until complete validation and intended operational mode clarified. Current device is not passive; advise disconnect while investigating. No firmware changes in this documentation commit.


### v0.13 implementation – CI pending
Short final consecutive ISO-TP frames now validated against declared remaining payload and sequence before native ELM formatting; only absent padding is zero-filled locally, payload lengths remain strict (actual 2142 DLC/length unknown). Native ELM flow-control and parser retained. Reject unexpected first header, wrong length, sequence, truncated frame; per-group /check_status lbc_diagnostics captures wire and parser results, counts, DLC and active profile if available. Local Kangoo profiles button loads embedded standard alias and extended catalog without auto-selection; native browser serializer preserves the three groups and awaits successful catalog/settings writes. No change to temperature offset: raw 45/45/45/46 vs pack 5 C suggests -40, but OVMS Kangoo uses raw; label provisional in diagnostics. No new ECU services, no vehicle tests, no install. Server atomic file replacement and all-PID diagnostics remain open. CI and actual 2142 validation pending.

- [x] Dashboard: version the deployed 96-cell matrix resource, adaptive plot and eight-view export (HA save/readback confirmed; public export excludes local tracker).
- [ ] Dashboard: verify browser rendering, responsive layout and a complete fresh 96-cell dataset; verify plot scale and min/max/delta/sum against actual validated data.


### v0.13 operator readback – 2142 declared length established
Released build 49035693264, commit bb30113065938c251ac82989f65779faaccd23c0, CI passed, operator firmware endpoint confirms v0.13 VALID ota_0. Retained experimental catalog: 14 PIDs, 111 enabled parameters and 117 metadata entries, polling disabled; HV expression [B4:B5]*0.5. Group 2141 decoded: declared 126, 19 accepted frames, DLC8 final, parser152. Group 2142 rejected before FC: declared **74** rather than hardcoded 70, 0 accepted frames, DLC8 first frame, parser5 (error). 2104 no_frames, parser5; v0.12 previously decoded all four raw temperatures, so do not infer new temperature encoding or a permanent ECU fault. Possible downstream timing/unfinished ISO-TP effect, not proven. 15 driver-accepted TX, 14 PID attempts, 12 matching responses, no rejected TX, bus errors or new RX misses/overruns, no fault latch. HV_V 363.5 V and all 11 EVC values returned. Free heap 78024, largest internal block 69632, minimum heap **16 bytes**: severe low-water mark, likely transient but cause not established, do not claim stable memory. Next targeted revision: allow observed 74-byte 2142 payload (retain validated 70-byte variant), require all 11 frames and exact sequence, decode only known first 68 data bytes after service/PID, verify actual positions/range, check complete pack sum against independently measured HV_V. Add synthetic 74-byte case with four extra bytes, short and padded final DLC, truncation/sequence rejection. No inferred meaning for extra bytes. Reassess 2104 after successful 2142 transfer; add bounded diagnostics if needed. Investigate memory low-water by boot/parse/OTA stages and avoid large simultaneous requests; keep native transport and read-only safety controls. No remote activation, disconnect vehicle before firmware update. No build started for this documentation change.


### v0.14 implementation – CI pending
Support both 70 and measured 74 byte PID 2142 responses; require full declared payload, exact ISO-TP sequence and frame count, decode only existing 34-cell offsets; synthetic tests include four nonzero trailing bytes, padded/DLC6 final, truncated/DLC5 and wrong sequence/length. The true positions and pack sum need actual readback validation. Stage heap sampling exposes minima sampled and cumulative lifetime low-water at profile load/JSON parse, LBC, webhook and OTA; it does not identify every transient allocation. Native HA webhook moves cJSON nodes rather than duplicating metadata and values, releases strings earlier, omits LBC/heap diagnostics from status payload used by webhook; profile buffer read handles allocation/read failure. No change to sensor identities, profile files, temperature offset or CAN request/flow rules; 2104 retest after successful 2142. The 16-byte low-water cause is not yet proven. No install or vehicle interaction. Release alias supplied by updated main publication workflow. CI and runtime validation pending.
