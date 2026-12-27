import tempfile
import unittest
from pathlib import Path

from honda_checksum import ChecksumError, atomic_write, calculate, repair


class HondaChecksumTests(unittest.TestCase):
    def test_little_endian_16_bit_complement_repairs_and_verifies(self):
        blob = bytes.fromhex("010002000000")
        fixed, report = repair(blob, start=0, end=4, offset=4, width=2,
                               algorithm="sum-complement", endian="little")
        self.assertTrue(report["changed"])
        self.assertEqual(fixed[4:], bytes.fromhex("fdff"))
        self.assertEqual(calculate(fixed, start=0, end=4, offset=4, width=2,
                                   algorithm="sum-complement", endian="little")[0:2], (65533, 65533))

    def test_big_endian_32_bit_complement(self):
        blob = bytes.fromhex("0000000100000000")
        fixed, report = repair(blob, start=0, end=4, offset=4, width=4,
                               algorithm="sum-complement", endian="big")
        self.assertEqual(report["expected"], 0xFFFFFFFF)
        self.assertEqual(fixed[4:], bytes.fromhex("ffffffff"))

    def test_byte_sum_complement(self):
        blob = bytes.fromhex("01020300")
        fixed, report = repair(blob, start=0, end=3, offset=3, width=1,
                               algorithm="byte-sum-complement", endian="little")
        self.assertEqual(report["expected"], 0xFA)
        self.assertEqual(fixed[-1], 0xFA)

    def test_checksum_overlap_rejected(self):
        with self.assertRaises(ChecksumError):
            calculate(bytes(8), start=0, end=8, offset=6, width=2,
                      algorithm="sum-complement", endian="little")

    def test_invalid_word_alignment_rejected(self):
        with self.assertRaises(ChecksumError):
            calculate(bytes(8), start=0, end=3, offset=4, width=2,
                      algorithm="sum-complement", endian="little")

    def test_output_not_overwritten_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.bin"
            path.write_bytes(b"old")
            with self.assertRaises(ChecksumError):
                atomic_write(path, b"new", force=False)
            self.assertEqual(path.read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
