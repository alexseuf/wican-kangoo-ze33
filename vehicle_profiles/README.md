# Vehicle profiles

`kangoo-ze-upstream.json` is the unchanged official WiCAN profile from https://github.com/meatpiHQ/wican-fw/blob/b44b3998f4ebf7c4b4eeb8ad12df75738de67c10/vehicle_profiles/renault/kangoo-ze.json (GPLv3 upstream). It has 10 PID requests. It is a source fragment, not a standalone upload package; see upstream vehicle_profiles/README.md and .vehicle_profiles/params.json for merging and metadata.

Candidate expansion: https://github.com/meatpiHQ/wican-fw/pull/1055 (open, tested on Zoe R90/R110, not Kangoo). Review CanZE and OVMS sources. Investigate LBC 0x79B / response 0x7BB, service 0x21 PIDs 0x41 and 0x42, min/max and temperatures. Do not enable until actual addressing, response format, ISO-TP reconstruction, offsets and cell count are verified. Preserve ECU selection for every request. Confirm cell sum vs pack voltage; treat stale or incomplete responses as unavailable. Do not label 22320C as energy or mean voltage without vehicle-specific verification (upstream Kangoo labels it HV_AV; Zoe PR uses it for energy).

Desired fast signals: SoC, pack V/A, DC power; slow signals: SoH, temperatures, cell voltage scan. Choose polling periods based on measured scan duration and bus load.
