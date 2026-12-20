"""Cross-runtime golden checks: the Python and Node CLI cores must agree."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PY_CLI = ROOT / "motorboy-sdk" / "motorboy_cli.py"
JS_CLI = ROOT / "motorboy-sdk" / "node_cli.mjs"


class CliParityTests(unittest.TestCase):
    def invoke(self, runtime, args):
        if runtime == "python":
            command = [sys.executable, str(PY_CLI), *args]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT / "motorboy-sdk")
        else:
            command = ["node", str(JS_CLI), *args]
            env = os.environ.copy()
        result = subprocess.run(command, cwd=ROOT, env=env, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                timeout=10, check=False)
        self.assertEqual(result.stderr, "")
        return result.returncode, json.loads(result.stdout)

    def test_both_cores_return_identical_json_for_reference_vectors(self):
        cases = [
            ["obd2", "decode-pid", "--pid", "05", "--response", "41 05 7B"],
            ["obd2", "decode-pid", "--pid", "0B", "--response", "41 0B 64"],
            ["obd2", "decode-pid", "--pid", "0C", "--response", "41 0C 1A F8"],
            ["obd2", "decode-pid", "--pid", "11", "--response", "41 11 80"],
            ["obd2", "decode-pid", "--pid", "42", "--response", "41 42 32 1E"],
            ["obd2", "decode-dtc", "--response", "43 01 33 00 00"],
            ["honda-kline", "decode-dtc", "--status", "current", "--payload", "00 00 00 13 01 00 00 00 00"],
        ]
        for args in cases:
            with self.subTest(args=args):
                py_code, py = self.invoke("python", args)
                js_code, js = self.invoke("node", args)
                self.assertEqual(py_code, js_code)
                self.assertEqual(py, js)

    def test_both_cores_reject_wrong_service_pid_and_unsupported_write(self):
        cases = [
            ["obd2", "decode-pid", "--pid", "0C", "--response", "41 0D 1A F8"],
            ["obd2", "decode-pid", "--pid", "99", "--response", "41 99 00"],
            ["obd2", "decode-dtc", "--response", "43 01"],
            ["write"], ["flash"], ["clear"],
        ]
        for args in cases:
            with self.subTest(args=args):
                py_code, py = self.invoke("python", args)
                js_code, js = self.invoke("node", args)
                self.assertEqual(py_code, js_code)
                self.assertEqual(py["ok"], js["ok"])
                self.assertFalse(py["ok"])
                if args[0] == "obd2":
                    self.assertEqual(py["error_code"], js["error_code"])


if __name__ == "__main__":
    unittest.main()
