from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

from profile_loader import ProfileSourceError, list_profiles, load_honda_kline_reference, load_profile

REPO = ROOT.parent


class ExistingHondaReferenceTests(unittest.TestCase):
    def test_loads_protocol_from_existing_parameter_xml_and_log(self):
        profile = load_honda_kline_reference(REPO)
        self.assertEqual(profile["status"], "reference_only")
        self.assertEqual(profile["transport"]["protocol"], "Honda")
        self.assertEqual(profile["transport"]["bus_init"], "Honda")
        self.assertEqual(profile["transport"]["baud"], 10400)
        self.assertIn("OpenPort", profile["transport"]["adapter_from_log"])
        self.assertTrue(profile["parameter_data_encrypted"])
        self.assertIsNone(profile["pid_formulas"])
        self.assertIsNone(profile["sensor_normal"])
        self.assertFalse(profile["applicable_to_pcx160"])
        self.assertEqual(len(profile["source_files"]), 2)
        self.assertTrue(all(len(s["sha256"]) == 64 for s in profile["source_files"]))

    def test_pcx160_is_unknown_and_not_inferred_from_pcx125(self):
        profile = load_profile("pcx160-k1zg", REPO)
        self.assertEqual(profile["status"], "UNKNOWN")
        self.assertIsNone(profile["ecu_part_number"])
        self.assertEqual(profile["source_files"], [])

    def test_lists_only_existing_reference_and_unknown_pilot(self):
        profiles = list_profiles(REPO)
        self.assertEqual([p["status"] for p in profiles], ["reference_only", "UNKNOWN"])

    def test_missing_reference_source_returns_clear_error(self):
        with self.assertRaises(ProfileSourceError):
            load_honda_kline_reference(REPO / "does-not-exist")


if __name__ == "__main__":
    unittest.main()
