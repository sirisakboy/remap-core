import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from xdfkit_bridge import XDFKitBridgeError, inspect_definition


MODEL = {
    "schema": "xdfkit-model/1",
    "provenance": {"format": "xdf", "sha256": "a" * 64},
    "objects": [
        {"id": "rpm_map", "description": "RPM map", "address": "0x100",
         "shape": "2d", "rows": 2, "cols": 3,
         "value": {"units": "rpm", "conversion": {"factor": 1, "offset": 0}}}
    ],
}


class XDFKitBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "map.xdf"
        self.source.write_bytes(b"synthetic xdf fixture")
        self.tool = self.root / "fake-xdfkit"
        self.tool.write_text(
            "#!/usr/bin/env python3\n"
            "import json, pathlib, sys\n"
            "assert sys.argv[1:3] == ['-f', 'json']\n"
            "assert sys.argv[-1] == '-'\n"
            "assert pathlib.Path(sys.argv[-2]).exists()\n"
            f"print({json.dumps(json.dumps(MODEL))})\n",
            encoding="utf-8",
        )
        self.tool.chmod(self.tool.stat().st_mode | stat.S_IXUSR)
        self.before = self.source.read_bytes()

    def tearDown(self):
        self.temp.cleanup()

    def test_offline_json_conversion_returns_inventory_and_preserves_input(self):
        result = inspect_definition(self.source, xdfkit=str(self.tool))
        self.assertTrue(result["read_only"])
        self.assertFalse(result["ecu_connected"])
        self.assertEqual(result["map_count"], 1)
        self.assertEqual(result["maps"][0]["unit"], "rpm")
        self.assertEqual(self.source.read_bytes(), self.before)
        self.assertFalse((self.root / "map.json").exists())

    def test_unknown_or_write_operations_are_not_provided_by_bridge(self):
        with self.assertRaises(XDFKitBridgeError):
            inspect_definition(self.root / "map.bin", xdfkit=str(self.tool))

    def test_xdfkit_bad_schema_is_rejected(self):
        self.tool.write_text(
            "#!/usr/bin/env python3\nprint('{\"schema\":\"not-xdfkit\",\"objects\":[]}')\n",
            encoding="utf-8",
        )
        self.tool.chmod(self.tool.stat().st_mode | stat.S_IXUSR)
        with self.assertRaises(XDFKitBridgeError):
            inspect_definition(self.source, xdfkit=str(self.tool))


if __name__ == "__main__":
    unittest.main()
