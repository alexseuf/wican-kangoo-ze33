# Home Assistant (planned)

Local MQTT via WiCAN with discovery where available. Start with SoC, SoH, pack V/A, 12 V, temperature and range. Derived power = V*A after validating current sign convention. Keep AC power distinct from DC power. Add last valid sample timestamp, availability/LWT, stale timeout, plausibility checks and separate cached last valid SoC. 96 cell entities plus min/max/delta only after validation. No broker configuration or secrets in this repository.

## Low-voltage supply diagnostics (planned)

Expose vehicle-reported LV_V from Kangoo PID 222005, [B4:B5]*0.01 V, after validating against physical measurement. Include timestamp, availability, sampled min/max per charging session and history. Mark stale values unavailable; do not replace them with zero. These data support the later OBD power-supply evaluation but do not represent instantaneous voltage at the adapter, capture transient peaks, or provide standalone overvoltage protection.
