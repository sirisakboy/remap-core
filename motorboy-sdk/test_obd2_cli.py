import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

import motorboy_cli
from core.obd2_cli import decode_dtc_record, decode_pid_record


class OBD2CliCoreTests(unittest.TestCase):
    def invoke(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = motorboy_cli.main(list(args))
        return code, json.loads(output.getvalue())

    def test_pids_against_generic_sae_reference_vectors(self):
        cases = [
            ("05", "41 05 7B", 83.0, "A - 40", "degC"),
            ("0B", "41 0B 64", 100.0, "A", "kPa"),
            ("0C", "41 0C 1A F8", 1726.0, "(256*A + B) / 4", "rpm"),
            ("11", "41 11 80", 12800 / 255, "100*A / 255", "percent"),
            ("42", "41 42 32 1E", 12.83, "(256*A + B) / 1000", "V"),
        ]
        for pid, response, expected, formula, unit in cases:
            with self.subTest(pid=pid):
                result = decode_pid_record(response, int(pid, 16))
                self.assertAlmostEqual(result["value"], expected)
                self.assertEqual(result["pid"]["formula"], formula)
                self.assertEqual(result["pid"]["unit"], unit)
                self.assertTrue(result["read_only"])
                self.assertFalse(result["hardware_access"])
                self.assertEqual(result["vehicle_applicability"], "not_established")

    def test_dtc_generic_encoding_and_zero_padding(self):
        self.assertEqual(decode_dtc_record("43 01 33 00 00")["dtcs"], ["P0133"])
        self.assertEqual(decode_dtc_record("43 00 00")["dtcs"], [])

    def test_json_cli_success_and_fail_closed_errors(self):
        code, result = self.invoke("obd2", "decode-pid", "--pid", "0C", "--response", "41 0C 1A F8")
        self.assertEqual(code, 0)
        self.assertEqual(result["pid"]["hex"], "0C")
        self.assertEqual(result["value"], 1726.0)
        for args in [
            ("obd2", "decode-pid", "--pid", "0C", "--response", "41 0D 1A F8"),
            ("obd2", "decode-pid", "--pid", "99", "--response", "41 99 00"),
            ("obd2", "decode-dtc", "--response", "43 01"),
            ("obd2", "decode-pid", "--pid", "0C", "--response", "7F 01 11"),
        ]:
            with self.subTest(args=args):
                code, result = self.invoke(*args)
                self.assertEqual(code, 3)
                self.assertFalse(result["ok"])
                self.assertFalse(result["hardware_access"])

    def test_unsupported_write_like_commands_remain_unavailable(self):
        for command in ("clear", "flash", "write"):
            code, result = self.invoke(command)
            self.assertEqual(code, 2)
            self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
