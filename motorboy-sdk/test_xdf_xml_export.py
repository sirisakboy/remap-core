import tempfile
import unittest
from pathlib import Path

from xdf_xml_export import export_one, inspect_xdf


class XdfXmlExportTests(unittest.TestCase):
    def test_exports_well_formed_xml_as_byte_identical_new_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source.xdf"
            dst = root / "out" / "copy.xdf"
            original = b'<?xml version="1.0"?><XDFFORMAT><XDFTABLE name="test"/></XDFFORMAT>'
            src.write_bytes(original)
            result = export_one(src, dst)
            self.assertEqual(result["status"], "exported_xml_copy")
            self.assertEqual(dst.read_bytes(), original)
            self.assertEqual(src.read_bytes(), original)

    def test_refuses_non_xml_binary_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, dst = root / "locked.xdf", root / "out.xdf"
            src.write_bytes(b"\x05\x22\x97\x00opaque")
            result = export_one(src, dst)
            self.assertEqual(result["status"], "refused")
            self.assertFalse(dst.exists())
            self.assertEqual(inspect_xdf(src)["classification"], "binary_or_unknown")

    def test_refuses_malformed_xml_and_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, dst = root / "bad.xdf", root / "dest.xdf"
            src.write_text("<root>", encoding="utf-8")
            self.assertFalse(inspect_xdf(src)["xml_valid"])
            src.write_text("<root/>", encoding="utf-8")
            dst.write_text("keep", encoding="utf-8")
            result = export_one(src, dst)
            self.assertEqual(result["reason"], "destination_exists")
            self.assertEqual(dst.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
