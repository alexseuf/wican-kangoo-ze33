# Home Assistant (initial dashboard deployed)

Local MQTT via WiCAN with discovery where available. Start with SoC, SoH, pack V/A, 12 V, temperature and range. Derived power = V*A after validating current sign convention. Keep AC power distinct from DC power. Add last valid sample timestamp, availability/LWT, stale timeout, plausibility checks and separate cached last valid SoC. 96 cell entities plus min/max/delta only after validation. No broker configuration or secrets in this repository.

## Low-voltage supply diagnostics (planned)

Expose vehicle-reported LV_V from Kangoo PID 222005, [B4:B5]*0.01 V, after validating against physical measurement. Include timestamp, availability, sampled min/max per charging session and history. Mark stale values unavailable; do not replace them with zero. These data support the later OBD power-supply evaluation but do not represent instantaneous voltage at the adapter, capture transient peaks, or provide standalone overvoltage protection.

## Official MeatPi integration path

Canonical repository: https://github.com/meatpiHQ/ha-wican (Home Assistant domain wican; formerly jay-oswald/ha-wican). It receives HTTP webhook pushes from the adapter with AutoPID enabled. MQTT remains a separate supported transport and was verified for passive CAN forwarding.

On the deployment instance, the Marketplace is available but the MeatPi repository is absent from the catalog. Adding the canonical custom repository was attempted and refused with warning_not_accepted. The operator must explicitly read and accept the Marketplace community-code warning before retrying. No integration was installed or activated and Home Assistant was not restarted. Do not bypass this gate.

The current LILYGO firmware must remain listen-only until active diagnostics receive separate approval. Validate webhook compatibility and actual AutoPID telemetry before binding entities. Do not enable stock firmware updates for the custom LILYGO hardware; only use verified board-specific firmware. Keep last-seen and connected status visible; default to unavailable for stale telemetry. High-volume cell sensors require explicit enablement once validated.

The initial dashboard already uses existing evcc entities and clearly marks pending telemetry. See [dashboard export](../dashboard/kangoo-ze33.json).
