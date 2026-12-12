# Agent instructions

Read STATUS.md, TODO.md and hardware/README.md first. Work in small, reviewable commits and record actual results with commit, toolchain version and test logs. Do not claim a build, hardware or vehicle test passed without evidence. Preserve upstream license and notices.

Safety: default to disconnected bench testing and CAN listen-only (no ACK, no application TX). No active vehicle testing without confirmed board revision, verified wiring, termination, power and explicit operator approval for that phase. No ECU coding, resets, security access, writes, actuator commands, or driving tests. For later approved diagnostic polling, allowlist read-only services/ECUs; stop on errors, unexpected bus activity, stale responses, or charging end. Do not keep vehicle ECUs awake after charging.

Public repository: never commit credentials, private network settings, VIN, registration, unredacted vehicle traces or personal data. Store raw captures locally and publish only sanitized summaries. Disable or restrict remote command interfaces before vehicle use.

Before closing a work package, update STATUS.md and TODO.md with evidence and blockers. Do not invent GPIO assignments, sensor formulas or protocol results.

## Binding porting principle (operator decision, 2026-12-12)
Port the original WiCAN firmware to the LILYGO PCB; do not redevelop CAN, ELM327, ISO-TP, AutoPID or the vehicle-profile system. Retain the original implementation wherever possible. Only change board/target dependencies, explicit requested optimizations, HA compatibility, and necessary read-only safety controls. No further separate vehicle-test firmware. Validate changed hardware-dependent paths and retain known-good v0.04 as rollback; building is not authorization to flash or activate polling. Start with the validated SOC profile, then extend through original configuration files, not a new binary for every PID.

## Firmware delivery (operator requirement)
After every successful firmware build, retrieve the exact OTA application binary from the corresponding CI artifact, verify its SHA256 against SHA256SUMS, and provide a direct download link to the individual versioned .bin file (not only the ZIP or CI page). Clearly distinguish the OTA application binary from bootloader/partition files. If extraction or verification is unavailable, state that explicitly; never invent a download link.

## Test progression (operator decision, 2026-12-12)
The operator reports the prior isolated CAN bench test completed. Do not repeat an unchanged test solely by habit. Distinguish previous evidence from validation of new changes. Subsequent explicitly approved stationary vehicle diagnosis starts with the existing read-only SOC-only profile and the existing safety conditions. No driving or unattended tests; disconnect on faults. Prioritize original communication; no separate test firmware or unrelated modifications.

## Next investigation: OTA reliability (operator request)
Read [OTA diagnosis and recovery notes](docs/ota-diagnosis.md) before further firmware work. Investigate interrupted upload, rollback confirmation timing and runtime heap/Wi-Fi evidence first, with adapter disconnected. Preserve original communication paths. For next necessary build use persistent ccache and profile container initialization; retain tests, checksum and symbols. Do not claim a new build is necessary before evidence.


## Functional reference: original WiCAN OBD V2.10 (operator decision, 2026-12-12)

Use WICAN_V210 (hardware ID 1, original WiCAN OBD V2.10) as the functional reference instead of WICAN_V300 (hardware ID 2). The pinned upstream repository meatpiHQ/wican-fw and commit b44b3998f4ebf7c4b4eeb8ad12df75738de67c10 remain unchanged. Preserve LILYGO as its own target (WICAN_LILYGO / hardware ID 5, IDF_TARGET=esp32); do not identify the LILYGO as an original C3 device or replace its GPIO map, power/mode handling or partition layout. Upstream V210 and V300 share the native CAN, ELM327, ISO-TP, AutoPID, profile and OTA implementations. V210 disables voltage-based sleep initialization and reports battery voltage unavailable; use this as the reference for LILYGO without unverified ADC hardware. Audit existing hardware-specific branches in main/main.c, main/sleep_mode.c, main/hw_config.h and associated overlays, retaining only necessary board adaptations and previously approved features/safety constraints. Do not copy the V210 GPIO or C3 build configuration. Keep existing CAN communication and the read-only vehicle test constraints. Do not combine this reference audit with unrelated changes. AP18 OTA/HTTP diagnosis remains priority; do not trigger a new firmware build solely for this documentation change. Record the actual source differences and tests before claiming the transition implemented.


