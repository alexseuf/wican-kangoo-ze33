# Power supply and battery protection

## First test: automotive USB adapter

Recommended initial arrangement: vehicle 12 V accessory/cigarette-lighter socket -> automotive-rated USB adapter -> USB-C cable -> LILYGO T-CAN485, nominal 5 V. Use a regulated 5 V adapter rated at least 1 A; 2 A capacity is preferable for headroom. The current rating is available capacity, not forced current. Use a conventional 5 V output, not a PD trigger cable for higher voltage. Connect OBD signal ground (pin 5) and CAN pins 6/14 separately. Keep OBD pin 16 insulated and disconnected.

The adapter must tolerate the vehicle electrical environment (charging voltage, transients, reverse polarity as applicable). A nominal 12 V vehicle network can exceed 14 V; do not connect it directly to the board's unverified DC input. Do not power the board from USB and another input simultaneously unless the actual board schematic confirms safe power-path isolation.

## Alternative arrangements

| Method | Intended use | Requirements |
|---|---|---|
| Automotive USB adapter | First vehicle tests | Verify socket power during charging with ignition off |
| USB power bank | Bench or short supervised stationary test | Stable 5 V, verify low-load auto-off; no vehicle charging of power bank unless designed for it |
| OBD pin 16 -> fused automotive DC/DC -> regulated 5 V USB input | Possible permanent solution, not yet approved or implemented | Verify pin 16 supply, fuse and wire rating, automotive transient/reverse-polarity protection, quiescent current, low-voltage cutoff and wake strategy |

```mermaid
flowchart LR
  P["OBD pin 16 — battery supply"] --> F["Inline fuse near supply tap"]
  F --> D["Automotive protected DC/DC, 5 V"]
  D --> U["LILYGO USB-C 5 V"]
  G["OBD pin 5 — signal ground"] --- B["LILYGO CAN GND"]
```

Concept only: converter return wiring must follow the actual converter and vehicle grounding design. Do not use the signal-ground wire as the dedicated power return for an OBD-powered converter; verify an appropriate vehicle power-ground connection (normally OBD pin 4 if supported). Select a converter and fuse only after measuring load and confirming the vehicle connector limits.

## Check actual charging behavior

Record voltage at the accessory socket and USB output in the following states: vehicle off before charge; plugged in but not charging; active AC charging with ignition off; charging complete; unplugged and vehicle asleep. Do not turn on the ignition just to keep the adapter running. If the socket is switched off during charging, use a supervised power-bank test first and evaluate a protected permanent supply later.

## Permanent installation acceptance

- Measure actual USB current during Wi-Fi/CAN operation and idle. Measure 12 V input current for any permanent converter, including standby.
- Check for unintended backfeed between USB, DC input and CAN transceiver supplies.
- Verify that the adapter stops active polling after charging and that the vehicle ECUs can sleep normally.
- Confirm vehicle-specific battery protection thresholds and wake logic rather than blindly copying the original WiCAN voltage thresholds. The LILYGO's ADC and deep-sleep capabilities are not yet qualified for this purpose.
- Estimate 12 V battery consumption from measured average input current: Ah = A x hours. Example: a constant 20 mA consumes 0.48 Ah/day (14.4 Ah in 30 days), excluding additional ECU wake consumption.
- Do not leave an unvalidated prototype connected unattended or permanently.

Current status: no physical voltage/current measurements, board revision confirmation or power-supply qualification yet. A cigarette-lighter USB adapter is the preferred initial approach, conditional on socket availability during charging.
