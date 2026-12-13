# Input DC/DC converter analysis — T-CAN485 V1.1

Date: 2026-12-12. Actual board: XY_32_CAN+RS485, V1.1, PCB date 2024-04-25.

## Identification

The operator reports the SOT-23-6 regulator top marking AS3G5A next to the 10 uH inductor marked 100 and the DC supply connector. The earlier schematic review identified U6 as Aerosemi MT1471. Its AS3 marking prefix is consistent with the reported marking. Identification is highly plausible, not independently verified by component removal. The available manufacturer schematic is dated 2022-01-10, earlier than the actual V1.1 board, so component values and protection topology must be confirmed on the actual revision.

## Reference documents

- [LILYGO original T-CAN485 schematic PDF](https://github.com/Xinyuan-LilyGO/T-CAN485/blob/arduino-esp32-libs_v3.0.1/project/T-CAN485.pdf)
- [Aerosemi MT1471 datasheet PDF](https://datasheet.lcsc.com/lcsc/2106070305_XI%27AN-Aerosemi-Tech-MT1471_C2684932.pdf)
- [LCSC MT1471, C2684932](https://www.lcsc.com/product-detail/C2684932.html)

## Previously identified regulator specifications

| Parameter | Value |
|---|---|
| IC | MT1471, synchronous buck |
| Recommended input voltage | 4.5–16 V |
| Absolute maximum VIN | 17 V (stress limit, not a permitted operating voltage) |
| Rated output current | 3 A (IC rating, not qualified board current) |
| Switching frequency | 500 kHz |
| Feedback reference | 0.8 V |
| Package | SOT-23-6 |

The board manufacturer specifies a DC input maximum of 12 V. The IC's higher limit does not extend the qualified board input range.

## Reference schematic components

| Reference | Part/value from earlier schematic review |
|---|---|
| U6 | MT1471 |
| L4 | 10 uH |
| Q2 | SI2307 P-channel MOSFET |
| D1 | SS24 Schottky diode |
| C33 | 47 uF / 16 V |
| C34 | 22 uF / 16 V |
| R13 | 100 kohm |
| R14 | 31.6 kohm |

Nominal calculated feedback output: 0.8 V × (1 + 100/31.6) = 3.33 V. Actual V1.1 rail and power path remain to be measured. Confirm ratings and connections on V1.1; do not assume the earlier schematic is identical.

## Future OBD supply evaluation

The operator has not previously observed a vehicle low-voltage reading above 14 V. This is a useful observation but not a recorded maximum or proof of transient immunity. No direct OBD supply test has been performed. First make the software work using independent regulated USB power; then log LV_V and measure the actual voltage between OBD supply pin 16 and appropriate power ground. Investigate transients and component ratings before choosing a supply design.

The 16 V IC operating limit, 17 V absolute maximum, and possible 16 V input capacitors leave limited margin even at 14 V. Automotive transients can exceed these limits, including on an EV. The recommended OBD-powered implementation is a fused, automotive-protected regulator supplying 5 V USB. An alternative using the onboard regulator may only be evaluated after verifying V1.1 input topology, ratings, protection and transient margin; direct unprotected connection remains outside the documented board rating when above 12 V and is not approved.

See [power supply plan](power-supply.md) for staged acceptance tests and OBD telemetry details.

## 2026-12-13 reference update

The newer manufacturer PDF at the same source path has a 2026-01-23 date. Sheet 4 shows D1 SS24 and D2 1N5819 diode ORing into the common MT1471 VIN; Q2 and its gate resistor are NC in this newer drawing. This supersedes any assumption of separate USB 3.3 V regulation, but does not confirm the actual 2024 V1.1 assembly. No simultaneous-supply test performed. The BAT_ADC label does not establish a populated voltage-divider circuit; manufacturer issue #43 confirms the need for an external divider. See [comparison and source excerpts](board-comparison.md), including [classic supply crop](schematics/t-can485-power-excerpt.pdf). The 12 V board limit and vehicle protection requirements remain unchanged.