## Online firmware update (operator decision)
Use native ESP-IDF esp_https_ota with fixed GitHub Releases channel and version check / explicit install UI; see docs/online-ota.md. Keep CAN unchanged. Publish exact CI-verified build automatically per the release policy below; do not mark pending image valid before local initialization. Initial bootstrap USB while disconnected. Persistent ccache; keep verified individual BIN and symbols.


## Dual OTA update (operator decision)
Retain native GitHub HTTPS OTA and add local raw BIN update using esp_http_server and native esp_ota_* API, no multipart, common exclusive update state, image/target/version/size/SHA256 checks, bounded timeouts and rollback. See docs/online-ota.md. Do not alter CAN. Verify disconnected before device/vehicle acceptance.


## Automatic GitHub release publication (operator decision)
Successful CI on lilygo-wican-port now automatically triggers the default-branch Publish verified LILYGO OTA release workflow. The manual workflow remains as a recovery path. Only exact same-repository branch builds with all jobs successful are eligible. Verify manifest, SHA256, ESP32 image header, LILYGO project identity, version and partition size. Publish both wican-lilygo-ota.bin and wican-lilygo-update.json as immutable latest release, never replace an existing version or promote an older version. Increment PROJECT_VER for every changed firmware release. CI success does not imply hardware, OTA or vehicle acceptance; release notes state this. This supersedes previous manual publication approval, not the requirement for disconnected testing or explicit manual installation. No automatic device installation or CAN changes. Bootstrap existing successful v0.10 run 49027496623 through the workflow push on main.


## v0.11 OTA diagnostics and corrected optional profile (operator request)
Manifest check now uses https://raw.githubusercontent.com/alexseuf/wican-kangoo-ze33/ota-manifest/latest.json; main publication workflow updates it from verified latest release. Firmware BIN still uses native esp_https_ota with TLS verification and GitHub Releases. /firmware and UI diagnostics include HTTP status, observed Location headers, TLS error/flags/API result, sampled heap and largest block, received/expected bytes. Sampled minimum is not exact allocator low-water mark; TLS/HTTP failure cause not yet proven. Local raw BIN path retained. Corrected ten-value profile downloadable from /kangoo-profile.json and release asset kangoo-ze33-v011-car-data.json. Based on upstream PR #946 (HV_V *0.5, 200–480 V) and #481 (HV_AV available discharge energy in kWh), needs vehicle verification; preserve existing nine-value file and saved configuration, import only deliberately. Dashboard source updated; live HA metadata not changed. No changes to CAN path, no vehicle tests or installs. CI/publication pending.


## v0.12 experimental Kangoo LBC profile
Sources: OVMS renault_kangoo_polls and IncomingLBC in vehicle_renaultzoe.cpp; WiCAN PR #1055. Keep ten-value v0.11 profile unchanged. Optional separately named 96-cell profile downloaded from /kangoo-cells.json or CI asset. Native ELM327 flow control, original parser and expression evaluator reused. Scoped AutoPID-owner read-only LBC requests 2104/2141/2142 on 79B, FC bound to initial request ID; no additional write services or remote TX. Native group responses checked for positive service, PID, full length and sequence; strict padded eight-byte frame assumption pending vehicle validation. One request per group per >=60 seconds; retain 1 mV precision, snapshot count includes all enabled parameters; summary only all 96 numeric values with both group timestamps fresh and within 10 seconds. Four Kangoo temperatures use OVMS raw value, not Zoe offset; provisional. Inverter temperature PID identified but formula not yet independently verified; defer. Dashboard source template only, no live HA mutation. Memory and OTA integration must be measured disconnected before explicit stationary diagnosis. No automatic profile import or vehicle polling. CI and hardware validation pending.


### v0.12 completion before publication
OVMS Kangoo EVC decoder case 0x33F6 explicitly subtracts 40 from CAN_BYTE(0) and skips raw zero. Added INVERTER_TEMP PID 2233F6, B4-40, min -39 rejects raw 0, max 215 follows byte encoding; 60s. The four LBC temperature values remain provisional raw OVMS mapping. Individual LBC values now expire at 75s in the HTTP/webhook snapshot even if polling stops, in addition to immediate invalidation on failed group. Summary requires both complete fresh groups. Live HA dashboard not installed, entity IDs are anticipated. Initial build 49031895352 superseded before release; new build with same unpublished v0.12 is the intended release. No vehicle requests made.
