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

## Later test phase: OBD-powered operation

The operator wants to evaluate OBD pin 16 power once the software is functional. The operator reports not having observed a low-voltage reading above 14 V so far; this is not a measured worst-case specification. See [input DC/DC analysis](dc-dc-analysis.md) for the probable MT1471 and the limits of the older reference schematic.

1. Complete firmware, USB-powered bench checks and read-only vehicle diagnostics first. Keep pin 16 insulated during initial operation.
2. Log the vehicle-reported low-voltage signal LV_V, already present in the upstream Kangoo profile: PID 222005, expression [B4:B5]*0.01 V, nominal resolution 10 mV. Validate the signal against a multimeter at OBD pin 16 relative to appropriate power ground (normally pin 4, verify vehicle wiring). Log timestamps, validity, minimum and maximum across charge start, active charge, charge end, unplugging and sleep. A provisional 1–5 s polling interval can be considered while the vehicle is awake; choose actual rate after bus-load testing. Do not poll to wake a sleeping vehicle merely to measure voltage.
3. ECU-reported voltage is not necessarily the voltage directly at the adapter input. Diagnostic samples cannot capture fast transients, and stop when the ECU sleeps. Use appropriate independent voltage logging and oscilloscope measurements on the low-voltage supply with safe measurement grounding to assess the actual power path; do not deliberately create transients on the vehicle.
4. Verify actual PCB component ratings, reverse-polarity and transient protection, USB/DC backfeed, current draw and temperature on a current-limited bench supply within documented ratings. Do not exceed those ratings.
5. Evaluate a fused automotive-protected DC/DC supply from OBD pin 16 to 5 V USB as the preferred OBD-powered implementation. Only consider a protected feed to the onboard regulator if the complete V1.1 circuit and protection design are qualified. No direct unprotected OBD supply test is authorized by this plan.
6. Obtain operator approval before any vehicle power-path change; test supervised before unattended use. Measure sleep current and verify that vehicle ECUs return to sleep. Record results in STATUS.md.

## Permanent installation acceptance

- Measure actual USB current during Wi-Fi/CAN operation and idle. Measure 12 V input current for any permanent converter, including standby.
- Check for unintended backfeed between USB, DC input and CAN transceiver supplies.
- Verify that the adapter stops active polling after charging and that the vehicle ECUs can sleep normally.
- Confirm vehicle-specific battery protection thresholds and wake logic rather than blindly copying the original WiCAN voltage thresholds. The LILYGO's ADC and deep-sleep capabilities are not yet qualified for this purpose.
- Estimate 12 V battery consumption from measured average input current: Ah = A x hours. Example: a constant 20 mA consumes 0.48 Ah/day (14.4 Ah in 30 days), excluding additional ECU wake consumption.
- Do not leave an unvalidated prototype connected unattended or permanently.

Current status: board revision V1.1 visually identified; probable MT1471 identified from reported marking and earlier schematic review. No logged OBD pin 16 voltage/current measurements or power-supply qualification yet. A cigarette-lighter USB adapter is the preferred initial approach, conditional on socket availability during charging.

## 2026-12-13 alternative hardware research

The [board comparison](board-comparison.md) records the newer classic T-CAN485 diode ORing reference, T-2CAN 12–24 V board and C5 7–24 V board with protected 0–24 V ADC connector. The C5 ADC can be bridged to the protected DC input and scaled by 526/56 after calibrated ADC reading. Pin mapping discrepancies and automotive protection, sleep/current and simultaneous-supply acceptance remain open. No alternate board has been installed or approved for direct OBD supply. The existing V1.1 remains the active target; no change to the test plan above.
