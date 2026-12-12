# OBD-II connection diagram — LILYGO T-CAN485

Provisional wiring for the Renault Kangoo Z.E. 33 and classic ESP32 T-CAN485. The OBD-II plug and board are already available. Verify the exact board revision and labelled terminals before wiring. This is a functional wiring diagram, not a PCB schematic or a drawing of connector mating-face positions.

```mermaid
flowchart LR
  subgraph CAR["Renault Kangoo Z.E. 33"]
    H["OBD pin 6 — CAN High"]
    L["OBD pin 14 — CAN Low"]
    G["OBD pin 5 — Signal ground"]
    B["OBD pin 16 — Battery +12 V"]
    S["12 V accessory socket"]
  end
  subgraph BOARD["LILYGO T-CAN485"]
    CH["CAN-H terminal"]
    CL["CAN-L terminal"]
    CG["GND terminal"]
    USB["USB-C power input — 5 V"]
  end
  H --- CH
  L --- CL
  G --- CG
  B --- NC["Not connected; insulate"]
  S --> A["Automotive USB adapter: 12 V to 5 V"]
  A -->|"USB cable"| USB
```

| OBD-II pin | Signal | Connection |
|---|---|---|
| 5 | Signal ground | Board GND |
| 6 | CAN High | CAN-H terminal |
| 14 | CAN Low | CAN-L terminal |
| 16 | Permanent battery positive, if wired as standard | Leave insulated and disconnected in USB-powered setup |
| 4 and all other pins | Chassis ground / other interfaces | Not used in this setup |

Use a short twisted pair for CAN-H/CAN-L, plus signal ground. Confirm pin numbers on the actual plug with continuity measurement; front and solder-side views are mirrored. Do not connect CAN signals to raw ESP32 GPIOs. The onboard transceiver is used.

## Actual V1.1 terminal arrangement

Rear view, CAN/RS485 terminals at the bottom, USB-C at the right:

```text
     CAN connector (rear view)
     CAN_H       GND       CAN_L
       |          |          |
    OBD 6       OBD 5      OBD 14
```

The previous functional diagram does not depict physical terminal order. Follow the PCB silkscreen and verify continuity to the plug. See [photo inventory](photos/README.md).

## CAN termination

With the board entirely disconnected from the vehicle and all power sources, measure resistance between CAN-H and CAN-L. If an onboard 120-ohm termination is present, disable it using the revision-specific jumper or resistor procedure before attaching to a normally terminated vehicle CAN bus. Do not desolder an unidentified component. Do not add a further 120-ohm resistor. Keep the vehicle wiring unchanged.

The actual V1.1 board has now been modified: the operator reports 135 ohms before removal and 70 kilohms after desoldering the resistor marked 121. See [termination modification, measurement record and annotated before/after photographs](termination.md).

## Before use

1. Confirm board revision, connector labels, power path and polarity.
2. Check continuity and absence of shorts between H, L, GND and supply.
3. Verify USB power and CAN transceiver supply on an isolated bench. Verify listen-only with a known CAN source and separate ACK-capable receiver.
4. Check whether the accessory socket remains powered when the parked vehicle is charging with ignition off.
5. Connect to vehicle only after bench verification and operator approval, initially in listen-only mode with no ACK or transmit.

See [power supply](power-supply.md) and [hardware notes](README.md). The termination resistance test is documented; no powered CAN or vehicle test has yet been performed.
