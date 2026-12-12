# Hardware photo inventory

User-supplied photographs inspected on 2026-12-12. Identified board: LILYGO XY_32_CAN+RS485, PCB revision V1.1, date marking 2024-4-25.

| Intended filename | Content | Upload status at documentation commit |
|---|---|---|
| board-front-v1.1.jpg | Component side, revision marking, CAN and RS485 connectors, USB-C | Pending manual binary upload |
| board-rear-v1.1.jpg | Solder side, microSD socket, connector pin labels | Pending manual binary upload |
| obd-wiring-reference.png | Cropped original conversation wiring sketch | Pending manual binary upload |

Upload the three prepared files into this directory. The image files are not included in this documentation commit. The sketch is a functional reference, not a physical terminal layout. The rear PCB labels establish actual CAN terminal order (CAN_H, GND, CAN_L in the supplied rear view with connectors at bottom, USB-C at right).

## Termination modification photographs (committed)

| File | Description |
|---|---|
| [can-termination-before-detail.webp](can-termination-before-detail.webp) | Actual V1.1 board before removal; red outline |
| [can-termination-after-detail.webp](can-termination-after-detail.webp) | Actual V1.1 board after removal; same position marked |

The two files are compressed 150 x 142 pixel crops of the operator's photographs. Full-board photographs are still pending upload. See [termination.md](../termination.md) for before/after measurements and the marked external V1.0 reference image. Exact resistor designator and flash capacity remain unconfirmed.
