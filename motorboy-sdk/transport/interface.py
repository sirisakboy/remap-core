"""Canonical frame-level transport interface and pure byte-codec exports.

Backends own physical I/O only. This module supplies no real adapter or ECU
operation; every profile/wakeup value must be explicitly supported by evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Protocol, runtime_checkable

from core.bytes_codec import (
    FrameDecodeError as FrameError,
    bytes_to_hex,
    decode_honda_kline_dtc_payload as decode_honda_dtc_payload,
    decode_obd_dtc_response as decode_mode03_dtcs,
    decode_obd_pid_response as decode_mode01_pid_response,
    encode_obd_pid_request as encode_mode01_pid_request,
    hex_to_bytes,
)


class TransportError(Exception):
    """Base error for backend lifecycle and I/O failures."""


@dataclass(frozen=True)
class KLineWakeConfig:
    """Explicit K-Line init data from a reviewed target profile, not defaults."""
    mode: str
    baudrate: int
    address: int | None = None
    inter_byte_delay_ms: int | None = None

    def __post_init__(self) -> None:
        if self.mode not in {"five_baud", "fast_init"}:
            raise ValueError("mode must be five_baud or fast_init")
        if isinstance(self.baudrate, bool) or not isinstance(self.baudrate, int) or self.baudrate <= 0:
            raise ValueError("baudrate must be a positive integer")
        if self.address is not None and (isinstance(self.address, bool) or not isinstance(self.address, int) or not 0 <= self.address <= 255):
            raise ValueError("address must be a byte")
        if self.inter_byte_delay_ms is not None and (
            isinstance(self.inter_byte_delay_ms, bool)
            or not isinstance(self.inter_byte_delay_ms, int)
            or self.inter_byte_delay_ms < 0
        ):
            raise ValueError("inter_byte_delay_ms must be a non-negative integer")


@runtime_checkable
class ECUTransport(Protocol):
    """Minimum synchronous interface; all protocol data are raw bytes."""

    @property
    def is_open(self) -> bool: ...

    def open(self, config: Mapping[str, object]) -> None: ...
    def send_frame(self, frame: bytes) -> None: ...
    def read_frame(self, *, timeout: float) -> bytes: ...
    def wake_kline(self, config: KLineWakeConfig) -> bytes: ...
    def close(self) -> None: ...


def encode_honda_table_request(table_id: int) -> bytes:
    """Encode read-table example framing only; ECU applicability is unknown."""
    if isinstance(table_id, bool) or not isinstance(table_id, int) or not 0 <= table_id <= 0xFF:
        raise ValueError("table_id must be an integer byte")
    body = bytes((0x72, 0x05, 0x71, table_id))
    return body + bytes(((-sum(body)) & 0xFF,))


def validate_honda_example_frame(frame: bytes, *, expected_table: int | None = None) -> bytes:
    """Validate sample frame shape/checksum; this does not establish fitment."""
    if not isinstance(frame, bytes):
        raise TypeError("frame must be bytes")
    if len(frame) < 5 or frame[0] != 0x02 or frame[1] != len(frame):
        raise FrameError("invalid Honda example frame marker/length")
    if sum(frame) & 0xFF:
        raise FrameError("Honda example frame checksum mismatch")
    if frame[2] != 0x71:
        raise FrameError("unexpected service (expected read-table 0x71)")
    if expected_table is not None and frame[3] != expected_table:
        raise FrameError("table ID mismatch")
    return frame
