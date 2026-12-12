# Status — 2026-12-12

- Repository initialized with GPLv3. Upstream WiCAN source and official Kangoo profile inspected; reference commit b44b3998f4ebf7c4b4eeb8ad12df75738de67c10.
- Manufacturer T-CAN485 pin configuration located: TX GPIO27, RX GPIO26, mode GPIO23, boost enable GPIO16, WS2812 GPIO4. Supplied photographs identify actual PCB as XY_32_CAN+RS485 V1.1 (2024-4-25); rail enable/polarity and flash size not yet verified.
- Official Kangoo baseline profile copied unchanged, not tested here.
- Zoe PR #1055 identified as open; reports 96 cell voltages and 12 module temperatures on Zoe R90/R110, not Kangoo. Its author reports ~90 s for a full scan on WiCAN OBD; do not assume two physical transactions for an entire automatic scan.
- Added first standalone passive ESP-IDF diagnostic source and offline profile checks. No build or real hardware test yet.
- Added project motivation (original hardware unavailable at project start), detailed OBD wiring diagram and USB/alternative power-supply documentation. Hardware remains provisional; termination measurements are now recorded.
- Front/rear photos inspected; CAN terminal order documented. Full-board photo upload remains pending; two annotated detail crops of the CAN termination modification have now been committed.
- CAN termination: operator removed the 121-marked resistor; reported CAN_H–CAN_L resistance changed from 135 ohms to 70 kilohms. DC termination removal verified by reported measurement; powered CAN behavior and shorts to ground remain untested. Annotated before/after crops and reference photograph in hardware/termination.md.
- Power analysis: operator reports regulator marking AS3G5A, consistent with MT1471 in older schematic. Reference limits: 16 V operating, 17 V absolute maximum, possible 16 V input capacitors; V1.1 ratings/power path remain unverified. Operator has not observed more than 14 V so far. Planned later OBD-powered test after functional USB-powered software, with LV_V logging and independent supply measurements; no direct OBD feed approved or tested. See hardware/dc-dc-analysis.md and hardware/power-supply.md.
- Inspected upstream dependency lock (ESP-IDF 5.5.2, C3 target) and manufacturer CAN example (GPIO16 HIGH, GPIO23 LOW). Added initial port audit, updated passive diagnostic with manufacturer GPIO setup and bounded serial output, configured separate firmware CI and Windows Codex/OpenClaw handoff. No firmware CI result or hardware test confirmed at commit time. Existing profile CI had successful runs.
- Passive ESP32 firmware CI succeeded at commit 20f52cb (run 48957087682). Added GPIO4 WS2812 RMT component, blue power/yellow RX in passive firmware, green connection mapping for later WiCAN port, and mapping tests. New RGB build and physical LED test not yet verified at commit time. Full upstream event integration remains pending.
- Next: verify power path and remaining continuity checks; audit upstream hardware dependencies; compile passive diagnostic independently before any vehicle connection.

Passive diagnostic build succeeded before RGB change; no full WiCAN port or MQTT deployment exists yet. Physical flash and bench tests remain open.

## Windows bench preparation — 2026-12-12

