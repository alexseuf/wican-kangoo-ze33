# WiCAN port

Reference: https://github.com/meatpiHQ/wican-fw/tree/b44b3998f4ebf7c4b4eeb8ad12df75738de67c10

Upstream CMakeLists.txt selects WICAN_V300 (original C3) by default; main/hw_config.h selects original OBD TX=0 RX=3 standby=6 and simple LEDs. Pro uses a different hardware path. Neither can be flashed unchanged onto classic ESP32 LILYGO.

Audit target-specific sdkconfig, partitions, TWAI, BLE, ADC calibration/sleep, CAN transceiver power, LEDs and OTA. Make a separate LILYGO board definition, not an unconditional replacement of upstream GPIOs. Manufacturer CAN example uses GPIO16 HIGH and GPIO23 LOW; actual V1.1 electrical confirmation is pending. Start with passive standalone diagnostic, not full firmware. See [port audit](port-audit.md) and [Windows handoff](../docs/windows-handoff.md). The separate passive build workflow is configured; full WiCAN port not yet built.
