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

- [Passive CI run 48962766511](https://github.com/alexseuf/wican-kangoo-ze33/actions/runs/48962766511) passed at `733e43f`. Verified the downloaded ZIP digest, file checksums and ESP32/4 MiB manifest. Repaired the Windows Xtensa extraction using a short build path and successfully rebuilt the passive project locally with ESP-IDF 5.5.2.
- The [LILYGO WiCAN port branch](https://github.com/alexseuf/wican-kangoo-ze33/tree/lilygo-wican-port) contains the pinned upstream patch and its CI workflow. Build iterations fixed the hardware label, a legacy UART timeout cast and RGB dependency discovery. Linking then exposed an ESP32 IRAM overflow. Flash-backed Wi-Fi paths resolved the IRAM overflow. A board-specific partition table provides two 0x1c0000 OTA slots in 4 MiB. The passive diagnostic remains installed on the board.

- [WiCAN CI run 48965135922](https://github.com/alexseuf/wican-kangoo-ze33/actions/runs/48965135922) passed at `e21740e` with ESP-IDF 5.5.2. Verified artifact 16612319607, the ZIP digest and the per-file SHA-256 checksums. The manifest contains the bootloader, partition table, OTA initialization data and a 1,783,456-byte application with 51,552 bytes free per OTA slot. Full WiCAN flashing and bench verification await explicit approval.

## WiCAN on the USB bench — 2026-12-12

- Flashed the approved `e21740e` CI image from artifact 16612319607 with esptool 4.11.0 over COM3. esptool verified all four manifest regions, including OTA initialization. ESP-IDF 5.5.2 booted the WiCAN LILYGO app with its 4 MiB layout on USB power. The first boot initialized LittleFS. A second boot mounted it successfully and initialized Wi-Fi without a reset loop.
- Windows detected the board's access point, associated and received HTTP 200 from the WiCAN page. `/check_status` reported onboard voltage as `N/A`, as expected. The previous Windows WLAN connection was restored after the test. MQTT still needs station-mode network access and a reachable bench broker. CAN/OBD remained disconnected throughout.

- Station WLAN configured on the USB bench and the WiCAN status endpoint verified from the LAN. MQTT was enabled for a local anonymous broker with CAN transmit disabled. The broker was unreachable from the bench PC during the connection check, so MQTT delivery remains unverified.

- After switching to the local broker's wired interface, verified WiCAN's retained `online` status using an anonymous MQTT subscription. This confirms broker connectivity on the USB bench. Vehicle telemetry and stale-data behavior remain unverified.

- Isolated CAN bench: the MKS CANable v1.0 reported gs_usb software version 2 and Loopback support. At 500 kbit/s, sent one synthetic standard-ID data frame with hardware loopback enabled. CANable returned its USB echo and internal RX, and the separate LILYGO returned one matching frame over TCP SLCAN in listen-only mode. This verifies physical reception independently of the USB echo. The reported bench resistance was 120 ohms with the CANable termination jumper fitted. Full termination, LED observation, MQTT frame delivery and vehicle behavior remain separate checks.

- End-to-end USB bench RX passed: at 500 kbit/s the MKS CANable sent one synthetic standard CAN frame (ID 0x555, DLC 4, CA FE 12 0D) in hardware loopback. The LILYGO was in listen-only mode with remote CAN TX disabled. The same ID, DLC and payload arrived independently over TCP SLCAN and as a fresh MQTT RX message on the local broker. CANable stopped after the test. No vehicle was connected.

- AP07 first vehicle capture completed with operator approval on 2026-12-12. The operator confirmed that the LILYGO was connected to the stationary Kangoo and the CANable had been removed. The LILYGO was configured for 500 kbit/s listen-only with MQTT CAN TX disabled. A receive-only subscriber captured 1,767 MQTT RX messages containing 7,797 CAN frames across 7 distinct identifiers in 30 seconds. Raw data stays local. No CAN requests were issued. This confirms passive reception and MQTT forwarding, without validating signal decoding or frame completeness.

- AP08 offline review: the checked-in official profile matches the pinned upstream source and merged entry, including all ten UDS read commands and formulas. No matching positive response signature was found in the passive vehicle capture. The profile lacks a specific ECU address, and upstream AutoPID lacks sufficient response identity and data length checks for this use. The profile remains unloaded, and no active requests were sent.

- Added and ran offline SoC decoder tests with synthetic positive, wrong ECU, wrong DID, negative, truncated, multi-frame and out-of-range responses. The EVC address pair remains a candidate for this vehicle until a controlled validation. No transport or active polling was enabled.

## Home Assistant — 2026-12-12

- Created and read back the initial Kangoo Z.E. 33 dashboard with six views, using available evcc entities and explicit pending placeholders for missing WiCAN measurements. Export stored in dashboard/kangoo-ze33.json. Visual rendering not independently tested.
- Checked canonical MeatPi integration repository (meatpiHQ/ha-wican), local push via HTTP webhook with AutoPID. Marketplace custom repository registration blocked by its mandatory first-run warning (operator acceptance pending). No integration installed and no HA restart performed. AutoPID and live decoded vehicle data remain unverified. No vehicle requests or firmware changes made by this dashboard task.

- USB bench OTA passed with OBD disconnected. Uploaded the existing verified WiCAN LILYGO app through its normal HTTP firmware form. The first upload switched from OTA slot 0 to slot 1 as verified over serial, although the client did not receive confirmation. A second upload in smaller chunks returned HTTP 303, booted slot 0 again and preserved the stored WLAN, MQTT and passive CAN configuration. Both slots used the same application image. Rollback after a bad image was not tested.

- Built a temporary ESP-IDF 5.5.2 SoC probe locally. With OBD disconnected, uploaded it to OTA slot 1 and observed `LISTEN_ONLY; waiting for one SOC command` at 115200 baud. The serial trigger was not sent. The WiCAN application remains in slot 0. No active vehicle request has been performed.

- First approved active AP08 check: the USB-triggered single-shot probe sent one physical UDS ReadDataByIdentifier request for EVC SoC on the parked Kangoo. It accepted a matching standard ISO-TP single-frame response and decoded a plausible state of charge, then reported `LISTEN_ONLY; single request consumed`. No retry or automatic polling ran. No raw vehicle data was published. The displayed vehicle SoC and the other profile signals remain to be independently compared.

- The operator confirmed that the first single-shot SoC value agreed with the vehicle display. This validates the tested EVC SoC DID and conversion for that one observation. The production WiCAN variant remains listen-only, with general CAN transmit and AutoPID polling disabled.

## Home Assistant registration and status-only firmware — 2026-12-12

- Marketplace warning accepted by operator; official WiCAN integration installed at revision f7f0b20, Core restarted by operator, config entry created and loaded. Seven initial diagnostic entities created; diagnosis view extended with router reachability and actual WiCAN entities. Webhook registration succeeded on retry, confirmed by operator's /api/webhook screenshot. Device is disconnected from vehicle and running WiCAN-LILYGO (upstream b44b399-dirty, silent/SLCAN). The exact flashed port revision is not identifiable from its old version fields. No live telemetry received yet.
- Found two independent blockers in the pinned firmware: AutoPID-only task creation and HTTP-only webhook POST. Added status-only webhook overlay on port branch at 5b47c95a7548a3798005a0463713f1ba27347cfc. Includes verified-TLS transport design, build identity and OTA slot, uptime, status API credential redaction; does not change listen-only CAN or enable AutoPID. Build run 48979606638 started, not yet confirmed at time of this record. No new firmware flashed and no additional CAN requests performed. See firmware/status-webhook/README.md on port branch. SoC transport remains open pending separate controlled validation.

## Status firmware build repair and WLAN RSSI

- Run 48979606638 failed compiling lilygo_webhook.c: esp_http_client.h not found. Port commit 38c0ab4900a60d3f8463968f5ebcb5a4d6a3b847 declares explicit ESP-IDF component dependencies and samples actual station RSSI in dBm, sent as adapter telemetry via the WiCAN webhook dynamic sensor envelope. No CAN transmit changes. New build run 48980217053 in progress at verification; profile checks passed. No firmware flash or runtime validation yet.
- Home Assistant template helper sensor.kangoo_wlan_signalstarke created and read back as unavailable, with signal_strength/measurement/dBm metadata. It selects a unique WiCAN RSSI source and checks numeric range and last report age (<60 seconds when evaluated). Dashboard storage write and readback verified: diagnostic RSSI tile and history view 24-hour ApexCharts line with fixed -100 to -30 dBm scale. Actual incoming telemetry, helper freshness under disconnect, recorder history and chart rendering still require bench verification.

## v0.01 OTA and local HA telemetry verified; v0.02 candidate

- Build 48980217053 passed at 38c0ab4; app 0x1bcd50 bytes, 0x32b0 free in each 0x1c0000 OTA slot. Operator uploaded OTA app with vehicle disconnected and confirmed running v0.01, exact commit, ota_1, valid RSSI and password-free /check_status output. Local HA webhook verified after manual LAN URL registration; external HTTPS failed ESP_ERR_HTTP_CONNECT despite valid time. HA re-registration had overwritten the local URL once. Subsequent local posts succeeded and actual WiCAN RSSI, uptime and WLAN status were received. HA numeric voltage sensor rejected N/A. No active vehicle testing occurred in this phase.
- RSSI helper now explicitly uses the discovered WiCAN RSSI entity and age check; actual valid readings confirmed, latest -59 dBm at 14:55 local time, 2026-12-12. No fabricated values.
- v0.02 candidate committed on port branch at ec274590a3bd7bd23a19d8910de7c12e254e7cfb. Preserves configured RFC1918 HTTP webhook URL against same-token HTTPS re-registration, supports explicit replace_url override, sends null instead of nonnumeric battery voltage, updates cache conditionally under lock. Integrated guarded passive EVC SoC request/response observation with bounded timeout and sample age. No CAN transmit, no autonomous polling. Host regression tests and build run 48982335227 pending. Physical active SoC transport remains open; bench verification required before approval of new active vehicle test. No partition changes.

## v0.02 OTA and Home Assistant verification — 2026-12-12

- CI run 48982335227 succeeded at ec274590a3bd7bd23a19d8910de7c12e254e7cfb. Operator reported OTA installation complete. HA integration diagnostics independently confirm firmware 0.02, exact port commit and successful coordinator updates, with real RSSI (-58 dBm) and uptime (40 s) at 15:21:11 local time. Numeric voltage sensor now updates as unknown; previous N/A errors stopped before the reboot (last occurrence 15:20:14 local). No vehicle telemetry or active CAN test in this phase.
- Reloaded the WiCAN config entry successfully. A fresh uptime update was observed at 15:21:42; registration retries reported connection resets and a duplicate dynamic RSSI entity ID warning/error in the installed HA integration. Direct adapter URL and successful registration preservation still need explicit verification; continued reception alone does not establish that the preservation policy was exercised. Do not claim those integration warnings are fixed. No global HA network settings changed.
- RSSI recorder history confirmed real values from v0.01 before OTA, and v0.02 sensor updates confirmed. Next: verify current /api/webhook host and counters, then guarded active single-shot SoC transport on isolated bench. Keep CAN passive until approved test phase.

## Webhook policy accepted; HA lifecycle correction prepared

- Operator replayed an HTTPS registration for the same webhook path against v0.02 and received local_url_preserved=true. HA continued receiving real uptime. The local URL preservation test passed. RSSI remained stale after integration reload; a duplicate dynamic unique ID was reported. Source inspection at installed f7f0b20 identifies an untracked dispatcher listener and shared mutable PID registry.
- Prepared a revision-checked local patch generator and lifecycle regression checks under homeassistant/ha-wican-fix. GitHub connector cannot create forks; upstream repository reports no license, so no complete upstream copy is redistributed. No HA Python file changed or Core restarted. Run tests and install locally, then verify restart/reload and stable entity IDs. No firmware changes.
