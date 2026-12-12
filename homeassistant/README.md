# Home Assistant (planned)

Local MQTT via WiCAN with discovery where available. Start with SoC, SoH, pack V/A, 12 V, temperature and range. Derived power = V*A after validating current sign convention. Keep AC power distinct from DC power. Add last valid sample timestamp, availability/LWT, stale timeout, plausibility checks and separate cached last valid SoC. 96 cell entities plus min/max/delta only after validation. No broker configuration or secrets in this repository.

## Low-voltage supply diagnostics (planned)

Expose vehicle-reported LV_V from Kangoo PID 222005, [B4:B5]*0.01 V, after validating against physical measurement. Include timestamp, availability, sampled min/max per charging session and history. Mark stale values unavailable; do not replace them with zero. These data support the later OBD power-supply evaluation but do not represent instantaneous voltage at the adapter, capture transient peaks, or provide standalone overvoltage protection.

## Verified Kangoo OBD values

The storage dashboard view [OBD-Messwerte](../dashboard/kangoo-obd-messwerte.json) uses the existing WiCAN webhook entities. It adds no duplicate sensors, synthetic values, credentials or command controls. The view uses the [nine-value vehicle catalog](../vehicle_profiles/kangoo-ze33-verified-car-data.json). It shows HV_AV under its original profile name pending verification of its physical meaning. HV_V is omitted until the raw value and its range check have been verified.

The adapter can retain this profile and start in Silent/SLCAN. Its native AutoPID path can make a startup request even with cyclic polling disabled. Continuous unattended polling requires a verified ignition or operating-state signal and a tested stop when that signal expires or the vehicle goes to sleep. Charge status, network reachability and a previously received CAN frame alone do not provide this interlock. Preserve the existing CAN guard, with no change to hardware bus-off behavior.