- The passive ESP32 RGB build and RGB mapping test passed in [GitHub Actions run 48957472308](https://github.com/alexseuf/wican-kangoo-ze33/actions/runs/48957472308) at commit `4b91cdc2542b44acd3f07ac56bf7fdec0f1a5c3c` using ESP-IDF 5.5.2. Downloaded artifact 16609882200 and verified the GitHub ZIP digest and all five SHA-256 entries. Its manifest targets classic ESP32 with a 2 MB image configuration. The physical flash capacity is still unknown.
- Windows enumerated a WCH CH9102 USB UART on COM3. esptool 4.11.0 and Windows SerialPort both returned access denied opening it. Chip and flash IDs, original flash backup, write approval, passive boot and serial output are pending. No firmware was written and no vehicle CAN queries were sent.

## USB bench validation — 2026-12-12

- With local device access enabled, esptool 4.11.0 identified the USB-only board on COM3 as ESP32-D0WDQ6-V3 revision 3.1 with 4 MiB physical flash. Read all 4,194,304 bytes before writing and recorded the SHA-256 locally.
- With explicit approval, flashed the three ranges from the verified run 48957472308 manifest. esptool verified each written range. At 115200 baud the ESP-IDF 5.5.2 application reported `LISTEN_ONLY 500000; no ACK or transmit` followed by three `STATUS frames=0 state=1 rx_missed=0 rx_overrun=0 bus_errors=0` messages on USB power with CAN disconnected.
- The boot log confirmed 4 MiB physical flash and a 2 MiB image header. The passive project's defaults now select 4 MiB for fresh builds. Physical LED behavior, CAN transceiver supply and isolated CAN reception still need bench verification.

## v0.08 boot investigation — 2026-12-12

- The operator captured a successful read of /check_status showing v0.07 (63134b21d86e0bc3ef6fed70cdbd20284eab12ba) running from ota_0 at 35 seconds uptime. It reported one accepted AutoPID request and one matching response, 42,842 received frames, zero TWAI bus errors and zero TX failures, with RX queue losses present.
- A later read-only /check_status request from the Windows workspace returned curl error 56 (connection reset). The successful v0.07 sample establishes which image was running at that moment. The OTA outcome and the cause of the intermittent HTTP failures remain open.
- Verified that the downloaded v0.08 app has the SHA-256 published in [firmware build 49020514734](https://github.com/alexseuf/wican-kangoo-ze33/actions/runs/49020514734) for c8f3880364b383750b9dea624f47cfca56f326cd. App size 1,285,552 bytes. SHA-256 767c9fd32e6aa23c64b62faa2a846d681bb7434a4b7f63f326a633e7e051d9ba.
- COM3 was enumerated. Boot capture and readout of the on-device partition table and OTA metadata await confirmation of physical CAN/OBD disconnection. No reboot, flash write or new build was performed in this investigation.

### Isolated USB recovery

- With vehicle CAN and OBD disconnected, a COM3 boot capture at 115200 baud showed POWERON_RESET after the deliberate RTS reset, v0.07 (ELF prefix 07ae758fc) booting from 0x10000 (ota_0), and normal heap initialization. No panic, watchdog or backtrace in the capture. The reset reason describes the deliberate reset.
- The on-device partition table matched the v0.08 build byte for byte. OTA data held one CRC-valid entry (sequence 1, VALID) for ota_0. The second sector was erased. In ota_1 the v0.08 header and ELF fingerprint matched the CI BIN. The byte comparison first diverged at offset 0x2ffb9 and the remainder of the sampled region was erased. This establishes an incomplete OTA transfer and no committed slot switch in the captured state. The original cause of the transfer interruption remains unknown.
- Through COM3, esptool wrote and verified the exact CI binary in ota_1 at 0x1d0000. It then wrote and verified the second OTA metadata sector at 0xe000 with sequence 2 and state NEW. The original ota_0 image, first OTA record, partition table, and configuration and filesystem sectors were outside both write ranges. No full erase or new build. Raw serial and flash dumps remain local.
- The post-write serial boot showed POWERON_RESET, v0.08 booting from 0x1d0000, ELF prefix 53ab888b0, and a successful LittleFS mount. Heap initialization listed regions of 6, 139, 14, 111 and 48 KiB (rounded, different heap capabilities). Runtime free heap was not available via the captured logs or status fields. No watchdog, panic or backtrace appeared in the 45-second capture, so no ELF download or address decoding was needed.
- Of six reads per endpoint, /check_status and /autopid_data each returned HTTP 200 five times and connection reset once. The successful status reads identified v0.08 in ota_1, with uptime rising from 11 to 28 seconds and RSSI from -80 to -82 dBm. AutoPID returned an empty object. With OBD disconnected, the saved AutoPID configuration still initiated requests. ECU remained offline, RX stayed at zero, no RX queue losses were reported, and the TWAI bus error counter increased from 2,338 to 138,537. No vehicle requests were performed. HTTP reliability and CAN behavior on a connected vehicle remain unverified.

## OTA interruption and rollback review (2026-12-12)

Codex local recovery record on lilygo-wican-port commit 6d36147cb5c8c38444e950c203c5e7cec95b41d7 establishes that v0.08 OTA was incomplete: ota_0 remained v0.07 with CRC-valid sequence 1 / VALID; second OTA metadata sector erased; ota_1 matched v0.08 until first mismatch at offset 0x2ffb9, with remainder of sampled region erased. No committed slot switch. USB recovery subsequently verified v0.08 in ota_1 and selected sequence 2 / NEW; v0.08 booted and mounted LittleFS. Five of six HTTP reads per endpoint succeeded; one reset per endpoint. Original transfer interruption cause remains unknown.

Verified source findings at upstream b44b3998f4ebf7c4b4eeb8ad12df75738de67c10:
- main/config_server.c upload_post_handler: esp_ota_begin uses OTA_SIZE_UNKNOWN; a non-timeout receive failure in the main loop returns without esp_ota_abort. Timeouts retry without a total deadline. Flash-write and final receive failures do call abort. Multipart parsing uses fixed/unbounded searches and assumes first chunk contains headers; review actual received lengths, boundary fragmentation, exact image length and cleanup on every failure. esp_ota_end and esp_ota_set_boot_partition are called in order only on success. Abort releases OTA resources, not necessarily an INVALID slot state. Do not select or invalidate the running known-good image.
- main/main.c app_main calls esp_ota_mark_app_valid_cancel_rollback before config_server_start and CAN initialization, ignores result. Review deferring confirmation until local initialization/health criteria succeed; do not make vehicle ECU availability a condition. Verify effective rollback support in the installed bootloader, rather than assuming app sdkconfig proves it.
- Read-only diagnostics should report reset reason, running/configured slot, image state and OTA result, expected/written bytes, free/minimum heap and largest allocatable internal block. No credentials or raw dumps in GitHub.
- Capacity comparison: original ESP32-C3 WiCAN 400 KiB SRAM, 4 MiB flash, original partition table 1740 KiB per OTA slot; LILYGO classic ESP32 520 KiB total SRAM, 4 MiB flash, 1792 KiB per slot. Total SRAM is not runtime free heap; investigate memory capabilities/fragmentation and Wi-Fi stability (RSSI -80 to -82 dBm in recovery sample). v0.08 enlarges RX queue from 5 to 256; estimate allocation using actual sizeof(twai_message_t) and measure, not assume shortage. Flash partition capacity sufficient for ~1.286 MB app.
- Next necessary build: persistent ccache and profile build stages; preserve regression checks, SHA256, exact version metadata and ELF/map. v0.08 CI log showed ~78 s container initialization, ~69 s source/build, ~3 s size reports, total ~159 s. Optimize independently of firmware behavior.

Do not commission a new build merely on suspicion. First investigate current intermittent HTTP/OTA transport failure disconnected; distinguish confirmed findings from hypotheses. If a patch is necessary, keep OTA robustness isolated from CAN/ELM327/ISO-TP/AutoPID/profile functionality. Operator has requested Codex discover this task automatically through AGENTS.md. No vehicle polling while investigating.

### Passive startup configuration

- With vehicle CAN and OBD disconnected, backed up the device configuration locally, set CAN mode to silent/listen-only and protocol to SLCAN, and disabled MQTT-to-CAN transmission. WiCAN returned HTTP 200 on saving and rebooted. The complete configuration readback matched the submitted settings. The AutoPID profile was left stored.
- Four status reads from 11 to 23 seconds after reboot showed v0.08 in ota_1, silent/SLCAN, ECU offline, zero TX attempts and accepted transmissions, and zero TWAI bus errors and RX losses. This verifies passive startup on USB. Passive vehicle reception and any later active read-only test remain pending.

### Passive reception with OBD connected

- After the operator reported connecting OBD, sampled the v0.08 status six times over 18 seconds using only existing read-only HTTP endpoints. The CAN receive count increased from 15,597 to 32,165. TX attempts, TWAI bus errors, RX missed and RX overrun stayed at zero. Both endpoints returned HTTP 200 on all six reads. No active vehicle diagnosis was performed.

### Approved stationary SoC test stopped on HTTP loss

- Operator separately approved read-only diagnosis and confirmed the Kangoo was stationary. The live configuration selected the SoC-only profile, with standard PIDs disabled and ECU request 222002 (service 22; request ID 0x7E4 and response ID 0x7EC).
- WiCAN accepted the configuration change to normal/AutoPID with HTTP 200. Status became unreachable immediately afterward, so the active test stopped without a verified CAN request, response or SoC value. The operator was asked to disconnect OBD. Several restore attempts encountered transport errors; WiCAN then acknowledged the saved silent/SLCAN configuration. A separate status read confirmed v0.08 back in silent/SLCAN at 12 seconds uptime with zero TX attempts since reboot. Keep the vehicle disconnected for HTTP/OTA transport diagnosis before retrying active polling.

### Isolated network comparison

- With OBD disconnected and v0.08 in silent mode, sampled Windows-to-adapter HTTP and ICMP, and Windows-to-router ICMP, in parallel. Adapter HTTP succeeded 27/30 times, with three timeouts. Adapter ICMP succeeded 24/30 times and router ICMP succeeded 29/30. The adapter showed -84 to -75 dBm. Uptime advanced from 1:20 to 2:32 across the failures, with no reset apparent. The concurrent COM3 listener captured no lines, so it could not identify a WLAN event or reason.
- Loss affects the network path to the adapter as well as HTTP. A fault confined to an endpoint or a reboot does not explain the sampled losses. Poor adapter WLAN signal is a suspect; exact AP association, root cause and contribution to the original OTA interruption remain unverified. Next compare the same measurements with the adapter close to the upstream access point, with OBD disconnected and without modifying firmware.


## Functional reference: original WiCAN OBD V2.10 (operator decision, 2026-12-12)

Use WICAN_V210 (hardware ID 1, original WiCAN OBD V2.10) as the functional reference instead of WICAN_V300 (hardware ID 2). The pinned upstream repository meatpiHQ/wican-fw and commit b44b3998f4ebf7c4b4eeb8ad12df75738de67c10 remain unchanged. Preserve LILYGO as its own target (WICAN_LILYGO / hardware ID 5, IDF_TARGET=esp32); do not identify the LILYGO as an original C3 device or replace its GPIO map, power/mode handling or partition layout. Upstream V210 and V300 share the native CAN, ELM327, ISO-TP, AutoPID, profile and OTA implementations. V210 disables voltage-based sleep initialization and reports battery voltage unavailable; use this as the reference for LILYGO without unverified ADC hardware. Audit existing hardware-specific branches in main/main.c, main/sleep_mode.c, main/hw_config.h and associated overlays, retaining only necessary board adaptations and previously approved features/safety constraints. Do not copy the V210 GPIO or C3 build configuration. Keep existing CAN communication and the read-only vehicle test constraints. Do not combine this reference audit with unrelated changes. AP18 OTA/HTTP diagnosis remains priority; do not trigger a new firmware build solely for this documentation change. Record the actual source differences and tests before claiming the transition implemented.

Reference selection documented; implementation audit pending. No firmware or workflow changes in this commit.
- After the operator reported improved placement, repeated the same disconnected test. Adapter HTTP improved to 29/30 (one timeout), adapter ICMP remained 24/30, and router ICMP remained 29/30. RSSI ranged from -86 to -70 dBm and uptime advanced from 6:57 to 8:07. COM3 emitted no lines. HTTP improved in this sample, but packet loss persisted and the associated mesh access point was not identified.

### COM3 capture of stationary SoC retry

- With the operator confirming the vehicle was stationary and requesting the retry, captured UART0 at 115200 baud during activation of the existing SoC-only AutoPID profile. The configuration save returned HTTP 200 and a subsequent status read failed, triggering immediate restoration of silent/SLCAN and a request to unplug OBD.
- COM3 showed v0.08 booting from ota_1, AutoPID processing local ELM initialization responses (OK), and software resets consistent with the save/reboot path. The captured output contained no logged PID request, matching ECU response, watchdog, panic or backtrace. This does not establish whether a request reached the bus. A separate status read verified silent/SLCAN at 11 seconds uptime and zero post-reboot TX attempts. No SoC value was verified. The private serial capture stays local.

### Timed COM3 check and AutoPID MQTT dependency

- Operator approved a short repeat on the stationary vehicle. Before activation, incoming CAN frames increased in silent mode and TX attempts stayed at zero. WiCAN acknowledged activation. The capture ran with a 20-second observation window before passive restoration, without requiring HTTP status during that window.
- COM3 recorded AutoPID task entry and local ELM initialization. No PID request, ECU response, polling-loop entry, panic or watchdog was logged. The running configuration had MQTT enabled. The native AutoPID task waits for mqtt_connected() after local ELM initialization and before starting its polling loop. The capture is consistent with that wait. Broker connection state was not independently verified. An isolated comparison with MQTT disabled is the next way to test this hypothesis.
- WiCAN acknowledged the passive save and COM3 subsequently confirmed silent/SLCAN loaded on reboot. The operator was asked to disconnect OBD at the end of the window. Raw serial output remains local.
