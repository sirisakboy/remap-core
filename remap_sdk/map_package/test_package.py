from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from remap_sdk.map_package import PackageError, build_package, verify_package
from remap_sdk.map_package.package import _zip_info


class PackageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.definition = self.root / "fuel.xdf"
        self.definition.write_text("<XDFFORMAT version='1.70'><XDFHEADER/></XDFFORMAT>\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def build(self, output: str = "one.remappack") -> Path:
        return build_package(
            [self.definition], self.root / output,
            package_id="test-profile-v1", source="synthetic fixture", license_id="CC0-1.0",
        )

    def test_build_verify_and_manifest_hashes(self) -> None:
        package = self.build()
        manifest = verify_package(package)
        self.assertEqual(manifest["package_status"], "candidate")
        self.assertEqual(manifest["files"][0]["path"], "fuel.xdf")
        self.assertEqual(manifest["files"][0]["sha256"], hashlib.sha256(self.definition.read_bytes()).hexdigest())
        self.assertIn("contains no ECU firmware image", manifest["limitations"][0])

    def test_package_build_is_byte_deterministic(self) -> None:
        first = self.build("first.remappack").read_bytes()
        second = self.build("second.remappack").read_bytes()
        self.assertEqual(first, second)

    def test_existing_output_is_not_overwritten(self) -> None:
        target = self.root / "existing.remappack"
        target.write_bytes(b"keep")
        with self.assertRaisesRegex(PackageError, "refusing overwrite"):
            build_package([self.definition], target, package_id="test-profile-v1", source="src", license_id="license")
        self.assertEqual(target.read_bytes(), b"keep")

    def test_rejects_firmware_binary_and_symlink_sources(self) -> None:
        firmware = self.root / "image.bin"
        firmware.write_bytes(b"\x00\x01")
        with self.assertRaisesRegex(PackageError, "unsupported definition file type"):
            build_package([firmware], self.root / "bad.remappack", package_id="test-profile-v1", source="src", license_id="license")
        link = self.root / "linked.xdf"
        link.symlink_to(self.definition)
        with self.assertRaisesRegex(PackageError, "non-symlink"):
            build_package([link], self.root / "link.remappack", package_id="test-profile-v1", source="src", license_id="license")

    def test_rejects_duplicate_basenames_and_empty_definitions(self) -> None:
        other_dir = self.root / "other"
        other_dir.mkdir()
        other = other_dir / "fuel.xdf"
        other.write_text("different", encoding="utf-8")
        with self.assertRaisesRegex(PackageError, "duplicate definition filename"):
            build_package([self.definition, other], self.root / "dup.remappack", package_id="test-profile-v1", source="src", license_id="license")
        with self.assertRaisesRegex(PackageError, "at least one"):
            build_package([], self.root / "empty.remappack", package_id="test-profile-v1", source="src", license_id="license")

    def test_tampered_content_fails_digest_check(self) -> None:
        package = self.build()
        tampered = self.root / "tampered.remappack"
        with zipfile.ZipFile(package) as source:
            manifest = source.read("manifest.json")
        with zipfile.ZipFile(tampered, "w") as archive:
            archive.writestr(_zip_info("manifest.json"), manifest)
            archive.writestr(_zip_info("fuel.xdf"), b"altered")
        with self.assertRaisesRegex(PackageError, "mismatch"):
            verify_package(tampered)

    def test_rejects_path_traversal_and_duplicate_archive_entries(self) -> None:
        traversal = self.root / "traversal.remappack"
        manifest = {
            "schema_version": 1, "package_id": "test-profile-v1", "package_status": "candidate",
            "provenance": {"source": "src", "license": "license"},
            "files": [{"path": "../escape.xdf", "size_bytes": 1, "sha256": hashlib.sha256(b"x").hexdigest()}],
            "limitations": [],
        }
        with zipfile.ZipFile(traversal, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("../escape.xdf", b"x")
        with self.assertRaisesRegex(PackageError, "unsafe"):
            verify_package(traversal)

        duplicate = self.root / "duplicate.remappack"
        with zipfile.ZipFile(duplicate, "w") as archive:
            archive.writestr("manifest.json", b"{}")
            archive.writestr("fuel.xdf", b"a")
            archive.writestr("fuel.xdf", b"b")
        with self.assertRaisesRegex(PackageError, "duplicate archive"):
            verify_package(duplicate)

    def test_rejects_bad_manifest_json_and_duplicate_keys(self) -> None:
        for manifest in (b"not-json", b'{"schema_version":1,"schema_version":1}'):
            path = self.root / f"bad-{len(manifest)}.remappack"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("manifest.json", manifest)
                archive.writestr("fuel.xdf", b"x")
            with self.subTest(manifest=manifest), self.assertRaises(PackageError):
                verify_package(path)

    def test_rejects_non_candidate_manifest_and_extra_archive_files(self) -> None:
        valid = self.build()
        with zipfile.ZipFile(valid) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            content = archive.read("fuel.xdf")
        manifest["package_status"] = "write_verified"
        bad_status = self.root / "bad-status.remappack"
        with zipfile.ZipFile(bad_status, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("fuel.xdf", content)
        with self.assertRaisesRegex(PackageError, "status must remain candidate"):
            verify_package(bad_status)

        extra = self.root / "extra.remappack"
        manifest["package_status"] = "candidate"
        with zipfile.ZipFile(extra, "w") as archive:
            archive.writestr("manifest.json", json.dumps(manifest))
            archive.writestr("fuel.xdf", content)
            archive.writestr("other.xdf", b"unexpected")
        with self.assertRaisesRegex(PackageError, "do not match manifest"):
            verify_package(extra)

    def test_rejects_invalid_ids_and_missing_provenance(self) -> None:
        with self.assertRaises(PackageError):
            build_package([self.definition], self.root / "bad-id.remappack", package_id="../x", source="src", license_id="license")
        with self.assertRaises(PackageError):
            build_package([self.definition], self.root / "bad-source.remappack", package_id="valid-id", source="", license_id="license")


if __name__ == "__main__":
    unittest.main()
