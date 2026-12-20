from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from remap_sdk.profiles import ProfileError, ProfileRegistry, load_profile, validate_profile


def profile(profile_id: str = "honda-test-a", **overrides):
    data = {
        "schema_version": 1,
        "profile_id": profile_id,
        "status": "candidate",
        "target": {"make": "Honda", "model": "Test 250", "module": "engine_ecu", "year": "2020"},
        "match_fields": {"ecu_part_number": "12345-ABC-000", "hardware_id": "HW-A"},
        "provenance": {
            "source": "synthetic-fixture",
            "license": "CC0-1.0 synthetic test data",
            "content_sha256": hashlib.sha256(b"synthetic").hexdigest(),
        },
        "operations": ["identify"],
        "maps": [],
    }
    data.update(overrides)
    return data


def identity(**overrides):
    data = {
        "make": "honda", "model": "Test 250", "module": "ENGINE_ECU", "year": "2020",
        "ecu_part_number": "12345-ABC-000", "hardware_id": "HW-A",
    }
    data.update(overrides)
    return data


class ProfileValidationTests(unittest.TestCase):
    def test_valid_profile_is_loaded_as_metadata(self) -> None:
        parsed = validate_profile(profile())
        self.assertEqual(parsed.status, "candidate")
        self.assertEqual(parsed.operations, ("identify",))
        self.assertEqual(parsed.profile_id, "honda-test-a")

    def test_rejects_missing_required_exact_part_number(self) -> None:
        data = profile()
        data["match_fields"] = {"hardware_id": "HW-A"}
        with self.assertRaisesRegex(ProfileError, "ecu_part_number"):
            validate_profile(data)

    def test_rejects_unverified_operations_and_all_write_capabilities(self) -> None:
        data = profile()
        data["operations"] = ["identify", "read_dtc"]
        with self.assertRaisesRegex(ProfileError, "may only declare identify"):
            validate_profile(data)
        data["status"] = "candidate"
        data["operations"] = ["flash"]
        with self.assertRaisesRegex(ProfileError, "unsafe operation"):
            validate_profile(data)
        data["status"] = "write_verified"
        data["operations"] = ["identify"]
        with self.assertRaisesRegex(ProfileError, "signed review evidence"):
            validate_profile(data)

    def test_rejects_invalid_hash_duplicate_map_ids_and_extra_fields(self) -> None:
        data = profile()
        data["provenance"]["content_sha256"] = "abc"
        with self.assertRaisesRegex(ProfileError, "64 lowercase hex"):
            validate_profile(data)
        data = profile(maps=[{"id": "fuel"}, {"id": "fuel"}])
        with self.assertRaisesRegex(ProfileError, "duplicate map id"):
            validate_profile(data)
        data = profile()
        data["flash_enabled"] = True
        with self.assertRaisesRegex(ProfileError, "unknown profile field"):
            validate_profile(data)

    def test_rejects_invalid_schema_and_whitespace(self) -> None:
        data = profile()
        data["schema_version"] = True
        with self.assertRaises(ProfileError):
            validate_profile(data)
        data = profile()
        data["target"]["model"] = " Test 250"
        with self.assertRaisesRegex(ProfileError, "whitespace"):
            validate_profile(data)

    def test_json_loader_rejects_bad_and_oversized_input(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            path.write_text("{bad", encoding="utf-8")
            with self.assertRaisesRegex(ProfileError, "valid UTF-8 JSON"):
                load_profile(path)
            path.write_bytes(b" " * (1_048_576 + 1))
            with self.assertRaisesRegex(ProfileError, "byte limit"):
                load_profile(path)


class ResolverTests(unittest.TestCase):
    def test_exact_identity_is_not_a_support_or_write_claim(self) -> None:
        registry = ProfileRegistry([validate_profile(profile())])
        result = registry.resolve(identity())
        self.assertEqual(result.status, "exact")
        self.assertEqual(result.profile.status, "candidate")
        self.assertEqual(result.profile.operations, ("identify",))
        self.assertIn("exact ecu_part_number match", result.evidence)

    def test_incomplete_identity_stays_unknown_and_lists_missing_fields(self) -> None:
        registry = ProfileRegistry([validate_profile(profile())])
        result = registry.resolve({"make": "Honda", "model": "Test 250", "module": "engine_ecu"})
        self.assertEqual(result.status, "unknown")
        self.assertIsNone(result.profile)
        self.assertEqual(result.missing_fields, ("ecu_part_number", "hardware_id", "year"))

    def test_mismatch_is_unknown_not_fuzzy_matched(self) -> None:
        registry = ProfileRegistry([validate_profile(profile())])
        result = registry.resolve(identity(ecu_part_number="12345-ABC-999"))
        self.assertEqual(result.status, "unknown")
        self.assertIsNone(result.profile)
        self.assertIn("honda-test-a: ecu_part_number mismatch", result.evidence)

    def test_multiple_exact_profiles_are_ambiguous(self) -> None:
        registry = ProfileRegistry([
            validate_profile(profile("honda-test-a")),
            validate_profile(profile("honda-test-b")),
        ])
        result = registry.resolve(identity())
        self.assertEqual(result.status, "ambiguous")
        self.assertIsNone(result.profile)
        self.assertEqual(result.candidates, ("honda-test-a", "honda-test-b"))

    def test_incomplete_competing_profile_prevents_false_exact_match(self) -> None:
        other = profile("honda-test-software-b")
        other["match_fields"] = {
            "ecu_part_number": "12345-ABC-000", "hardware_id": "HW-A", "software_id": "SW-B"
        }
        registry = ProfileRegistry([validate_profile(profile()), validate_profile(other)])
        observed = identity()
        result = registry.resolve(observed)
        self.assertEqual(result.status, "ambiguous")
        self.assertIsNone(result.profile)
        self.assertEqual(result.candidates, ("honda-test-a", "honda-test-software-b"))
        self.assertIn("software_id", result.missing_fields)

    def test_duplicate_ids_and_bad_observed_input_rejected(self) -> None:
        parsed = validate_profile(profile())
        with self.assertRaisesRegex(ProfileError, "duplicate profile_id"):
            ProfileRegistry([parsed, parsed])
        with self.assertRaises(ValueError):
            ProfileRegistry([parsed]).resolve({"ecu_part_number": 10})
        with self.assertRaises(ValueError):
            ProfileRegistry([parsed]).resolve({"write": "yes"})

    def test_directory_load_is_sorted_and_rejects_invalid_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for profile_id in ("z-profile", "a-profile"):
                (root / f"{profile_id}.json").write_text(json.dumps(profile(profile_id)), encoding="utf-8")
            registry = ProfileRegistry.from_directory(root)
            self.assertEqual([p.profile_id for p in registry.list_profiles()], ["a-profile", "z-profile"])
            (root / "bad.json").write_text("null", encoding="utf-8")
            with self.assertRaises(ProfileError):
                ProfileRegistry.from_directory(root)


if __name__ == "__main__":
    unittest.main()
