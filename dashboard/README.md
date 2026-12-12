# Kangoo Z.E. 33 dashboard

Initial responsive six-view dashboard deployed in Home Assistant on 2026-12-12 and configuration readback verified. [Storage dashboard configuration](kangoo-ze33.json) is a reusable export; existing evcc entity IDs are examples from the deployed config and may need adaptation on other installations. No live measurements, credentials, private URLs or vehicle identifiers are included.

Views: Aktuell, Batterie, Historie, Ladevorgänge, Diagnose, Einstellungen. Currently binds existing evcc capacity, charge limits and cumulative charging statistics. Unavailable WiCAN telemetry is explicitly marked as pending, not simulated. No write controls or firmware update controls are included.

Next: bind validated MeatPi/WiCAN entities by their actual registry IDs. SoC, charging state, pack voltage/current and DC/AC power; history with separate axes where supported; cell voltages, min/max/delta and module temperatures only after vehicle validation; link availability, last valid data age, invalid responses and firmware version. Use unavailable rather than synthetic zero. Do not treat cached values as live.

Diagnostic view updated with existing WiCAN status entities after installation on 2026-12-12. The router tracker is a separate reachability indication, not proof of telemetry freshness. Vehicle values remain pending. No firmware update action is exposed.
The public export omits the installation-specific router device tracker; add your local adapter tracker if needed.

RSSI tile and 24-hour ApexCharts history (fixed -100 to -30 dBm) added and configuration readback verified. The dashboard references the template helper sensor.kangoo_wlan_signalstarke, which remains unavailable until telemetry is received. On a new installation create that helper or adapt the entity ID. No rendered screenshot or real history verified yet.

v0.03 preparation: added sensor.kangoo_obd_soc tiles and history graph, firmware registry version in Diagnose. The helper is installed but unavailable until actual valid data arrives. Expected upstream dynamic sensor ID must be confirmed after OTA. No bench fixture values are represented as vehicle telemetry.
