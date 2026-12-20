from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from core.sensor_doctor import SensorDoctor, SensorProfileError, load_sensor_profile, validate_sensor_profile

PROFILE_PATH = ROOT / "ecu_profiles" / "unassigned" / "legacy_motorboy_thresholds_unmapped.json"


class SensorProfileSafetyTests(unittest.TestCase):
    def test_legacy_thresholds_are_explicitly_unmapped(self):
        import json
        profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        self.assertIsNone(profile["make"])
        self.assertEqual(profile["verification_status"], "reference_only")
        self.assertIn("UNMAPPED", profile["applicability_warning"])
        with self.assertRaises(SensorProfileError):
            load_sensor_profile(PROFILE_PATH)

    def test_unmapped_profile_cannot_be_used_for_vehicle_analysis(self):
        with self.assertRaises(SensorProfileError):
            load_sensor_profile(PROFILE_PATH)
        profile = {
            "schema_version": 1,
            "make": None,
            "model": None,
            "model_year": None,
            "ecu_part_number": None,
        }
        with self.assertRaises(SensorProfileError):
            SensorDoctor(object(), profile)

    def test_profile_rejects_impossible_threshold_ranges(self):
        import copy
        import json
        profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        profile.update({
            "make": "Honda", "model": "Example", "model_year": "2020",
            "ecu_part_number": "TEST-ECU",
        })
        profile["verification_status"] = "candidate"
        for key, invalid in (("cold_delta_max_c", -1), ("map_idle_max_kpa", 300),
                             ("o2_min_voltage_swing_v", -0.1)):
            bad = copy.deepcopy(profile)
            bad["thresholds"][key] = invalid
            with self.subTest(key=key), self.assertRaises(SensorProfileError):
                validate_sensor_profile(bad)

    def test_profile_requires_exact_vehicle_identity(self):
        data = {
            "schema_version": 1,
            "make": None,
            "model": None,
            "model_year": None,
            "ecu_part_number": None,
            "verification_status": "reference_only",
            "threshold_source": "Legacy prototype constants only",
            "thresholds": {
                "eot_implausible_low_c": -30,
                "eot_implausible_high_c": 150,
                "cold_compare_below_c": 40,
                "cold_delta_max_c": 5,
                "warm_min_c": 60,
                "tp_closed_max_pct": 5,
                "tp_wide_open_min_pct": 70,
                "map_engine_off_min_kpa": 90,
                "map_idle_max_kpa": 50,
                "o2_min_voltage_swing_v": 0.2,
            },
        }
        with self.assertRaises(SensorProfileError):
            validate_sensor_profile(data)


if __name__ == "__main__":
    unittest.main()
