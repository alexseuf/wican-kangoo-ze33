# Status — 2026-12-12

- Repository initialized with GPLv3. Upstream WiCAN source and official Kangoo profile inspected; reference commit b44b3998f4ebf7c4b4eeb8ad12df75738de67c10.
- Manufacturer T-CAN485 pin configuration located: TX GPIO27, RX GPIO26, mode GPIO23, boost enable GPIO16, WS2812 GPIO4. Supplied photographs identify actual PCB as XY_32_CAN+RS485 V1.1 (2024-4-25); rail enable/polarity and flash size not yet verified.
- Official Kangoo baseline profile copied unchanged, not tested here.
- Zoe PR #1055 identified as open; reports 96 cell voltages and 12 module temperatures on Zoe R90/R110, not Kangoo. Its author reports ~90 s for a full scan on WiCAN OBD; do not assume two physical transactions for an entire automatic scan.
- Added first standalone passive ESP-IDF diagnostic source and offline profile checks. No build or real hardware test yet.
- Added project motivation (original hardware unavailable at project start), detailed OBD wiring diagram and USB/alternative power-supply documentation. Hardware remains provisional; no physical measurements yet.
- Front/rear photos inspected; CAN terminal order documented. Binary photo upload remains pending because the available connector cannot directly access local image bytes.
- Next: verify power path and termination; audit upstream hardware dependencies; compile passive diagnostic independently before any vehicle connection.

No WiCAN port, MQTT deployment or usable binary exists yet.
