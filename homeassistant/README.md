# Home Assistant (initial dashboard deployed)

Local MQTT via WiCAN with discovery where available. Start with SoC, SoH, pack V/A, 12 V, temperature and range. Derived power = V*A after validating current sign convention. Keep AC power distinct from DC power. Add last valid sample timestamp, availability/LWT, stale timeout, plausibility checks and separate cached last valid SoC. 96 cell entities plus min/max/delta only after validation. No broker configuration or secrets in this repository.

## Low-voltage supply diagnostics (planned)

Expose vehicle-reported LV_V from Kangoo PID 222005, [B4:B5]*0.01 V, after validating against physical measurement. Include timestamp, availability, sampled min/max per charging session and history. Mark stale values unavailable; do not replace them with zero. These data support the later OBD power-supply evaluation but do not represent instantaneous voltage at the adapter, capture transient peaks, or provide standalone overvoltage protection.

## Official MeatPi integration path

Canonical repository: https://github.com/meatpiHQ/ha-wican (Home Assistant domain wican; formerly jay-oswald/ha-wican). It receives HTTP webhook pushes from the adapter with AutoPID enabled. MQTT remains a separate supported transport and was verified for passive CAN forwarding.

The operator accepted the Marketplace warning, official repository was added, revision f7f0b20 installed, Home Assistant restarted, and WiCAN config entry loaded. Diagnostic entities are present and webhook registration was confirmed by the operator. No telemetry push has yet been confirmed. The installed snapshot is older than the current README of the upstream project; its stale-data behavior needs validation.

The current LILYGO firmware must remain listen-only until active diagnostics receive separate approval. Validate webhook compatibility and actual AutoPID telemetry before binding entities. Do not enable stock firmware updates for the custom LILYGO hardware; only use verified board-specific firmware. Keep last-seen and connected status visible; default to unavailable for stale telemetry. High-volume cell sensors require explicit enablement once validated.

The initial dashboard already uses existing evcc entities and clearly marks pending telemetry. See [dashboard export](../dashboard/kangoo-ze33.json).

Status-only firmware overlay: https://github.com/alexseuf/wican-kangoo-ze33/tree/lilygo-wican-port/firmware/status-webhook . The pinned original transport only supports HTTP, whereas HA registered HTTPS. New firmware candidate adds independent device status posts with certificate verification and no active CAN. CI and bench acceptance are required before use. Do not commit webhook URLs or credentials.

RSSI telemetry uses the firmware's actual station AP RSSI in dBm, and is also carried in the dynamic sensor envelope for compatibility with the installed WiCAN version. Create a measurement/signal_strength/dBm template helper named Kangoo WLAN Signalstärke with a unique WiCAN RSSI source and a freshness check; missing data must remain unavailable. Dashboard already deployed; verify source entity, updates and offline behavior after OTA.

The deployed v0.01 board has confirmed real RSSI and uptime over the LAN HTTP webhook. External HTTPS failed during connection setup; do not disable certificate checks. The RSSI helper now binds the actual discovered sensor directly, with an age check. v0.02 preserves an existing manually configured RFC1918 local webhook when HA re-registers the same webhook path using HTTPS; deliberate changes can use replace_url:true. Numeric voltage is null when unmeasured. Keep all private URLs and webhook IDs out of GitHub.

v0.03: sensor.kangoo_obd_soc is a numeric template helper expecting sensor.wican_device_soc, unavailable before actual validated data; checks range and last report age. Dashboard shows live SoC and 24-hour history when available, plus registry firmware version. No active controls. The isolated bench firmware sends null SOC rather than fixture readings. The WiCAN local lifecycle fix was installed and validated across Core restart and integration reload; future Marketplace upgrades may overwrite the patch.

## v0.18 diagnostic coverage

See [local integration diagnostics overlay](ha-wican-fix/README.md#lilygo-firmware-diagnostics-2026-12-13) and [sanitized live inventory](ha-wican-fix/integration-inventory.json). Existing vehicle sensors retained; direct diagnostics are optional and not yet installed. Live dashboard updated and exported.

## Experimental BMS lifetime values — 2026-12-13
Candidate v0.20 commit 0874663ca0861ef50ced70556580973433e41287 on test/lilygo-v020-bms-counters (based on unpromoted v0.19). Optional catalog adds 2166 BMS_QUICK_CHARGE_COUNT and BMS_NORMAL_CHARGE_COUNT plus 2161 BMS_SOH_MIN (provisional mapping); 120 total vehicle values including existing 6 summaries. Existing profiles unchanged. Source and length checks, 300s interval, 315s freshness, no activation or flash; full/partial counts and other candidate parameters withheld. Profile/browser CI passed; ESP32 build 49114927793 in progress at readback. Live HA Batteriediagnose now has Batterielebensdauer und Ladehistorie section with three dynamically discovered WiCAN sensor names scoped to the existing device. Template tested with absent values, dashboard save and readback verified. No sensor values yet, no claim of actual vehicle verification, no integration Python changes. Dashboard export excludes local router tracker as before. [Candidate](https://github.com/alexseuf/wican-kangoo-ze33/tree/test/lilygo-v020-bms-counters), [CI](https://github.com/alexseuf/wican-kangoo-ze33/actions/runs/49114927793).
