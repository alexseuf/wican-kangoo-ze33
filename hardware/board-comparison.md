# LILYGO CAN hardware comparison — 2026-12-13

Research record for the WiCAN hardware port. The currently deployed target remains the classic T-CAN485 V1.1. T-2CAN and T-CAN485-C5 are alternative candidates only; no firmware or vehicle wiring change is authorized by this document.

## Comparison

| Feature | T-CAN485 V1.1 | T-2CAN V1.0 (classic CAN) | T-CAN485-C5 V1.0 |
|---|---|---|---|
| MCU | ESP32-D0WDQ6-V3 (actual board) | ESP32-S3-WROOM-1U N16R8 | ESP32-C5-WROOM-1U-N16R8 |
| Architecture / main cores | Xtensa LX6 / 2 | Xtensa LX7 / 2 | RISC-V / 1 (plus LP core) |
| Max CPU clock | 240 MHz | 240 MHz | 240 MHz |
| Main internal SRAM | 520 KB | 512 KB | 384 KB |
| Flash | 4 MiB (esptool confirmed) | 16 MB | 16 MB |
| PSRAM | None | 8 MB | 8 MB |
| Specified DC input | 5–12 V | 12–24 V | 7–24 V |
| USB supply | 5 V | 5 V | 5 V |
| Main buck | MT1471, nominal 3.33 V | SY8303, nominal ~5.22 V | SY8303, intermediate 5 V rail |
| CAN | 1, native TWAI | 2, MCP2515 SPI + native TWAI | 1, native TWAI |
| CAN signal and supply isolation | No | Both channels isolated | Yes, isolated DC/DC and digital isolator |
| CAN transceiver | SN65HVD231 | TD501MCAN (2) | SN65HVD251DR |
| RS485 | Yes | No | Yes |
| RGB LED | WS2812B, GPIO4 | No on-board LED shown; optional external LED | WS2812B-MINI-V6, GPIO3 per driver |
| ADC supply sensing | No built-in divider | No dedicated divider identified | Separate 0–24 V ADC input; bridge to DC feed |
| Isolated digital input | No | No | Optocoupler input, active low; pin discrepancy below |
| Wi-Fi | 2.4 GHz Wi-Fi 4 | 2.4 GHz Wi-Fi 4 | 2.4/5 GHz Wi-Fi 6 |
| Bluetooth | Classic + BLE | BLE | BLE |
| Ethernet | No | No | W5500 (10/100 Mbps, no PoE) |
| microSD | Yes | No | Yes |

SRAM figures are chip capacities, not free heap. PSRAM does not replace internal DMA/IRAM allocations. Alternative board values are documentation, not measurements on our hardware.

## Classic T-CAN485: supply arbitration and ADC

[Original supply schematic excerpt](schematics/t-can485-power-excerpt.pdf) — sheet 4, manufacturer PDF dated 2026-01-23; actual board dated 2024-04-25.

The newer drawing has D1 SS24 in the DC positive path and D2 1N5819 in the USB VBUS path; both cathodes meet at the VIN of U6 MT1471. Q2 and its gate resistor are marked NC in that drawing. Thus this drawing implements diode ORing before the buck, not two independent 3.3 V regulators. With 12 V DC and 5 V USB, DC supplies the buck and D2 blocks backfeed into USB. Common GND is not galvanically isolated. USB-UART also uses VBUS separately. Actual board assembly and older MOSFET implementation are unverified: do not infer simultaneous-supply safety solely from the newer drawing.

