import copy
import json
from pathlib import Path
import unittest

from remap_sdk.profile_validator import ProfileValidationError, validate_file, validate_profile

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "remap_sdk/profiles/honda_keihin_64k_candidate.json"


class OfflineProfileValidatorTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(PROFILE.read_text(encoding="utf-8"))

    def test_candidate_profile_validates_but_enables_no_hardware_operation(self):
        result = validate_file(PROFILE)
        self.assertEqual(result["status"], "candidate")
        self.assertEqual(result["ecu"]["part_number"], "38770-K26-B02")
        self.assertEqual(result["live_tables"], [])
        self.assertEqual(result["checksum_blocks"], [])

    def test_unknown_part_number_evidence_is_not_silently_upgraded(self):
        self.assertEqual(self.profile["ecu"]["part_number_evidence"], "filename_only")
        self.assertEqual(self.profile["provenance"]["evidence_status"], "user_supplied_unverified")

    def test_checksum_block_bounds_overlap_and_alignment_are_checked(self):
        profile = copy.deepcopy(self.profile)
        profile["ecu"]["rom_size_bytes"] = 64
        profile["checksum_blocks"] = [{
            "id": "block-1", "range_start": 0, "range_end_exclusive": 8,
            "checksum_offset": 6, "width_bytes": 2, "algorithm": "sum-complement",
            "endian": "little", "evidence_status": "unverified"
        }]
        with self.assertRaisesRegex(ProfileValidationError, "overlaps"):
            validate_profile(profile)
        profile["checksum_blocks"][0].update({"range_end_exclusive": 7, "checksum_offset": 8})
        with self.assertRaisesRegex(ProfileValidationError, "align"):
            validate_profile(profile)
        profile["checksum_blocks"][0].update({"range_end_exclusive": 8, "checksum_offset": 64})
        with self.assertRaisesRegex(ProfileValidationError, "exceeds"):
            validate_profile(profile)

    def test_duplicate_table_ids_and_unverified_checksum_unknowns_are_not_promoted(self):
        profile = copy.deepcopy(self.profile)
        table = {"id": "11", "request_hex": "7205711107", "decoder_id": "raw_only", "evidence_status": "unverified"}
        profile["live_tables"] = [table, dict(table)]
        with self.assertRaisesRegex(ProfileValidationError, "duplicate live table"):
            validate_profile(profile)
        self.assertEqual(self.profile["transport"]["protocol"], "unknown")

    def test_invalid_or_unsafe_status_is_rejected(self):
        profile = copy.deepcopy(self.profile)
        profile["status"] = "write_verified"
        with self.assertRaisesRegex(ProfileValidationError, "unsupported status"):
            validate_profile(profile)


if __name__ == "__main__":
    unittest.main()
