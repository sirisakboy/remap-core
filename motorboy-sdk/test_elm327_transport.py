import unittest

from transport.elm327_cheap import (
    CheapELM327,
    Elm327ProtocolError,
    Elm327TimeoutError,
    Elm327UnavailableError,
)


class FakeSerial:
    def __init__(self, port, *, baudrate, timeout, replies):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.replies = list(replies)
        self.writes = []
        self.closed = False

    def reset_input_buffer(self):
        pass

    def write(self, payload):
        self.writes.append(payload)

    def read_until(self, terminator):
        if not self.replies:
            return b""
        return self.replies.pop(0)

    def close(self):
        self.closed = True


class Elm327TransportTests(unittest.TestCase):
    def setUp(self):
        self.sleeps = []
        self.devices = []

    def make_transport(self, replies):
        def factory(port, *, baudrate, timeout):
            device = FakeSerial(port, baudrate=baudrate, timeout=timeout, replies=replies)
            self.devices.append(device)
            return device
        return CheapELM327("FAKE", serial_factory=factory, baud_rates=(38400,),
                           reset_delay=0, command_interval=0, sleep=self.sleeps.append)

    @staticmethod
    def replies_for_handshake(response):
        return [b"ELM327 v1.5>"] + [b"OK>"] * 7 + [response]

    def test_connect_requires_valid_supported_pid_bitmap(self):
        transport = self.make_transport(self.replies_for_handshake(b"41 00 BE 1F A8 13>"))
        self.assertTrue(transport.connect())
        self.assertTrue(transport.is_connected)
        self.assertEqual(transport.baudrate, 38400)
        self.assertEqual(self.devices[0].writes[-1], b"0100\r")
        transport.close()
        self.assertTrue(self.devices[0].closed)
        self.assertFalse(transport.is_connected)

    def test_bare_positive_service_pid_is_not_a_handshake(self):
        transport = self.make_transport(self.replies_for_handshake(b"41 00>"))
        self.assertFalse(transport.connect())
        self.assertIsInstance(transport.last_error, Elm327ProtocolError)
        self.assertFalse(transport.is_connected)
        self.assertTrue(self.devices[0].closed)

    def test_no_response_fails_and_closes(self):
        transport = self.make_transport(self.replies_for_handshake(b""))
        self.assertFalse(transport.connect())
        self.assertIsInstance(transport.last_error, Elm327TimeoutError)
        self.assertTrue(self.devices[0].closed)

    def test_obd_and_at_commands_are_separate_and_validated(self):
        transport = self.make_transport(self.replies_for_handshake(b"41 00 BE 1F A8 13>"))
        self.assertTrue(transport.connect())
        with self.assertRaises(ValueError):
            transport.request_obd("ATZ")
        with self.assertRaises(ValueError):
            transport.send_at("010C")
        transport.close()

    def test_constructor_rejects_invalid_rates_and_nonfinite_timing(self):
        for rates in ((True,), (0,), (38400.5,)):
            with self.subTest(rates=rates), self.assertRaises(ValueError):
                CheapELM327(serial_factory=lambda *a, **k: None, baud_rates=rates)
        for kwargs in ({"timeout": float("nan")}, {"command_interval": float("inf")},
                       {"reset_delay": -1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                CheapELM327(serial_factory=lambda *a, **k: None, **kwargs)

    def test_request_requires_connection(self):
        transport = CheapELM327(serial_factory=lambda *a, **k: None)
        with self.assertRaises(Elm327UnavailableError):
            transport.request_obd("010C")


if __name__ == "__main__":
    unittest.main()
