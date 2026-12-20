import unittest

from core.honda_reference import explain_honda_dlc_code


class HondaReferenceTests(unittest.TestCase):
    def test_known_reference_code_is_always_caveated(self):
        result = explain_honda_dlc_code(21)
        self.assertTrue(result["match"])
        self.assertIn("oxygen sensor", result["reference_meaning"])
        self.assertIn("California-only", result["source_note"])
        self.assertEqual(result["applicability"], "not_established_for_target_vehicle")
        self.assertFalse(result["hardware_access"])
        self.assertIn("Confirm", result["warning"])

    def test_unknown_code_returns_no_invented_meaning(self):
        result = explain_honda_dlc_code(42)
        self.assertFalse(result["match"])
        self.assertIsNone(result["reference_meaning"])

    def test_rejects_bool_and_out_of_range(self):
        for code in (True, -1, 100, 1.5):
            with self.subTest(code=code), self.assertRaises(ValueError):
                explain_honda_dlc_code(code)


if __name__ == "__main__":
    unittest.main()
