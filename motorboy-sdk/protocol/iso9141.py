"""Honda Keihin K-Line table-read framing helpers (read-only, unverified).

Transport contract:
- ``send_at(command)`` sends one ELM-style adapter command and waits for its prompt.
- ``wake_honda()`` performs the Honda-specific Tx low/high timing and exchanges
  the wake frame from Honda_Keihin_KLine_Protocol.
- ``exchange_frame(frame, timeout=...)`` sends/receives exactly one raw K-Line frame.

This deliberately does not adapt CheapELM327.request_obd(): ELM ISO9141 mode may
add/remove protocol headers, and a raw Honda Keihin frame must not be mistaken
for a generic OBD request. An adapter implementing this raw-frame contract still
needs bench and vehicle validation for the exact ECU.
"""
from __future__ import annotations

import time
from typing import Callable, Protocol, runtime_checkable


class ISO9141Error(Exception):
    """Base error for Honda Keihin K-Line exchanges."""


class ISO9141Timeout(ISO9141Error, TimeoutError):
    """No response arrived before the transport deadline."""


class ISO9141FrameError(ISO9141Error):
    """Malformed frame, invalid checksum, or unexpected table response."""


@runtime_checkable
class HondaKLineTransport(Protocol):
    def send_at(self, command: str) -> object: ...
    def wake_honda(self, *, timeout: float) -> bytes: ...
    def exchange_frame(self, frame: bytes, *, timeout: float) -> bytes: ...


ADAPTER_COMMANDS = ("ATSP3", "ATAT1", "ATST32")
REQUEST_HEADER = 0x72
TABLE_SERVICE = 0x71
DEFAULT_THROTTLE_SECONDS = 0.180
DEFAULT_TIMEOUT_SECONDS = 0.250


def checksum(data: bytes) -> int:
    """Honda repository's additive two's-complement checksum (modulo 256)."""
    if not isinstance(data, bytes):
        raise TypeError("checksum input must be bytes")
    return (-sum(data)) & 0xFF


def make_request(table_id: int, service: int = TABLE_SERVICE) -> bytes:
    """Build one `72 05 71 table checksum` request; never combines table IDs."""
    for name, value in (("table_id", table_id), ("service", service)):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xFF:
            raise ValueError(f"{name} must be an integer in 0..255")
    body = bytes((REQUEST_HEADER, 0x05, service, table_id))
    return body + bytes((checksum(body),))


def validate_response(frame: bytes, *, expected_service: int | None = None,
                      expected_table: int | None = None,
                      marker: int = 0x02) -> bytes:
    """Validate response length/checksum and optional service/table identity.

    Honda Keihin examples encode total frame length in byte 1, including the
    leading status byte and checksum. The full frame's byte sum must be zero mod
    256. The returned value is the original validated frame.
    """
    if not isinstance(frame, bytes):
        raise TypeError("response frame must be bytes")
    if len(frame) < 4:
        raise ISO9141FrameError("response frame is too short")
    if isinstance(marker, bool) or not isinstance(marker, int) or not 0 <= marker <= 0xFF:
        raise ValueError("marker must be an integer in 0..255")
    if frame[0] != marker:
        raise ISO9141FrameError(f"unexpected response marker 0x{frame[0]:02X}")
    if frame[1] != len(frame):
        raise ISO9141FrameError(
            f"response length says {frame[1]}, received {len(frame)} bytes"
        )
    if sum(frame) & 0xFF:
        raise ISO9141FrameError("response checksum mismatch")
    if expected_service is not None:
        if len(frame) < 4 or frame[2] != expected_service:
            raise ISO9141FrameError("response service does not match request")
    if expected_table is not None:
        if len(frame) < 5 or frame[3] != expected_table:
            raise ISO9141FrameError("response table does not match request")
    return frame


class HondaKeihinKLine:
    """One-request-at-a-time Honda Keihin table reader.

    This implements only the documented adapter settings, Honda wake/link
    sequence, and single-table request framing. It does not decode table bytes,
    read/clear DTCs, write calibration, or claim PCX 160 compatibility.
    """

    def __init__(self, transport: HondaKLineTransport, *,
                 throttle_seconds: float = DEFAULT_THROTTLE_SECONDS,
                 timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if throttle_seconds < 0 or timeout_seconds <= 0:
            raise ValueError("throttle must be non-negative and timeout must be positive")
        self.transport = transport
        self.throttle_seconds = float(throttle_seconds)
        self.timeout_seconds = float(timeout_seconds)
        self._clock = clock
        self._sleep = sleep
        self._last_request_at: float | None = None
        self._initialized = False

    def configure_adapter(self) -> None:
        """Set the requested ELM protocol/timing, as three separate AT commands."""
        for command in ADAPTER_COMMANDS:
            self.transport.send_at(command)

    def initialize(self) -> bytes:
        """Configure adapter and perform the Honda-specific wake/link init."""
        # A failed reinitialization must invalidate the previous session state.
        self._initialized = False
        self.configure_adapter()
        try:
            wake_reply = self.transport.wake_honda(timeout=self.timeout_seconds)
        except (TimeoutError, OSError) as exc:
            raise ISO9141Timeout("Honda wake-up timed out") from exc
        validate_response(wake_reply, marker=0x0E)
        if wake_reply[2:4] != bytes((0x72, 0x7C)):
            raise ISO9141FrameError("unexpected Honda wake-up response")

        init = bytes((0x72, 0x05, 0x00, 0xF0, 0x99))
        try:
            reply = self.transport.exchange_frame(init, timeout=self.timeout_seconds)
        except (TimeoutError, OSError) as exc:
            raise ISO9141Timeout("Honda link initialization timed out") from exc
        validate_response(reply, expected_service=0x00)
        if reply[2:4] != bytes((0x00, 0xFA)):
            raise ISO9141FrameError("unexpected Honda link initialization response")
        self._initialized = True
        self._last_request_at = self._clock()
        return reply

    def request_table(self, table_id: int) -> bytes:
        """Request exactly one table and return its validated raw response."""
        if not self._initialized:
            raise ISO9141Error("initialize() must complete before requesting a table")
        request = make_request(table_id)
        now = self._clock()
        if self._last_request_at is not None:
            remaining = self.throttle_seconds - (now - self._last_request_at)
            if remaining > 0:
                self._sleep(remaining)
        self._last_request_at = self._clock()
        try:
            response = self.transport.exchange_frame(request, timeout=self.timeout_seconds)
        except (TimeoutError, OSError) as exc:
            raise ISO9141Timeout(f"timed out reading Honda table 0x{table_id:02X}") from exc
        validate_response(response, expected_service=TABLE_SERVICE,
                          expected_table=table_id)
        return response
