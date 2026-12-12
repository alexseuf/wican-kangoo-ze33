# Vehicle profiles

`kangoo-ze-upstream.json` is the unchanged official WiCAN profile from https://github.com/meatpiHQ/wican-fw/blob/b44b3998f4ebf7c4b4eeb8ad12df75738de67c10/vehicle_profiles/renault/kangoo-ze.json (GPLv3 upstream). It has 10 PID requests. It is a source fragment, not a standalone upload package; see upstream vehicle_profiles/README.md and .vehicle_profiles/params.json for merging and metadata.

Candidate expansion: https://github.com/meatpiHQ/wican-fw/pull/1055 (open, tested on Zoe R90/R110, not Kangoo). Review CanZE and OVMS sources. Investigate LBC 0x79B / response 0x7BB, service 0x21 PIDs 0x41 and 0x42, min/max and temperatures. Do not enable until actual addressing, response format, ISO-TP reconstruction, offsets and cell count are verified. Preserve ECU selection for every request. Confirm cell sum vs pack voltage; treat stale or incomplete responses as unavailable. Do not label 22320C as energy or mean voltage without vehicle-specific verification (upstream Kangoo labels it HV_AV; Zoe PR uses it for energy).

Desired fast signals: SoC, pack V/A, DC power; slow signals: SoH, temperatures, cell voltage scan. Choose polling periods based on measured scan duration and bus load.

## Offline review of the official profile

The checked-in profile matches the file at the pinned upstream commit, and the same ten requests and formulas appear in its merged profile. All ten requests use UDS ReadDataByIdentifier (`0x22`). The sole initialization command, `ATSP6;`, selects standard CAN at 500 kbit/s. A scan of the 30-second passive capture found no ISO-TP single-frame or first-frame positive response signatures for these DIDs. The capture therefore does not identify a responding ECU or validate a conversion.

The profile does not specify a physical request header or exact response filter. A fresh upstream ELM327 configuration with no explicit header would use functional addressing, and its default filter admits a range of response IDs. The upstream custom/specific AutoPID path passes bytes to the expression evaluator without verifying the expected positive SID and DID and without passing a data length. It can also concatenate bytes across response frames. Keep the profile unloaded on the listen-only bench build.

Before enabling a vehicle test, establish one verified physical request/response ECU pair and one allowed DID. Validate the received CAN ID, positive SID and DID, the ISO-TP length and sequence, and the byte bounds for the expression. Reject negative, mismatched and incomplete responses. Mark the result unavailable on timeout instead of reusing it as a fresh value. Test these cases offline before authorizing a bounded vehicle request.
