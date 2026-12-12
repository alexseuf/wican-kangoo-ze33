# Hardware: LILYGO T-CAN485 (provisional)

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

## Connection and power documentation

- [OBD-II wiring diagram and pin assignment](wiring.md)
- [Power supply options and charging-session verification](power-supply.md)

## Wiring after bench verification

Vehicle OBD pin 5 -> signal GND; pin 6 -> CAN H; pin 14 -> CAN L. Leave pin 16 disconnected and insulated when using a USB 5 V automotive adapter. Confirm socket stays powered during charge with ignition off. Do not feed 12–15 V directly into an unverified board input. Confirm no unintended power backfeed.

On the completely disconnected, unpowered board, measure H–L resistance. If 120 ohms is installed, disable/remove according to exact board revision; do not add termination to an already terminated vehicle bus. Confirm connector pin numbering using a multimeter, not wire colours. Use short twisted pair.

Before connecting to vehicle: photograph both sides, record revision, flash size, verify GPIO16 rail and GPIO23 behavior; bench-test listen-only with a known CAN source and separate ACK-capable receiver. No modification of vehicle wiring required.
