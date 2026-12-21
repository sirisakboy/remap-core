from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "remap_sdk", *args], cwd=ROOT,
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        env={**os.environ, "PYTHONPATH": str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", "")},
    )


def profile_data(profile_id: str = "synthetic-profile") -> dict:
    return {
        "schema_version": 1,
        "profile_id": profile_id,
        "status": "candidate",
        "target": {"make": "Synthetic", "model": "Demo", "module": "engine_ecu"},
        "match_fields": {"ecu_part_number": "P-001"},
        "provenance": {
            "source": "synthetic test fixture", "license": "CC0-1.0",
            "content_sha256": hashlib.sha256(b"synthetic").hexdigest(),
        },
        "operations": ["identify"], "maps": [],
    }


class CliTests(unittest.TestCase):
    def test_version_reads_repository_lock(self) -> None:
        result = run_cli("version")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        version = (ROOT / "VERSION").read_text(encoding="ascii").strip()
        self.assertEqual(payload["version"], version)
        edition = (ROOT / "EDITION").read_text(encoding="ascii").strip()
        self.assertEqual(payload["edition"], edition)
        self.assertEqual(payload["display_version"], f"remap-core v{version} (edition {edition})")

    def test_help_and_obd_decode_commands(self) -> None:
        help_result = run_cli("--help")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("Hardware-free", help_result.stdout)

        pid = run_cli("obd", "pid", "--pid", "0x0C", "--response", "41 0C 1A F8")
        self.assertEqual(pid.returncode, 0, pid.stdout + pid.stderr)
        self.assertEqual(json.loads(pid.stdout)["value"], 1726.0)

        dtc = run_cli("obd", "dtc", "--response", "43 01 33 00 00")
        self.assertEqual(json.loads(dtc.stdout)["dtcs"], ["P0133"])

        supported = run_cli("obd", "supported", "--response", "41 00 10 10 00 00")
        self.assertEqual(json.loads(supported.stdout)["supported_pids"], ["0x04", "0x0C"])

    def test_package_create_verify_cli(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            definition = root / "example.xdf"
            definition.write_text("<xdf/>\n", encoding="utf-8")
            package = root / "example.remappack"
            created = run_cli(
                "package", "create", "--id", "synthetic-map-v1", "--source", "test fixture",
                "--license", "CC0-1.0", "--output", str(package), str(definition),
            )
            self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
            self.assertEqual(json.loads(created.stdout)["package_status"], "candidate")
            verified = run_cli("package", "verify", str(package))
            self.assertEqual(verified.returncode, 0, verified.stdout + verified.stderr)
            self.assertTrue(json.loads(verified.stdout)["ok"])
            rerun = run_cli(
                "package", "create", "--id", "synthetic-map-v1", "--source", "test fixture",
                "--license", "CC0-1.0", "--output", str(package), str(definition),
            )
            self.assertEqual(rerun.returncode, 1)
            self.assertIn("refusing overwrite", json.loads(rerun.stdout)["error"])

    def test_profile_validate_and_resolve_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            profiles = root / "profiles"
            profiles.mkdir()
            (profiles / "one.json").write_text(json.dumps(profile_data()), encoding="utf-8")
            identity = root / "identity.json"
            identity.write_text(json.dumps({
                "make": "Synthetic", "model": "Demo", "module": "engine_ecu",
                "ecu_part_number": "P-001",
            }), encoding="utf-8")

            valid = run_cli("profile", "validate", str(profiles / "one.json"))
            self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
            exact = run_cli("profile", "resolve", str(profiles), "--identity", str(identity))
            self.assertEqual(exact.returncode, 0, exact.stdout + exact.stderr)
            payload = json.loads(exact.stdout)
            self.assertEqual(payload["match_status"], "exact")
            self.assertEqual(payload["profile_status"], "candidate")

            identity.write_text(json.dumps({"make": "Synthetic"}), encoding="utf-8")
            unknown = run_cli("profile", "resolve", str(profiles), "--identity", str(identity))
            self.assertEqual(unknown.returncode, 2)
            self.assertEqual(json.loads(unknown.stdout)["match_status"], "unknown")

            (profiles / "two.json").write_text(json.dumps(profile_data("synthetic-profile-two")), encoding="utf-8")
            identity.write_text(json.dumps({
                "make": "Synthetic", "model": "Demo", "module": "engine_ecu",
                "ecu_part_number": "P-001",
            }), encoding="utf-8")
            ambiguous = run_cli("profile", "resolve", str(profiles), "--identity", str(identity))
            self.assertEqual(ambiguous.returncode, 3)
            self.assertEqual(json.loads(ambiguous.stdout)["match_status"], "ambiguous")

    def test_errors_are_json_and_nonzero(self) -> None:
        result = run_cli("obd", "pid", "--pid", "0x0C", "--response", "NO DATA")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["ok"])
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
