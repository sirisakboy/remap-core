"""Pure byte-oriented encoders/decoders; no I/O, logging, printing, or UI imports."""
from __future__ import annotations


class FrameDecodeError(ValueError):
    """Malformed or unsupported raw protocol frame."""


_PID_WIDTHS = {0x05: 1, 0x0B: 1, 0x0C: 2, 0x11: 1, 0x42: 2}


def hex_to_bytes(value: str) -> bytes:
    """Strictly convert whitespace-separated or compact hex to immutable bytes."""
    if not isinstance(value, str):
        raise TypeError("hex input must be str")
    compact = "".join(value.split())
    if len(compact) % 2 or any(ch not in "0123456789abcdefABCDEF" for ch in compact):
        raise ValueError("hex input must contain complete byte pairs only")
    return bytes.fromhex(compact)


def bytes_to_hex(value: bytes | bytearray | memoryview) -> str:
    """Convert bytes-like input to uppercase, space-separated hex."""
    if not isinstance(value, (bytes, bytearray, memoryview)):
        raise TypeError("input must be bytes-like")
    return bytes(value).hex(" ").upper()


def encode_obd_pid_request(pid: int) -> bytes:
    """Encode a generic OBD-II Mode 01 PID request payload (no CAN framing)."""
    if isinstance(pid, bool) or not isinstance(pid, int) or not 0 <= pid <= 0xFF:
        raise ValueError("pid must be an integer byte")
    return bytes((0x01, pid))


def decode_obd_pid_response(frame: bytes, pid: int) -> tuple[str, float, str]:
    """Decode supported SAE Mode 01 response bytes to (name, value, unit).

    `frame` is the service response payload after transport-level headers have
    been removed; it begins with 0x41, PID, and the PID data bytes.
    """
    if not isinstance(frame, bytes):
        raise TypeError("frame must be bytes")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid not in _PID_WIDTHS:
        raise FrameDecodeError(f"unsupported PID: {pid!r}")
    width = _PID_WIDTHS[pid]
    if len(frame) != width + 2 or frame[0] != 0x41 or frame[1] != pid:
        raise FrameDecodeError("response service, PID, or payload length mismatch")
    data = frame[2:]
    raw = int.from_bytes(data, "big")
    if pid == 0x05:
        return "ect", float(data[0] - 40), "degC"
    if pid == 0x0B:
        return "map", float(data[0]), "kPa"
    if pid == 0x0C:
        return "rpm", raw / 4.0, "rpm"
    if pid == 0x11:
        return "tps", data[0] * (100.0 / 255.0), "percent"
    if pid == 0x42:
        return "battery", raw / 1000.0, "V"
    raise FrameDecodeError(f"unsupported PID: 0x{pid:02X}")


def decode_obd_dtc_response(frame: bytes) -> tuple[str, ...]:
    """Decode SAE Mode 03 P/C/B/U code pairs; all-zero pairs are padding."""
    if not isinstance(frame, bytes):
        raise TypeError("frame must be bytes")
    if not frame or frame[0] != 0x43:
        raise FrameDecodeError("expected positive Mode 03 response service 0x43")
    payload = frame[1:]
    if len(payload) % 2:
        raise FrameDecodeError("Mode 03 response has an incomplete DTC pair")
    codes: list[str] = []
    systems = "PCBU"
    for first, second in zip(payload[::2], payload[1::2]):
        if first == 0 and second == 0:
            continue
        system = systems[(first >> 6) & 0x03]
        digit1 = (first >> 4) & 0x03
        codes.append(f"{system}{digit1}{first & 0x0F:X}{second >> 4:X}{second & 0x0F:X}")
    return tuple(codes)


def decode_honda_kline_dtc_payload(payload: bytes) -> tuple[tuple[int, int], ...]:
    """Decode three Honda numeric code/subcode pairs from extracted response data.

    This is not an SAE DTC response and not a whole K-Line frame. Layout follows
    the legacy eculib payload slots at offsets (3,4), (5,6), (7,8); applicability
    to a specific ECU model is not established by this pure byte function.
    """
    if not isinstance(payload, bytes):
        raise TypeError("payload must be bytes")
    if len(payload) < 9:
        raise FrameDecodeError("Honda DTC payload requires at least 9 bytes")
    result = []
    for offset in (3, 5, 7):
        code, subcode = payload[offset], payload[offset + 1]
        if code:
            result.append((code, subcode))
    return tuple(result)
