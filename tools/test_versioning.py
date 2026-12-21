from pathlib import Path
import tempfile
import unittest

from versioning import (
    VersionError,
    edition,
    release_version,
    semver_projection,
    validate_tool_versions,
)

ROOT = Path(__file__).resolve().parents[1]


class VersionLockTests(unittest.TestCase):
    def test_repository_version_and_all_tool_manifests_are_synchronized(self):
        current_version = (ROOT / "VERSION").read_text(encoding="ascii").strip()
        self.assertEqual(release_version(ROOT), current_version)
        self.assertRegex(edition(ROOT), r"^\d{4}-\d{2}$")
        self.assertEqual(semver_projection(current_version), f"4.5.{int(current_version.rsplit('.', 1)[1])}")
        self.assertEqual(validate_tool_versions(ROOT), [])

    def test_patch_width_and_base_are_locked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "VERSION").write_text("4.6.001\n", encoding="ascii")
            with self.assertRaises(VersionError):
                release_version(root)
            (root / "VERSION").write_text("4.5.01\n", encoding="ascii")
            with self.assertRaises(VersionError):
                release_version(root)

    def test_edition_must_be_valid_year_month(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for invalid in ("2026-13", "2026-2", "latest"):
                (root / "EDITION").write_text(invalid + "\n", encoding="ascii")
                with self.subTest(value=invalid), self.assertRaises(VersionError):
                    edition(root)

    def test_semver_projection_uses_numeric_patch_not_zero_padded_text(self):
        for version, expected in (("4.5.001", "4.5.1"),
                                  ("4.5.010", "4.5.10"),
                                  ("4.5.999", "4.5.999")):
            with self.subTest(version=version):
                self.assertEqual(semver_projection(version), expected)


if __name__ == "__main__":
    unittest.main()
