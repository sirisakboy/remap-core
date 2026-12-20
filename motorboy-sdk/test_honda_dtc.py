import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

import motorboy_cli
from core.honda_dtc import HondaDtcPayloadError, decode_honda_dtc_payload


class HondaKLineDtcTests(unittest.TestCase):
    def test_decodes_motorcycle_numeric_pair_from_eculib_layout(self):
        result = decode_honda_dtc_payload("00 00 00 13 01 00 00 00 00", status="current")
        self.assertEqual(result["dtcs"], ["19-01"])
        self.assertEqual(result["code_system"], "Honda_KLine_numeric_code_subcode")
        self.assertTrue(result["terminator_seen"])
        self.assertTrue(result["read_only"])
        self.assertFalse(result["hardware_access"])
        self.assertEqual(result["profile_applicability"], "not_established")
        self.assertNotIn("P00023", result["dtcs"])

    def test_supports_multiple_pairs_and_three_digit_decimal_codes(self):
        result = decode_honda_dtc_payload("00 00 01 07 01 6B 01 34 01", status="past")
        self.assertEqual(result["dtcs"], ["07-01", "107-01", "52-01"])
        self.assertFalse(result["terminator_seen"])

    def test_rejects_short_payload_and_invalid_status(self):
        with self.assertRaises(HondaDtcPayloadError):
            decode_honda_dtc_payload("00 00 00 13", status="current")
        with self.assertRaises(HondaDtcPayloadError):
            decode_honda_dtc_payload("00 00 00 13 01 00 00 00 00", status="stored")

    def test_cli_is_json_and_uses_honda_kline_namespace(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = motorboy_cli.main(["honda-kline", "decode-dtc", "--status", "current",
                                      "--payload", "00 00 00 13 01 00 00 00 00"])
        payload = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(payload["operation"], "honda_kline.decode_dtc_payload")
        self.assertEqual(payload["dtcs"], ["19-01"])


if __name__ == "__main__":
    unittest.main()
