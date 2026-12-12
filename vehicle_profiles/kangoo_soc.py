# SPDX-License-Identifier: GPL-3.0-only
"""Offline decoder for a candidate Kangoo EVC state-of-charge response."""

EVC_RESPONSE_ID = 0x7EC
SOC_POSITIVE_RESPONSE = bytes.fromhex("62 20 02")


def decode_soc_response(
    can_id: int, data: bytes, *, extended: bool, remote: bool
) -> float | None:
    """Return percent for a valid classic ISO-TP single frame."""
    if extended or remote or can_id != EVC_RESPONSE_ID or not 6 <= len(data) <= 8:
        return None

    length = data[0]
    if not 5 <= length <= len(data) - 1 or data[1:4] != SOC_POSITIVE_RESPONSE:
        return None

    hundredths = int.from_bytes(data[4:6], "big") * 2
    if hundredths > 10_000:
        return None
    return hundredths / 100
