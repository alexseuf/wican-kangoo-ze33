# Passive CAN diagnostic

Standalone classic ESP32 ESP-IDF 5.5.2 project, not the complete WiCAN port. Manufacturer CAN example confirms GPIO27 TX, GPIO26 RX, GPIO16 boost enable HIGH, GPIO23 speed mode LOW. Actual V1.1 electrical behavior must be verified on an isolated bench. The firmware runs exclusively in TWAI listen-only with zero TX queue, no TX or ACK. Serial console 115200 baud. It reports the first 20 frames and every 100th thereafter plus cumulative counters every 5 seconds; not a full capture.

## Build
Use ESP-IDF 5.5.2 terminal, then from this directory run:
```sh
idf.py set-target esp32
idf.py build
```
The separate GitHub Actions workflow builds an artifact with a flash manifest and SHA256 hashes. Check run result before using.

## Flash
See [Windows handoff](../../docs/windows-handoff.md). Board must be disconnected from vehicle and CAN wiring. Verify actual flash capacity with esptool and preserve original flash before any write. Explicitly approve flash after reviewing detected port, chip, flash size and artifact. Do not erase entire flash by default. Use a known USB data cable and verify USB 5 V operation. No active vehicle testing permitted in this phase.

A bench CAN sender must have a separate ACK-capable receiver and proper termination. A passive listener does not ACK. Do not publish unredacted vehicle traces.

## RGB status

GPIO4 WS2812: blue = running, yellow pulses = recent CAN RX. The full WiCAN port will also use green for connected clients; passive firmware has no such clients. See [LED documentation](../../hardware/status-led.md).
