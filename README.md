# WiCAN Kangoo Z.E. 33 / LILYGO T-CAN485

Independent GPLv3 project to port WiCAN to the classic ESP32-based LILYGO T-CAN485 and read Renault Kangoo Z.E. 33 battery telemetry during charging over local Wi-Fi/MQTT. This is not an official MeatPi product.

## Motivation

This project was started solely because the original MeatPi WiCAN OBD and WiCAN Pro hardware could not be obtained when the project began in December 2026. A LILYGO T-CAN485 board and an OBD-II plug were already available, making a temporary alternative practical. This is a hardware-availability workaround, not a criticism of MeatPi or a claim that the original hardware is permanently unavailable. The project reuses the upstream open-source WiCAN ecosystem with credit to its authors.

## Status
Development only. No firmware has yet been built, flashed or validated on a vehicle. See [STATUS](STATUS.md), [TODO](TODO.md) and [AGENTS](AGENTS.md).

- [Hardware overview](hardware/README.md)
- [Actual board revision V1.1 and photo inventory](hardware/photos/README.md)
- [OBD-II connection diagram](hardware/wiring.md)
- [Power supply and 12 V battery protection](hardware/power-supply.md)
- [Firmware port notes](firmware/README.md)
- [Windows Codex/OpenClaw handoff](docs/windows-handoff.md)
- [Passive ESP32 firmware builds](https://github.com/alexseuf/wican-kangoo-ze33/actions/workflows/passive-can-build.yml)
- [Vehicle profiles](vehicle_profiles/README.md)
- [Passive CAN diagnostic](diagnostics/passive_can/)
- [Home Assistant plan](homeassistant/README.md)
- [Dashboard plan](dashboard/README.md)

Upstream: [meatpiHQ/wican-fw](https://github.com/meatpiHQ/wican-fw), pinned reference b44b3998f4ebf7c4b4eeb8ad12df75738de67c10. Retain upstream notices and GPL obligations. Do not flash unmodified WiCAN binaries onto LILYGO.
