"""Honda motorcycle K-Line DTC payload reader based on eculib's Honda get_faults.

Input is the response-data portion returned by eculib send_command (not a Mode 03
SAE response and not a full frame). Code decoding is limited to reading the two
numeric bytes at the documented offsets; no model-specific translation is made.
"""
from __future__ import annotations

from typing import Any


class HondaDtcPayloadError(ValueError):
    """Malformed extracted Honda K-Line fault response data."""


def _payload_bytes(data: str | bytes | bytearray | list[int]) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, bytearray):
        return bytes(data)
    if isinstance(data, list):
        if any(isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 255 for v in data):
            raise HondaDtcPayloadError("payload_list_must_contain_bytes")
        return bytes(data)
    if isinstance(data, str):
        compact = "".join(data.split())
        if len(compact) % 2 or any(ch not in "0123456789abcdefABCDEF" for ch in compact):
            raise HondaDtcPayloadError("payload_must_be_even_length_hex")
        return bytes.fromhex(compact)
    raise HondaDtcPayloadError("payload_must_be_hex_or_bytes")


def decode_honda_dtc_payload(data: str | bytes | bytearray | list[int], *, status: str) -> dict[str, Any]:
    """Decode the 3-slot numeric-pair layout used by eculib's Honda get_faults.

    Layout: response data bytes 3/4, 5/6 and 7/8 are code/subcode pairs;
    byte 2 equal to zero signals the end of records. Codes are decimal pairs
    rendered as e.g. ``19-01``, never SAE P/C/B/U codes.
    """
    if status not in {"current", "past"}:
        raise HondaDtcPayloadError("status_must_be_current_or_past")
    payload = _payload_bytes(data)
    if len(payload) < 9:
        raise HondaDtcPayloadError("honda_dtc_payload_requires_at_least_9_data_bytes")
    records = []
    for offset in (3, 5, 7):
        code, subcode = payload[offset], payload[offset + 1]
        if code != 0:
            records.append(f"{code:02d}-{subcode:02d}")
    return {
        "ok": True,
        "operation": "honda_kline.decode_dtc_payload",
        "read_only": True,
        "hardware_access": False,
        "code_system": "Honda_KLine_numeric_code_subcode",
        "source_layout": "eculib_honda_get_faults_response_data",
        "profile_applicability": "not_established",
        "status": status,
        "terminator_seen": payload[2] == 0,
        "raw_payload": list(payload),
        "dtcs": records,
    }
