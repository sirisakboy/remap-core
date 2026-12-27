import json
from pathlib import Path
import unittest

from core.bytes_codec import (
    FrameDecodeError,
    bytes_to_hex,
    decode_honda_kline_dtc_payload,
    decode_obd_dtc_response,
    decode_obd_pid_response,
    encode_obd_pid_request,
    hex_to_bytes,
)
from transport.contract import FrameTransport, KLineWakeConfig
from protocol.iso9141 import validate_response

ROOT = Path(__file__).resolve().parent


class PureByteCodecTests(unittest.TestCase):
    def test_round_trip_hex_is_normalized(self):
        self.assertEqual(hex_to_bytes("41 0c 1AF8"), bytes.fromhex("41 0C 1A F8"))
        self.assertEqual(bytes_to_hex(bytearray.fromhex("41 0c 1a f8")), "41 0C 1A F8")

    def test_hex_rejects_incomplete_or_non_hex_input(self):
        for value in ("A", "0G", "0x11", "12:34"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                hex_to_bytes(value)

    def test_encode_mode01_request_as_bytes(self):
        self.assertEqual(encode_obd_pid_request(0x0C), bytes.fromhex("01 0C"))
        with self.assertRaises(ValueError):
            encode_obd_pid_request(256)

    def test_decode_supported_pid_bytes(self):
        self.assertEqual(decode_obd_pid_response(bytes.fromhex("41 0C 1A F8"), 0x0C),
                         ("rpm", 1726.0, "rpm"))
        self.assertEqual(decode_obd_pid_response(bytes.fromhex("41 05 5A"), 0x05),
                         ("ect", 50.0, "degC"))

    def test_pid_decoder_fails_closed_on_service_pid_and_length_mismatch(self):
        for frame in (bytes.fromhex("43 0C 1A F8"), bytes.fromhex("41 0B 1A"), bytes.fromhex("41 0C 1A")):
            with self.subTest(frame=frame), self.assertRaises(FrameDecodeError):
                decode_obd_pid_response(frame, 0x0C)

    def test_generic_and_honda_dtc_layouts_remain_distinct(self):
        self.assertEqual(decode_obd_dtc_response(bytes.fromhex("43 01 33 00 00")), ("P0133",))
        self.assertEqual(decode_honda_kline_dtc_payload(
            bytes.fromhex("00 00 00 13 01 00 00 00 00")), ((19, 1),))
        with self.assertRaises(FrameDecodeError):
            decode_obd_dtc_response(bytes.fromhex("43 01"))

    def test_profile_and_transport_schemas_parse_and_remain_metadata_only(self):
        profile_schema = json.loads((ROOT.parent / "remap_sdk/schemas/ecu_profile.schema.json").read_text())
        transport_schema = json.loads((ROOT / "transport/transport_contract.json").read_text())
        self.assertIn("checksum_blocks", profile_schema["properties"])
        self.assertIn("wake_kline", str(transport_schema))
        self.assertIn("no hardware", profile_schema["description"])
        self.assertIn("baudrate", profile_schema["properties"]["transport"]["properties"])

    def test_fixtures_are_explicitly_synthetic_and_match_pure_codecs(self):
        data = json.loads((ROOT / "fixtures/raw_frames/honda_kline_vectors.json").read_text())
        self.assertEqual(data["evidence_class"], "synthetic_only")
        vectors = {item["id"]: item for item in data["vectors"]}
        dtc = vectors["synthetic-sae-mode03-dtc"]
        self.assertEqual(list(decode_obd_dtc_response(hex_to_bytes(dtc["response_hex"]))),
                         dtc["expected"]["codes"])
        honda = vectors["synthetic-honda-dtc-extracted-payload"]
        self.assertEqual([list(pair) for pair in decode_honda_kline_dtc_payload(hex_to_bytes(honda["payload_hex"]))],
                         honda["expected"]["numeric_pairs"])
        table = vectors["synthetic-table-11"]
        frame = hex_to_bytes(table["response_hex"])
        self.assertEqual(sum(frame) & 0xFF, table["expected"]["sum_mod_256"])
        self.assertEqual(validate_response(frame, expected_service=0x71, expected_table=0x11), frame)
        checksum = vectors["synthetic-checksum-before-after"]
        params = checksum["parameters"]
        raw = hex_to_bytes(checksum["input_hex"])
        words = [int.from_bytes(raw[x:x + params["width_bytes"]], params["endian"])
                 for x in range(params["range_start"], params["range_end_exclusive"], params["width_bytes"])]
        calculated = (-sum(words)) % (1 << (8 * params["width_bytes"]))
        after = calculated.to_bytes(params["width_bytes"], params["endian"])
        self.assertEqual(bytes_to_hex(raw[params["checksum_offset"]:params["checksum_offset"] + params["width_bytes"]]),
                         checksum["expected"]["checksum_before_hex"])
        self.assertEqual(bytes_to_hex(after), checksum["expected"]["checksum_after_hex"])

    def test_kline_wakeup_config_requires_explicit_supported_mode(self):
        config = KLineWakeConfig(mode="fast_init", baudrate=10400, address=0x33)
        self.assertEqual(config.baudrate, 10400)
        with self.assertRaises(ValueError):
            KLineWakeConfig(mode="automatic", baudrate=10400)

    def test_transport_protocol_is_structural_and_has_no_hardware_implementation(self):
        class FakeTransport:
            is_open = False
            def open(self, config): self.is_open = True
            def send_frame(self, frame): self.sent = frame
            def read_frame(self, *, timeout): return b"\x01"
            def wake_kline(self, config): return b"\x02"
            def close(self): self.is_open = False

        self.assertIsInstance(FakeTransport(), FrameTransport)


if __name__ == "__main__":
    unittest.main()
