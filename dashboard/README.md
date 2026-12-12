# Kangoo Z.E. 33 dashboard

Responsive Home Assistant storage-mode dashboard with eight views: Aktuell, Batterie, Historie, Ladevorgänge, Diagnose, Einstellungen, OBD-Messwerte and Batteriediagnose. Exported from the deployed dashboard on 2026-12-12. Installation-specific FRITZ!Box device tracker omitted from the public export. Entity IDs are examples from the WiCAN integration and may need adaptation.

## Installation / update

1. Install the ApexCharts Card and Plotly Graph Card via Home Assistant Marketplace/HACS.
2. Copy [kangoo-cell-matrix-card.js](kangoo-cell-matrix-card.js) to `/config/www/kangoo-cell-matrix-card.js` on Home Assistant. Alternatively register the exact JS source as an inline module resource through the dashboard resource API (as on the original installation); do not register both.
3. In Settings → Dashboards → Resources add `/local/kangoo-cell-matrix-card.js?v=1` as JavaScript module. Increment the version query when updating the file. Hard-refresh the browser (Ctrl+F5).
4. Import the full dashboard JSON into a storage-mode dashboard using the raw configuration editor (JSON is valid YAML), or use the Lovelace API. Back up the existing dashboard before replacing it. The standalone [battery diagnosis view](kangoo-batteriediagnose.json) and [OBD view](kangoo-obd-messwerte.json) may be used separately.
5. Check the WiCAN entity IDs and adapt existing evcc/RSSI/SoC helper references for your installation. Add your own router reachability tile if needed. Do not copy private URLs, credentials or vehicle identifiers into the repository.

## Battery diagnosis

The Plotly bar chart displays 96 individual cell voltages, with a dynamic Y-axis and minimum/maximum colors only for a complete set. The cell matrix uses 12 columns at desktop widths, 8/6/4 at smaller widths, and shows cell number and voltage to three decimals. Summary tiles calculate min, max, difference and sum from the 96 eligible individual readings. Relative colors indicate the distribution, not absolute safety limits. Missing cells are grey; incomplete datasets are not marked with global extrema.

The existing 120-second HA reception-age check, ECU-online condition and 2–5 V display plausibility range are retained. The timestamp uses last_reported (fallback last_updated in frontend JS). Reception age is not proof of actual synchronized measurement time in the vehicle. The firmware summary and temperature cards retain their previous validation rules; experimental profile and temperature conversion remain subject to vehicle validation.

Deployment: HA config write/readback and inline resource creation confirmed; no browser rendering or complete live 96-cell test confirmed. No firmware, vehicle polling or CAN changes. No credentials or live measurement snapshots in this export.

Full export: [kangoo-ze33-dashboard.json](kangoo-ze33-dashboard.json).
