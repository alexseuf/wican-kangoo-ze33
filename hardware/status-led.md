# LILYGO RGB status LED

The LILYGO T-CAN485 has one WS2812B on GPIO4, per [manufacturer pin definitions](https://github.com/Xinyuan-LilyGO/T-CAN485/blob/arduino-esp32-libs_v3.0.1/lib/Mylibrary/pin_config.h). Original WiCAN OBD has three independent indicators: power, client connection and received CAN activity ([MeatPi LED documentation](https://docs.meatpi.com/wican-obd/troubleshooting/leds/)).

## Chosen mapping for this port

| RGB state | Meaning |
|---|---|
| Off | No power / software sleep (future full firmware must clear LED before sleep) |
| Blue steady | Firmware running, no connected client |
| Green steady | At least one actual client connected (MQTT broker, BLE, TCP or monitor; not merely Wi-Fi association) |
| Yellow pulses | Recent received CAN frames; alternates with blue or green base state |

Brightness is limited to 24/255 per active channel. Activity expires after 300 ms without a received frame in the passive firmware; 100 ms yellow / 100 ms base phase during continuous traffic. The color choices are project decisions, not a claim that the original physical LEDs have identical colors. One pixel cannot display all three independently, so the base/overlay approach preserves their meaning.

## Implementation and upstream integration

Reusable ESP-IDF component: [status_rgb](../diagnostics/passive_can/components/status_rgb/). RMT on GPIO4, GRB order, no bit-banging. The standalone passive CAN firmware already invokes it for power and RX; it has no connection clients and will not indicate green during normal operation. Mapping unit test runs in CI. Actual color order and timings must be confirmed on the physical V1.1.

The full WiCAN port is still pending. At pinned upstream b44b3998f4ebf7c4b4eeb8ad12df75738de67c10, main/hw_config.h defines GPIO7 power, GPIO8 connection and GPIO9 activity. main/main.c drives the activity output active-low and power active-high; mqtt.c, ble.c, comm_server.c and config_server.c drive shared connection GPIO active-low. The led.c/h files do not implement these functions. Replace all direct indicator GPIO writes for the LILYGO variant with logical events; never assign all original GPIO macros to GPIO4. Aggregate per-client connection bits (MQTT, BLE, TCP, monitor and applicable UART client) rather than letting one disconnect clear another connection. Audit all call sites and sleep/update paths; preserve original hardware behavior for other board variants. Use one LED owner task and do not call RMT from an ISR. No vehicle transmissions are added by the LED code.

Bench acceptance: confirm blue on boot, yellow on RX with separate ACK-capable bench devices, blue after inactivity; verify green and mixed green/yellow only after full connection integration. Verify off before sleep. Do not treat LED indication as proof of correct vehicle diagnostics.