- MT1471 reference 4.5–16 V operation, 17 V absolute maximum, nominal 3 A IC rating; feedback 0.8 V, R13 100 kΩ, R14 31.6 kΩ -> 3.33 V. L4 10 µH; input C33 47 µF/16 V, C34 22 µF/16 V.
- Manufacturer's 12 V board limit is binding; neither IC rating nor the observation of <14 V vehicle voltage authorizes an unprotected OBD feed.
- The newer drawing labels BAT_ADC, but no supply-measurement divider is established. Manufacturer [issue #43](https://github.com/Xinyuan-LilyGO/T-CAN485/issues/43) says an external divider is required. Keep onboard voltage unavailable and V210 reference sleep behavior unchanged until qualified hardware exists.
- Disconnected bench checks: USB only and DC only with a current-limited source in rated range; measure VIN, 3.3 V, reverse voltage at the other unpowered connector (use a suitable breakout, not a connected PC), repeat with a small known resistive load to distinguish leakage, and confirm ground potential. Verify the actual diode/MOSFET assembly and current direction before trying simultaneous inputs.

## T-2CAN V1.0

[Original schematic excerpts](schematics/t-2can-v1.0-excerpts.pdf): page 1 supply region; page 2 two CAN channels.

The classic CAN version has an external MCP2515 SPI controller and the S3 native TWAI channel. Each has a TD501MCAN isolated CAN module. The separate FD variant has a different external controller; do not conflate variants. The SY8303 is a 40 V-class buck IC; manufacturer board rating is only 12–24 V. Input capacitors shown as 50 V in the earlier review; confirm assembly and exact datasheet limits before qualification. The schematic shows Schottky input protection and ORing of USB VBUS and buck output on the 5 V rail, with a 3.3 V RT9080 LDO. No direct input-voltage ADC divider or onboard indicator LED was identified. Simultaneous input operation is plausible from the drawing, not bench verified.

Optional external WS2812B on GPIO35 as used in the [Battery-Emulator project](https://dalathegreat.github.io/Battery-Emulator-Wiki/hardware/lilygo_t_2can/#led); verify available pin and level shift (e.g. 74AHCT1G125 and 330 Ω data resistor) on actual board. Proposed external ADC divider for a 40 V measurement design: 150 kΩ / 10 kΩ, 100 nF, scale 16, plus suitable input protection and ADC calibration. This is a concept, not a board modification or permission to operate at 40 V.

## T-CAN485-C5 V1.0 — confirmed schematic features

[Original schematic excerpts](schematics/t-can485-c5-v1.0-excerpts.pdf): page 1 CAN isolation and protection; page 2 digital input; page 3 ADC; page 4 USB power path; page 5 main DC/DC region. These are cropped views of the manufacturer vector drawing, not copies of the phone's PDF-reader UI.

### Isolated CAN

The supplied schematic screenshot shows U1 IF0505LS-1WR3 isolated 5-to-5 V DC/DC and U4 ADuM121N1BRZ-RL7 bidirectional two-channel digital isolator. U3 SN65HVD251DR is on the isolated CAN+5V / 485B_GND domain. C6 1 nF / 2 kV couples grounds for EMC, not a direct DC connection. CAN protection includes L3 common-mode choke, TVS devices, F1/F2 resettable fuses SMD1812P014TF, and 120 Ω termination shown in the schematic. AGND and 485B_GND have a 1 MΩ / 1 nF coupling network. Full-system isolation rating, connector pinout and termination on actual assembly require verification. Preserve isolated signal ground when wiring; a shared external vehicle ground may defeat system-level isolation even when the board has an isolation barrier.

### Analog input 0–24 V

Dedicated input connector uses board GND, not the isolated CAN ground. Shown components:

| Reference | Value/function |
|---|---|
| R47 | 47 kΩ upper divider resistor |
| R49 | 5.6 kΩ lower divider resistor |
| R48 | 1 kΩ series ADC protection resistor |
| C56 | 100 nF filter |
| SMBJ33A | TVS at the analog input |
| clamp diodes | To VDD3V3 and GND |
| ADC_IO4 | GPIO4 |

Nominal transfer: V_ADC = V_input × 5.6 / 52.6. Inverse scale 526/56 = 9.392857 (also explicitly defined in the manufacturer's driver). Use calibrated ADC millivolts, not raw ADC counts times a presumed 3.3 V reference.

| Input V | ADC V |
|---:|---:|
| 10 | 1.065 |
| 11.5 | 1.224 |
| 12 | 1.278 |
| 12.8 | 1.363 |
| 13.8 | 1.469 |
| 14.4 | 1.533 |
| 24 | 2.555 |

Proposed supply measurement: bridge protected DC input positive to the separate analog input positive, and connect appropriate board GND. No extra divider or PCB modification required. The ADC can then distinguish the external DC feed even when USB is connected. Nominal divider current at 14.4 V is 274 µA (excluding other loads). Check ADC attenuation/range (24 V corresponds to 2.555 V), calibration against a DMM, resistor tolerance, filtering, and possible clamp injection/back-power when logic is unpowered. The 33 V TVS is on the ADC input; it is not evidence that the whole supply is automotive surge rated.

### Isolated digital input

Separate 0–24 V input with 3.3 kΩ / 0.25 W R14, red indicator LED, optocoupler, separate DGND, and 4.7 kΩ R12 pull-up to 3.3 V. Active low. Potential use: approved ignition/Klemme 15 or external wake input. Verify switching threshold, current, and wake-capable GPIO; ordinary OBD pin 16 is unswitched and not ignition.

### USB / DC power

The supplied drawing shows Q1 MOSFET and T3906DW1T1G transistor network between VBUS and VCC_5V, i.e. an active USB power-path circuit rather than a simple diode-only USB feed. Main supply section shows SY8303 and SS24 diodes. Check exact assembly and behavior under both sources and reverse-voltage tests before simultaneous use. Rated DC 7–24 V. Neither a wider voltage range nor ADC protection alone establishes load-dump immunity or suitability for unattended vehicle service.

### Pin map: conflicting source labels

Manufacturer [config.h](https://github.com/Xinyuan-LilyGO/lilygo_device_driver/blob/main/src/device/t_can485_c5/config.h) and [wiki](https://wiki.lilygo.cc/products/industrial-series/t-can485-c5/) specify CAN TX GPIO8 / RX GPIO9, ADC GPIO4, WS2812 GPIO3, RS485 TX0/RX1, digital input GPIO24 (active low), Ethernet CS GPIO23, INT27, RESET5, SPI MISO2/MOSI7/SCK6 and SD CS10. They also specify ADC scale numerator 526 / denominator 56.

The operator's schematic screenshots instead label the optocoupler output IO23 and show CAN-side isolator net labels 485B_TX_IO4 / 485B_RX_IO5. Those conflict with the driver mappings and may be stale schematic net labels. Do NOT assign these pins based only on screenshots or assume GPIO23 and GPIO24 interchangeable. Reconcile nets against exact schematic revision, manufacturer examples and actual board continuity/function before firmware integration.

## Implications for WiCAN

C5 is a promising alternative for one CAN bus: isolated interface, 16 MB flash, 8 MB PSRAM, RGB LED and supply measurement by an external jumper. T-2CAN is attractive if two CAN channels or a dual-core Xtensa target are needed. Neither replacement is selected for implementation. A C5 port requires an explicit esp32c5 target, audit of ESP-IDF TWAI driver API/target compatibility, pin map, ADC calibrated reads, sleep/wake, watchdog, heap/PSRAM, partitions/OTA and networking. Preserve original WiCAN communication/profile and read-only safety controls. Do not copy the existing ESP32 binary or target layout. C5 voltage measurement can support voltage-based sleep policy after validation but does not itself prove wake-from-deep-sleep or acceptable board quiescent current. Measure total current including Ethernet, isolated converters and LEDs, and assess cutoff, transients, grounding and ECU sleep. No automatic CAN polling, flashing or vehicle power-path change without approval.

## Source and excerpt provenance

- [Classic T-CAN485 original PDF](https://github.com/Xinyuan-LilyGO/T-CAN485/blob/arduino-esp32-libs_v3.0.1/project/T-CAN485.pdf), Git blob a87467b263a0ecdc7079addfca4f6526f99ce37c, PDF dated 2026-01-23. [Manufacturer README](https://github.com/Xinyuan-LilyGO/T-CAN485/tree/arduino-esp32-libs_v3.0.1).
- [T-2CAN original PDF](https://github.com/Xinyuan-LilyGO/T-2Can/blob/main/project/T-2Can_V1.0.pdf), blob c638600b6c6f2c855aff40ce047afaf16f5280e0. [Manufacturer wiki](https://wiki.lilygo.cc/products/industrial-series/t-2can/), [repository](https://github.com/Xinyuan-LilyGO/T-2Can), [voltage discussion #5](https://github.com/Xinyuan-LilyGO/T-2Can/issues/5).
- [T-CAN485-C5 original PDF](https://github.com/Xinyuan-LilyGO/T-CAN485-C5/blob/main/project/T-CAN485-C5-V1.0.pdf), blob b3b5e6f380996ee76eb72af856fb5419ef9b2344, PDF metadata 2026-10-29, PCB V1.0 introduced 2026-06-12. [Manufacturer README](https://github.com/Xinyuan-LilyGO/T-CAN485-C5), [ADC/digital example](https://github.com/Xinyuan-LilyGO/T-CAN485-C5/tree/main/main/examples/adc_digital_input). Operator supplied three screenshots (CAN, digital, ADC/USB) reviewed in the conversation.
- [Espressif chip comparison](https://docs.espressif.com/projects/esp-idf/en/v5.0/esp32/hw-reference/chip-series-comparison.html), [C5 datasheet](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [C5 product page](https://www.espressif.com/en/products/socs/esp32-c5).

The excerpt PDFs retain the original LILYGO drawing streams and use crop boxes to show the relevant sections; manufacturer attribution and original links are retained. The incremental PDF cross-reference structure was checked programmatically; visual rendering of the generated cropped PDFs has not been independently checked in this session. Use the linked original PDFs if any cropped region is incomplete. No measurements or firmware tests were performed as part of this research.
