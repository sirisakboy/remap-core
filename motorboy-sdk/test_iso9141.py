from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from protocol.iso9141 import (
    ADAPTER_COMMANDS,
    HondaKeihinKLine,
    ISO9141Error,
    ISO9141FrameError,
    ISO9141Timeout,
    checksum,
    make_request,
    validate_response,
)


def response(*body):
    raw = bytes((0x02, len(body) + 3, *body))
    return raw + bytes((checksum(raw),))


class FakeHondaTransport:
    def __init__(self, table_responses=None, *, wake=b"\x0e\x04\x72\x7c",
                 init=b"\x02\x04\x00\xfa"):
        self.at_commands = []
        self.frames = []
        self.wake_reply = wake
        self.init_reply = init
        self.table_responses = list(table_responses or [])

    def send_at(self, command):
        self.at_commands.append(command)
        return "OK"

    def wake_honda(self, *, timeout):
        return self.wake_reply

    def exchange_frame(self, frame, *, timeout):
        self.frames.append((frame, timeout))
        if frame == bytes.fromhex("72 05 00 F0 99"):
            return self.init_reply
        if not self.table_responses:
            raise TimeoutError("fake no reply")
        return self.table_responses.pop(0)


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class HondaKeihinProtocolTests(unittest.TestCase):
    def test_request_framing_and_documented_checksum_vector(self):
        self.assertEqual(make_request(0x13), bytes.fromhex("72 05 71 13 05"))
        self.assertEqual(checksum(bytes.fromhex("72 05 71 13")), 0x05)
        self.assertEqual(sum(make_request(0x13)) & 0xFF, 0)

    def test_response_length_and_checksum_validation(self):
        frame = bytes.fromhex("02 05 71 10 78")
        self.assertEqual(validate_response(frame, expected_service=0x71,
                                           expected_table=0x10), frame)
        with self.assertRaises(ISO9141FrameError):
            validate_response(frame[:-1] + b"\x79")
        with self.assertRaises(ISO9141FrameError):
            validate_response(bytes.fromhex("02 06 71 10 00"))

    def test_configure_and_initialize_use_individual_commands(self):
        transport = FakeHondaTransport()
        protocol = HondaKeihinKLine(transport)
        protocol.initialize()
        self.assertEqual(transport.at_commands, list(ADAPTER_COMMANDS))
        self.assertEqual(transport.frames, [(bytes.fromhex("72 05 00 F0 99"), 0.25)])

    def test_one_table_per_frame_and_180ms_throttle(self):
        clock = FakeClock()
        transport = FakeHondaTransport(table_responses=[
            bytes.fromhex("02 05 71 10 78"),
            bytes.fromhex("02 05 71 11 77"),
        ])
        protocol = HondaKeihinKLine(transport, clock=clock.clock, sleep=clock.sleep)
        protocol.initialize()
        self.assertEqual(protocol.request_table(0x10), bytes.fromhex("02 05 71 10 78"))
        self.assertEqual(protocol.request_table(0x11), bytes.fromhex("02 05 71 11 77"))
        requests = [frame for frame, _ in transport.frames[1:]]
        self.assertEqual(requests, [make_request(0x10), make_request(0x11)])
        self.assertEqual(clock.sleeps, [0.18, 0.18])

    def test_failed_reinitialization_invalidates_previous_session(self):
        transport = FakeHondaTransport(table_responses=[bytes.fromhex("02 05 71 10 78")])
        protocol = HondaKeihinKLine(transport)
        protocol.initialize()
        transport.wake_reply = b"invalid"
        with self.assertRaises(ISO9141FrameError):
            protocol.initialize()
        with self.assertRaises(ISO9141Error):
            protocol.request_table(0x10)
        self.assertEqual(len(transport.frames), 1)

    def test_timeout_is_reported(self):
        protocol = HondaKeihinKLine(FakeHondaTransport())
        protocol.initialize()
        with self.assertRaises(ISO9141Timeout):
            protocol.request_table(0x10)

    def test_bad_table_identity_is_rejected(self):
        transport = FakeHondaTransport(table_responses=[bytes.fromhex("02 05 71 11 77")])
        protocol = HondaKeihinKLine(transport)
        protocol.initialize()
        with self.assertRaises(ISO9141FrameError):
            protocol.request_table(0x10)

    def test_table_request_before_link_initialization_is_rejected(self):
        protocol = HondaKeihinKLine(FakeHondaTransport())
        with self.assertRaises(Exception):
            protocol.request_table(0x10)


if __name__ == "__main__":
    unittest.main()
