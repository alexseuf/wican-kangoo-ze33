# SPDX-License-Identifier: GPL-3.0-only
import unittest

from vehicle_profiles.kangoo_soc import decode_soc_response


class KangooSocResponseTest(unittest.TestCase):
    def test_decodes_single_frame_with_optional_padding(self):
        for response in ("05 62 20 02 0F F6", "05 62 20 02 0F F6 AA AA"):
            with self.subTest(response=response):
                self.assertEqual(
                    decode_soc_response(
                        0x7EC, bytes.fromhex(response), extended=False, remote=False
                    ),
                    81.72,
                )

    def test_rejects_mismatched_address_or_frame_type(self):
        data = bytes.fromhex("05 62 20 02 0F F6")
        for can_id, extended, remote in (
            (0x7E8, False, False),
            (0x7EC, True, False),
            (0x7EC, False, True),
        ):
            with self.subTest(can_id=can_id, extended=extended, remote=remote):
                self.assertIsNone(
                    decode_soc_response(can_id, data, extended=extended, remote=remote)
                )

    def test_rejects_invalid_single_frame(self):
        for response in (
            "03 7F 22 31",            # negative response
            "05 62 20 05 0F F6",      # wrong DID
            "05 62 20 02 0F",         # truncated
            "07 62 20 02 0F F6",      # length exceeds bytes present
            "04 62 20 02 0F F6",      # declared data too short
            "10 09 62 20 02 0F F6",   # multi-frame response
            "05 62 20 02 13 89",      # above 100%
        ):
            with self.subTest(response=response):
                self.assertIsNone(
                    decode_soc_response(
                        0x7EC, bytes.fromhex(response), extended=False, remote=False
                    )
                )
