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
