# Local Windows handoff: Codex or OpenClaw

Work in local Windows mode (not a cloud-only task). USB device access may require explicit sandbox permission. Use normal project-scoped permissions; do not bypass approvals. Read AGENTS.md, STATUS.md, TODO.md and hardware/README.md first.

## Local setup

```powershell
git clone https://github.com/alexseuf/wican-kangoo-ze33.git
Set-Location wican-kangoo-ze33
Get-CimInstance Win32_SerialPort | Select-Object DeviceID, Name
```

If already cloned, check git status and pull only when safe. Install ESP-IDF 5.5.2 with official Espressif Windows installer/tools if absent; use its activated terminal. Install the appropriate USB-UART driver only if needed. Identify the port by unplug/replug; do not assume COM3.

## First phase — disconnected bench

1. Confirm the board is disconnected from the vehicle, OBD and external CAN; use USB only. Inventory device and tools. Use the installed esptool (check version/help) to read chip ID and flash ID without writing, confirm classic ESP32 and capacity.
2. Build the passive project locally using commands in diagnostics/passive_can/README.md or obtain the successful GitHub Actions artifact. Verify hashes and target. Do not use original C3/Pro binary.
3. Before any flash write, obtain operator approval and save the original flash to a local non-repo backup using the detected flash size and installed esptool syntax. Verify backup length/hash; do not publish binary or secrets. Do not use erase_flash.
4. Flash only the passive diagnostic using idf.py -p <confirmed COM port> flash from the built project (or manifest offsets for the checked artifact). If USB bootloader access fails, stop and report; BOOT/RST procedure may be required.
5. Read serial 115200, confirm LISTEN_ONLY and periodic STATUS. No bus connected: zero RX frames is expected, not proof CAN works. Verify measured CAN supply and mode on bench. Separate ACK-capable test bus required to demonstrate RX.
6. Record actual tool versions, build hash and sanitized boot logs. Update STATUS/TODO and push reviewed source/docs. Never publish raw flash backup, credentials or unsanitized capture.

## Next phase

Continue AP01/AP04 using firmware/port-audit.md. Work in a separate branch, inspect upstream source at pinned commit and make board-specific changes, compile and validate. No active vehicle diagnostics until operator explicitly approves after bench validation. No OBD pin 16 power during initial tests.

## Agent prompt

Read AGENTS.md, STATUS.md, TODO.md, firmware/port-audit.md and this file. Complete the next eligible work packages. Verify toolchain and USB device; build the passive firmware, inspect artifact and request approval before writing the ESP32. Back up flash locally, then flash and verify boot logs. Continue full WiCAN port with reproducible builds, respecting all hardware gates. Record actual results and commit source changes. Do not claim tests passed without evidence or send CAN traffic to a vehicle without separate approval.
