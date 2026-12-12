# CAN termination modification — V1.1

Date: 2026-12-12. Board: LILYGO XY_32_CAN+RS485 V1.1, PCB date 2024-04-25.

## Actual board: before and after

| Before: resistor installed | After: resistor removed |
|---|---|
| ![Before, resistor position marked red](photos/can-termination-before-detail.webp) | ![After, vacant resistor position marked red](photos/can-termination-after-detail.webp) |
| Approx. 135 ohms at CAN terminals | Approx. 70 kilohms at CAN terminals |

These are annotated, reduced-resolution crops of the operator's two actual V1.1 board photographs, oriented consistently around the CAN transceiver. The red outline marks the middle SMD component position immediately above the CAN transceiver in this view. The operator identified the component marking as 121 (120 ohms nominal). The marking is not independently legible in the photographs. Full-board image uploads are still pending.

## Reference photograph

![CAN termination resistor marked 121 on LILYGO V1.0](https://dalathegreat.github.io/Battery-Emulator-Wiki/images/can-wiring-practices-and-troubleshooting-01.png)

Source: [Battery Emulator — CAN wiring practices and troubleshooting](https://dalathegreat.github.io/Battery-Emulator-Wiki/setup/can_related/can_wiring_practices_and_troubleshooting/). The reference photograph shows revision V1.0, not the actual V1.1 board. It is embedded from the original source rather than copied.

## Modification and measured result

The operator identified the SMD resistor marked 121 (120 ohms nominal) beside the CAN transceiver, near pins 6 and 7, and desoldered it. Reported multimeter measurements between CAN_H and CAN_L on the disconnected, unpowered board: approximately 135 ohms before removal, approximately 70 kilohms after removal.

Result: the low-resistance onboard termination path has been removed. The difference between nominal 120 ohms and the initial terminal measurement may be due to series protection components; this explanation is not independently verified. The remaining 70 kilohms is a high-impedance DC reading, not a measurement of powered CAN input impedance or signal integrity. No vehicle or powered CAN test has been performed.

## Checks for reproducing the modification

- Identify the actual resistor and verify its connection across the CAN differential signal path against the board revision and continuity measurements. Remove only the CAN termination, not the RS485 termination.
- Work on the fully disconnected and unpowered board. Inspect pads for bridges or lifted copper after removal.
- Recheck CAN_H to CAN_L and check CAN_H/GND and CAN_L/GND for unintended shorts. The latter two measurements remain unreported for this board.
- On a separate bench CAN network, provide proper termination at the two bus ends and use an ACK-capable receiver when testing the passive listen-only firmware.
- Verify USB supply, transceiver rail and mode before vehicle use. Do not treat successful termination removal as approval for active vehicle polling.

See [OBD wiring](wiring.md) and [power supply](power-supply.md).
