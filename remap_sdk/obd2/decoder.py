"""Pure generic OBD-II response parsing and decoding.

This module intentionally has no serial/Bluetooth/CAN dependencies and exposes no
write, clear-DTC, security, or flashing operation. It decodes standard response data
only; OEM-specific PIDs and protocol framing are out of scope.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

class DecodeError(ValueError):
    """The response is malformed, incomplete, negative, or not the expected service."""


@dataclass(frozen=True)
class DecodedValue:
    pid: int
    name: str
    value: float
    unit: str
    raw: bytes


_PID_LAYOUT: dict[int, tuple[str, str, int]] = {
    # PID: name, unit, required data-byte count
    0x05: ("coolant_temperature", "degC", 1),
    0x0B: ("manifold_absolute_pressure", "kPa", 1),
    0x0C: ("engine_speed", "rpm", 2),
    0x11: ("throttle_position", "%", 1),
    0x42: ("control_module_voltage", "V", 2),
}


def parse_elm_payload(response: str | bytes) -> bytes:
    """Parse common headerless ELM hex output into bytes.

    Accepts compact or whitespace-separated hex, CR/LF, prompt markers, and the
    SEARCHING... preamble. Deliberately rejects CAN headers, multiple ECUs, status
    prose, and ISO-TP framing instead of guessing how to remove them.
    """
    if isinstance(response, bytes):
        try:
            text = response.decode("ascii")
        except UnicodeDecodeError as exc:
            raise DecodeError("ELM response is not ASCII") from exc
    elif isinstance(response, str):
        text = response
    else:
        raise TypeError("response must be str or bytes")

    text = re.sub(r"(?i)SEARCHING\.\.\.", " ", text)
    text = text.replace(">", " ").replace("\r", " ").replace("\n", " ")
    tokens = text.split()
    if not tokens:
        raise DecodeError("empty ELM response")
    if any(token.upper() in {"NO", "DATA", "UNABLE", "ERROR", "STOPPED", "BUFFER"} for token in tokens):
        raise DecodeError(f"ELM adapter reported: {' '.join(tokens)}")

    hex_text = "".join(tokens)
    if not re.fullmatch(r"[0-9a-fA-F]+", hex_text):
        raise DecodeError("response contains non-hex data or unsupported headers")
    if len(hex_text) % 2:
        raise DecodeError("response contains an odd number of hex digits")
    return bytes.fromhex(hex_text)


def _service_payload(response: str | bytes, expected_service: int) -> bytes:
    payload = parse_elm_payload(response)
    if not payload:
        raise DecodeError("empty response payload")
    if payload[0] == 0x7F:
        if len(payload) < 3:
            raise DecodeError("truncated negative response")
        raise DecodeError(f"negative response to service 0x{payload[1]:02X}, NRC 0x{payload[2]:02X}")
    if payload[0] != expected_service:
        raise DecodeError(f"expected response service 0x{expected_service:02X}, got 0x{payload[0]:02X}")
    return payload[1:]


def decode_supported_pids(response: str | bytes, *, requested_pid: int = 0x00) -> tuple[int, ...]:
    """Decode a Mode 01 supported-PID bitmap response (PID 00/20/40...)."""
    if requested_pid not in (0x00, 0x20, 0x40, 0x60, 0x80, 0xA0, 0xC0):
        raise ValueError("requested_pid must be a supported-PID bitmap boundary")
    data = _service_payload(response, 0x41)
    if len(data) != 5 or data[0] != requested_pid:
        raise DecodeError("supported-PID response must contain requested PID and exactly 4 bitmap bytes")
    bitmap = int.from_bytes(data[1:], "big")
    supported = tuple(requested_pid + bit + 1 for bit in range(32) if bitmap & (1 << (31 - bit)))
    return supported


def decode_pid_response(response: str | bytes, *, pid: int) -> DecodedValue:
    """Decode selected generic Mode 01 PIDs; unsupported PIDs fail explicitly."""
    if isinstance(pid, bool) or not isinstance(pid, int) or not 0 <= pid <= 0xFF:
        raise ValueError("pid must be an integer from 0 to 255")
    if pid not in _PID_LAYOUT:
        raise DecodeError(f"Mode 01 PID 0x{pid:02X} is not decoded by this SDK")
    name, unit, size = _PID_LAYOUT[pid]
    data = _service_payload(response, 0x41)
    if len(data) != size + 1 or data[0] != pid:
        raise DecodeError(f"expected PID 0x{pid:02X} with exactly {size} data byte(s)")
    raw = bytes(data[1:])
    a = raw[0]
    if pid == 0x05:
        value = float(a - 40)
    elif pid == 0x0B:
        value = float(a)
    elif pid == 0x0C:
        value = ((raw[0] << 8) | raw[1]) / 4.0
    elif pid == 0x11:
        value = a * 100.0 / 255.0
    elif pid == 0x42:
        value = ((raw[0] << 8) | raw[1]) / 1000.0
    else:  # Protected by _PID_LAYOUT; explicit guard avoids silent future fallthrough.
        raise DecodeError(f"PID 0x{pid:02X} has no decoder")
    return DecodedValue(pid=pid, name=name, value=value, unit=unit, raw=raw)


def _decode_dtc(first: int, second: int) -> str:
    system = "PCBU"[(first >> 6) & 0x03]
    digit1 = (first >> 4) & 0x03
    digit2 = first & 0x0F
    digit3 = (second >> 4) & 0x0F
    digit4 = second & 0x0F
    return f"{system}{digit1}{digit2:X}{digit3:X}{digit4:X}"


def decode_dtc_response(response: str | bytes) -> tuple[str, ...]:
    """Decode generic Mode 03 DTCs; 00 00 padding is ignored."""
    data = _service_payload(response, 0x43)
    if len(data) % 2:
        raise DecodeError("Mode 03 response has an incomplete DTC pair")
    codes: list[str] = []
    for offset in range(0, len(data), 2):
        first, second = data[offset], data[offset + 1]
        if first == 0 and second == 0:
            continue
        codes.append(_decode_dtc(first, second))
    return tuple(codes)
