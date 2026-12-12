# Passive CAN diagnostic

Standalone ESP-IDF project for classic ESP32. Compile only after confirming board revision. Requires ESP-IDF 5.x (exact version not yet tested). From this directory: idf.py set-target esp32; idf.py build. Flash on disconnected bench only with explicit operator approval; no vehicle tests yet.

TWAI listen-only, 500 kbit/s candidate, no TX queue and no transmit calls. GPIO16 boost enable intentionally not driven; determine whether the particular revision requires it before bench test. GPIO23 configured low for high-speed candidate; verify revision. Serial 115200 baud. Logs standard/extended ID, DLC, data and counters; vehicle traces may contain identifiers and must stay local. Use an ACK-capable receiver on a bench bus.
