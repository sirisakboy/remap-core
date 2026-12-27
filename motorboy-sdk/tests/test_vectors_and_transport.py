import json
from pathlib import Path
import sys
import unittest

SDK_ROOT = Path(__file__).resolve().parents[1]
if str(SDK_ROOT) not in sys.path:
    sys.path.insert(0, str(SDK_ROOT))

from transport.interface import (
    ECUTransport,
    FrameError,
    bytes_to_hex,
    decode_honda_dtc_payload,
    decode_mode01_pid_response,
    decode_mode03_dtcs,
    encode_honda_table_request,
    hex_to_bytes,
    validate_honda_example_frame,
)

ROOT = Path(__file__).resolve().parents[1]


class VectorAndTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "fixtures/raw_frames/honda_kline_vectors.json").read_text())
        cls.vectors = {item["id"]: item for item in cls.data["vectors"]}

    def test_all_frames_are_explicitly_synthetic(self):
        self.assertEqual(self.data["evidence_class"], "synthetic_only")
        self.assertIn("fabricated", self.data["warning"].lower())

    def test_table_11_and_17_request_and_response_shapes(self):
        for name, table_id in (("synthetic-table-11", 0x11), ("synthetic-table-17", 0x17)):
            vector = self.vectors[name]
            self.assertEqual(hex_to_bytes(vector["request_hex"]), encode_honda_table_request(table_id))
            frame = validate_honda_example_frame(hex_to_bytes(vector["response_hex"]), expected_table=table_id)
            self.assertEqual(bytes_to_hex(frame[4:-1]), vector["expected"]["data_hex"])
            self.assertEqual(sum(frame) & 0xFF, vector["expected"]["sum_mod_256"])

    def test_honda_dtc_payload_layout_and_sae_dtc_decoder_are_separate(self):
        vector = self.vectors["synthetic-honda-dtc-extracted-payload"]
        pairs = decode_honda_dtc_payload(hex_to_bytes(vector["payload_hex"]))
        self.assertEqual([list(pair) for pair in pairs], vector["expected"]["numeric_pairs"])
        generic = self.vectors["synthetic-sae-mode03-dtc"]
        self.assertEqual(list(decode_mode03_dtcs(hex_to_bytes(generic["response_hex"]))),
                         generic["expected"]["codes"])

    def test_clear_dtc_vector_is_explicitly_unsupported_without_fake_command(self):
        vector = self.vectors["clear-dtc-not-specified"]
        self.assertFalse(vector["expected"]["supported"])
        self.assertIsNone(vector["request_hex"])

    def test_pure_pid_decode_and_frame_validation(self):
        self.assertEqual(decode_mode01_pid_response(bytes.fromhex("41 0C 1A F8"), 0x0C),
                         ("rpm", 1726.0, "rpm"))
        with self.assertRaises(FrameError):
            validate_honda_example_frame(bytes.fromhex("02 07 71 11 01 02 73"), expected_table=0x11)

    def test_transport_contract_is_implemented_by_fake_only(self):
        class Fake:
            is_open = False
            def open(self, config): self.is_open = True
            def send_frame(self, frame): self.sent = frame
            def read_frame(self, *, timeout): return b"\x01"
            def wake_kline(self, config): return b"\x02"
            def close(self): self.is_open = False

        backend = Fake()
        self.assertIsInstance(backend, ECUTransport)
        backend.open({"fake": True})
        backend.send_frame(encode_honda_table_request(0x11))
        self.assertTrue(backend.is_open)
        self.assertEqual(backend.read_frame(timeout=0.01), b"\x01")
        backend.close()
        self.assertFalse(backend.is_open)

    def test_checksum_fixture_is_arithmetic_only(self):
        vector = self.vectors["synthetic-checksum-before-after"]
        raw = hex_to_bytes(vector["input_hex"])
        p = vector["parameters"]
        total = sum(int.from_bytes(raw[i:i+2], "little")
                    for i in range(p["range_start"], p["range_end_exclusive"], 2))
        checksum = (-total) & 0xFFFF
        self.assertEqual(bytes_to_hex(checksum.to_bytes(2, "little")), vector["expected"]["checksum_after_hex"])

    def test_invalid_hex_rejected(self):
        with self.assertRaises(ValueError):
            hex_to_bytes("72 0G")


if __name__ == "__main__":
    unittest.main()
