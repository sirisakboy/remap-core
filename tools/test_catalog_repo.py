from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from catalog_repo import build_catalog, entry_for, find_license_evidence


class CatalogTests(unittest.TestCase):
    def test_hash_size_and_default_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "sample.py").write_bytes(b"print('ok')\n")
            row = entry_for("sample.py", root)
            self.assertEqual(row["size_bytes"], 12)
            self.assertEqual(row["sha256"], hashlib.sha256(b"print('ok')\n").hexdigest())
            self.assertEqual(row["review_status"], "reference_only")
            self.assertEqual(row["license_status"], "unknown_no_nearby_license")

    def test_nearest_license_is_recorded_as_evidence_not_verified_license(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "project" / "src").mkdir(parents=True)
            (root / "project" / "LICENSE").write_text("example", encoding="utf-8")
            target = root / "project" / "src" / "code.c"
            target.write_text("int main(void) { return 0; }", encoding="utf-8")
            self.assertEqual(find_license_evidence("project/src/code.c", root), "project/LICENSE")
            self.assertEqual(entry_for("project/src/code.c", root)["license_status"], "evidence_found_unverified")

    def test_risky_material_is_excluded_from_distribution_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "ECU" / "sample.bin"
            target.parent.mkdir()
            target.write_bytes(b"\x00\x01")
            row = entry_for("ECU/sample.bin", root)
            self.assertEqual(row["group"], "vehicle_data")
            self.assertEqual(row["distribution_flag"], "exclude_until_reviewed")

    def test_catalog_order_is_stable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("z.txt", "a.txt"):
                (root / name).write_text(name, encoding="utf-8")
            rows = build_catalog(["z.txt", "a.txt"], root)
            self.assertEqual([row["path"] for row in rows], ["a.txt", "z.txt"])


if __name__ == "__main__":
    unittest.main()
