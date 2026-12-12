# Initial upstream port audit

Pinned WiCAN upstream: b44b3998f4ebf7c4b4eeb8ad12df75738de67c10. Source: https://github.com/meatpiHQ/wican-fw/tree/b44b3998f4ebf7c4b4eeb8ad12df75738de67c10

Inspected CMakeLists.txt, main/hw_config.h, main/sleep_mode.c, main/CMakeLists.txt, sdkconfig and dependencies.lock. The existing target is esp32c3, ESP-IDF 5.5.2, 4 MB configured flash; this does NOT establish the actual LILYGO flash capacity. Dependencies include mdns 1.4.0 and littlefs 1.20.4.

| Area | Finding / required change |
|---|---|
| Target | Regenerate SDK config for esp32 (Xtensa), not C3 (RISC-V). Do not carry target-specific SOC flags. |
| Build board | Add explicit LILYGO variant separate from original OBD/USB/Pro. |
| CAN | TX27 RX26. LILYGO manufacturer CAN example sets boost enable GPIO16 high and speed mode GPIO23 low. Audit all CAN initialization and mode transitions. |
| LEDs | GPIO4 WS2812, not three simple LEDs. Reusable RGB component implemented in passive firmware; full WiCAN logical event routing still pending. See [LED mapping and call-site audit](../hardware/status-led.md). Audit BLE enable pin and other original GPIO writes. |
| Voltage/sleep | Original ADC channel and divider not verified on LILYGO; disable original onboard ADC/sleep and voltage-triggered logic until hardware implemented. ECU LV_V not local VIN. |
| Storage | Verify physical flash capacity before selecting upstream partitions, filesystem and OTA layout. |
| Network | Retain Wi-Fi/MQTT, but disable remote raw CAN/ELM TX during early bench work. |
| BLE | Reconfigure for classic ESP32, verify memory/target-specific dependencies. |
| Build evidence | Separate passive ESP32 diagnostic first. Full WiCAN port still needs source adaptation, compile and bench validation. |

Manufacturer example: https://github.com/Xinyuan-LilyGO/T-CAN485/blob/arduino-esp32-libs_v3.0.1/examples/CAN/CAN.ino and pin_config.h.

Full port acceptance: pinned source plus reviewed board patch, reproducible build, correct flash manifest, no unsupported ADC or GPIO use, safe disabled active polling by default, verified USB-powered boot and Wi-Fi/MQTT bench test before separate approval for vehicle diagnostics.

## Classic ESP32 bench findings

The board readback identifies ESP32-D0WDQ6-V3 revision 3.1 and 4 MiB flash. The passive diagnostic boots over USB. Measure the transceiver supply and mode before relying on physical CAN reception.

- `main/can.c` installs the TWAI driver in `can_enable` and uses `can_send` for direct hardware transmission. All non-Pro paths from SLCAN, GVRET, ELM327, MQTT and the main TX task converge here. Force listen-only with zero TX queue in the bench variant at driver install and reject sends at this boundary, including after any protocol-driven reconfiguration.
- `main/main.c` configures the original BLE-enable strap and LED pins. Remove those GPIO accesses for LILYGO and use explicit software BLE configuration. Convert the LED call sites in `ble.c`, `comm_server.c`, `config_server.c`, `main.c` and `mqtt.c` to logical events, with independent connection state for overlapping clients.
- `main/main.c` calls `sleep_mode_init` even when sleep is configured off. Exclude the original ADC and sleep implementation from the LILYGO target and report unavailable voltage to the web, MQTT and ELM327 consumers. Check each consumer's error handling before enabling network services.
