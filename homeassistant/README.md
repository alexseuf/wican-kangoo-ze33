# Home Assistant (planned)

Local MQTT via WiCAN with discovery where available. Start with SoC, SoH, pack V/A, 12 V, temperature and range. Derived power = V*A after validating current sign convention. Keep AC power distinct from DC power. Add last valid sample timestamp, availability/LWT, stale timeout, plausibility checks and separate cached last valid SoC. 96 cell entities plus min/max/delta only after validation. No broker configuration or secrets in this repository.
