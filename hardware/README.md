# Hardware: LILYGO T-CAN485 V1.1 (identified; electrical checks pending)

Manufacturer: https://github.com/Xinyuan-LilyGO/T-CAN485
Pin source: https://github.com/Xinyuan-LilyGO/T-CAN485/blob/arduino-esp32-libs_v3.0.1/lib/Mylibrary/pin_config.h

| Signal | GPIO |
|---|---:|
| CAN TX | 27 |
| CAN RX | 26 |
| CAN speed/mode | 23 |
| CAN/RS485 boost supply enable | 16 |
| WS2812 | 4 |

The mode pin is not automatically equivalent to WiCAN standby. Confirm supply enable and mode polarity against exact revision schematic. Do not assume classic GPIO LED or ADC compatibility.

## Actual board identification

The supplied front and rear photos show the PCB silkscreen `XY_32_CAN+RS485`, `2024-4-25`, `V1.1`. The rear shows a microSD slot and CAN terminal markings. In the rear photo, oriented with the connectors at the bottom and USB-C at the right, the CAN terminal pads read left to right **CAN_H, GND, CAN_L**. The centre terminal is GND. The RS485 block is separate and unused. See [photo inventory](photos/README.md). The revision is identified visually; component values and rail polarity still require verification; physical flash confirmed as 4 MiB by esptool (see STATUS.md). Termination removal is documented in [the measurement record](termination.md).

## Connection and power documentation

- [OBD-II wiring diagram and pin assignment](wiring.md)
- [RGB status LED mapping](status-led.md)
- [CAN termination modification, photographs and measured resistance](termination.md)
- [Power supply options and charging-session verification](power-supply.md)
- [Input DC/DC converter identification, ratings and reference schematic](dc-dc-analysis.md)
- [Comparison of T-CAN485, T-2CAN and T-CAN485-C5, with original schematic excerpts](board-comparison.md)

## Wiring after bench verification

Vehicle OBD pin 5 -> signal GND; pin 6 -> CAN H; pin 14 -> CAN L. Leave pin 16 disconnected and insulated when using a USB 5 V automotive adapter. Confirm socket stays powered during charge with ignition off. Do not feed 12–15 V directly into an unverified board input. Confirm no unintended power backfeed.

On the completely disconnected, unpowered board, measure H–L resistance. If 120 ohms is installed, disable/remove according to exact board revision; do not add termination to an already terminated vehicle bus. Confirm connector pin numbering using a multimeter, not wire colours. Use short twisted pair.

Before connecting to vehicle: review the supplied photos, record flash size, verify GPIO16 rail and GPIO23 behavior; bench-test listen-only with a known CAN source and separate ACK-capable receiver. No modification of vehicle wiring required.
