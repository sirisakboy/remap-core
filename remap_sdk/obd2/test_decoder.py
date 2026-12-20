from __future__ import annotations

import unittest

from remap_sdk.obd2 import (
    DecodeError,
    decode_dtc_response,
    decode_pid_response,
    decode_supported_pids,
    parse_elm_payload,
)


class ElmParserTests(unittest.TestCase):
    def test_compact_and_whitespace_responses(self) -> None:
        self.assertEqual(parse_elm_payload("SEARCHING...\r41 0C 1A F8\r>"), bytes.fromhex("41 0C 1A F8"))
        self.assertEqual(parse_elm_payload(b"410C1AF8>"), bytes.fromhex("41 0C 1A F8"))

    def test_rejects_empty_nonhex_and_status_responses(self) -> None:
        for response in ("", "NO DATA", "UNABLE TO CONNECT", "41 0G"):
            with self.subTest(response=response), self.assertRaises(DecodeError):
                parse_elm_payload(response)

    def test_rejects_odd_length_and_non_ascii(self) -> None:
        with self.assertRaises(DecodeError):
            parse_elm_payload("410")
        with self.assertRaises(DecodeError):
            parse_elm_payload(b"\xff")


class PidTests(unittest.TestCase):
    def test_supported_pid_bitmap(self) -> None:
        # Bits advertise PIDs 04 and 0C; PID 20 continuation bit is not set.
        result = decode_supported_pids("41 00 10 10 00 00")
        self.assertEqual(result, (0x04, 0x0C))

    def test_common_pid_scaling(self) -> None:
        cases = [
            (0x05, "41 05 5A", 50.0, "degC"),
            (0x0B, "410B64", 100.0, "kPa"),
            (0x0C, "41 0C 1A F8", 1726.0, "rpm"),
            (0x11, "41 11 FF", 100.0, "%"),
            (0x42, "41 42 2E E0", 12.0, "V"),
        ]
        for pid, response, expected, unit in cases:
            with self.subTest(pid=pid):
                decoded = decode_pid_response(response, pid=pid)
                self.assertAlmostEqual(decoded.value, expected)
                self.assertEqual(decoded.unit, unit)
                self.assertEqual(decoded.pid, pid)

    def test_pid_errors_are_not_silently_decoded(self) -> None:
        with self.assertRaises(DecodeError):
            decode_pid_response("41 0C 1A", pid=0x0C)
        with self.assertRaises(DecodeError):
            decode_pid_response("41 05 40", pid=0x0C)
        with self.assertRaises(DecodeError):
            decode_pid_response("41 99 00", pid=0x99)
        with self.assertRaises(ValueError):
            decode_pid_response("41 0C 00 00", pid=True)


class DtcTests(unittest.TestCase):
    def test_generic_dtc_decode_and_padding(self) -> None:
        # 03 01 33 -> P0133; 00 00 is unused padding.
        self.assertEqual(decode_dtc_response("43 01 33 00 00"), ("P0133",))
        self.assertEqual(decode_dtc_response("43 00 00"), ())

    def test_rejects_negative_and_truncated_responses(self) -> None:
        with self.assertRaises(DecodeError):
            decode_dtc_response("7F 03 11")
        with self.assertRaises(DecodeError):
            decode_dtc_response("43 01")
        with self.assertRaises(DecodeError):
            decode_dtc_response("41 03 01 33")


if __name__ == "__main__":
    unittest.main()
