import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

import motorboy_cli


class JsonCliTests(unittest.TestCase):
    def invoke(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = motorboy_cli.main(list(args))
        return code, json.loads(output.getvalue())

    def test_version_reads_repository_lock(self):
        code, payload = self.invoke("version")
        self.assertEqual(code, 0)
        self.assertEqual(payload["version"], (ROOT.parent / "VERSION").read_text().strip())
        self.assertEqual(payload["edition"], (ROOT.parent / "EDITION").read_text().strip())
        self.assertEqual(payload["display_version"],
                         f"remap-core v{payload['version']} (edition {payload['edition']})")

    def test_profile_list_uses_existing_sources_and_unknown_target(self):
        code, payload = self.invoke("profile", "list")
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        pcx125 = next(p for p in payload["profiles"] if p["id"] == "honda-kline-pcx125-reference")
        pcx160 = next(p for p in payload["profiles"] if p["id"] == "pcx160-k1zg")
        self.assertEqual(pcx125["status"], "reference_only")
        self.assertIsNone(pcx125["pid_formulas"])
        self.assertFalse(pcx125["applicable_to_pcx160"])
        self.assertEqual(pcx160["status"], "UNKNOWN")
        self.assertIsNone(pcx160["hw_id"])

    def test_profile_show_unknown_is_explicit(self):
        code, payload = self.invoke("profile", "show", "--ecu", "pcx160-k1zg")
        self.assertEqual(code, 0)
        self.assertEqual(payload["profile"]["status"], "UNKNOWN")
        self.assertIn("ห้ามเดา", payload["profile"]["warning"])

    def test_reference_fake_live_is_labeled_not_target(self):
        code, payload = self.invoke("live", "--ecu", "pcx125-reference", "--fake")
        self.assertEqual(code, 0)
        self.assertEqual(payload["profile_status"], "reference_only")
        self.assertFalse(payload["applicable_to_pcx160"])
        self.assertEqual(payload["data_origin"], "fabricated_test_fixture")
        self.assertIn("ไม่ใช่โปรไฟล์ตรงรุ่น", payload["warning"])

    def test_fake_live_for_unknown_pcx160_returns_unknown_without_values(self):
        code, payload = self.invoke("live", "--ecu", "pcx160-k1zg", "--fake")
        self.assertEqual(code, 3)
        self.assertEqual(payload["status"], "UNKNOWN")
        self.assertIsNone(payload["data"])

    def test_reference_fake_dtc_is_explicitly_synthetic(self):
        code, payload = self.invoke("read-dtc", "--ecu", "pcx125-reference", "--fake")
        self.assertEqual(code, 0)
        self.assertEqual(payload["dtcs"], ["19-01"])
        self.assertEqual(payload["code_system"], "Honda_KLine_numeric_code_subcode")
        self.assertEqual(payload["data_origin"], "fabricated_test_fixture")
        self.assertIn("ไม่ใช่รหัสที่อ่านจาก ECU", payload["dtc_note"])

    def test_honda_reference_lookup_is_caveated_and_offline(self):
        code, payload = self.invoke("honda-kline", "explain-dlc", "--code", "21")
        self.assertEqual(code, 0)
        self.assertTrue(payload["read_only"])
        self.assertFalse(payload["hardware_access"])
        self.assertTrue(payload["match"])
        self.assertEqual(payload["applicability"], "not_established_for_target_vehicle")
        self.assertIn("California-only", payload["source_note"])

    def test_honda_reference_unknown_code_is_not_guessed(self):
        code, payload = self.invoke("honda-kline", "explain-dlc", "--code", "42")
        self.assertEqual(code, 0)
        self.assertFalse(payload["match"])
        self.assertIsNone(payload["reference_meaning"])

    def test_hardware_pilot_fails_closed_without_opening_port(self):
        code, payload = self.invoke("live", "--port", "COMx", "--ecu", "pcx160-k1zg")
        self.assertEqual(code, 3)
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["port_opened"])
        self.assertEqual(payload["status"], "UNKNOWN")

    def test_reference_hardware_fails_closed_too(self):
        code, payload = self.invoke("live", "--port", "COMx", "--ecu", "pcx125-reference")
        self.assertEqual(code, 3)
        self.assertFalse(payload["port_opened"])
        self.assertEqual(payload["error_code"], "reference_transport_not_implemented")

    def test_map_inspect_without_binary_returns_read_only_json_error(self):
        code, payload = self.invoke("map", "inspect", "--input", "missing.xdf",
                                    "--xdfkit", "missing-xdfkit")
        self.assertEqual(code, 3)
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["read_only"])
        self.assertFalse(payload["ecu_connected"])

    def test_no_write_or_clear_commands(self):
        for command in ("clear", "flash", "write"):
            with self.subTest(command=command):
                code, payload = self.invoke(command)
                self.assertEqual(code, 2)
                self.assertFalse(payload["ok"])

    def test_help_is_json(self):
        code, payload = self.invoke("--help")
        self.assertEqual(code, 0)
        self.assertTrue(payload["ok"])
        self.assertIn("profile", payload["help"])

    def test_cli_errors_are_json(self):
        code, payload = self.invoke("live")
        self.assertEqual(code, 2)
        self.assertFalse(payload["ok"])
        self.assertIn("--ecu", payload["error"])


if __name__ == "__main__":
    unittest.main()
