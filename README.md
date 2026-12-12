# WiCAN Kangoo Z.E. 33 / LILYGO T-CAN485

Independent GPLv3 project to port WiCAN to the classic ESP32-based LILYGO T-CAN485 and read Renault Kangoo Z.E. 33 battery telemetry during charging over local Wi-Fi/MQTT. This is not an official MeatPi product.

## Status
Development only. No firmware has yet been built, flashed or validated on a vehicle. See [STATUS](STATUS.md), [TODO](TODO.md) and [AGENTS](AGENTS.md).

- [Hardware and OBD wiring](hardware/README.md)
- [Firmware port notes](firmware/README.md)
- [Vehicle profiles](vehicle_profiles/README.md)
- [Passive CAN diagnostic](diagnostics/passive_can/)
- [Home Assistant plan](homeassistant/README.md)
- [Dashboard plan](dashboard/README.md)

Upstream: [meatpiHQ/wican-fw](https://github.com/meatpiHQ/wican-fw), pinned reference b44b3998f4ebf7c4b4eeb8ad12df75738de67c10. Retain upstream notices and GPL obligations. Do not flash unmodified WiCAN binaries onto LILYGO.
