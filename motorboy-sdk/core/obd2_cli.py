"""Structured, read-only SAE OBD-II decoders for the JSON CLI.

This module decodes already received response bytes. It does not open transports,
identify a vehicle, or imply that a manufacturer ECU implements these services.
"""
from __future__ import annotations

import re
from typing import Any

from core.ecu import Obd2ProtocolError, UnsupportedPidError, decode_dtc, decode_pid

PID_META = {
    0x05: {"name": "coolant_temperature", "unit": "degC", "formula": "A - 40"},
    0x0B: {"name": "manifold_absolute_pressure", "unit": "kPa", "formula": "A"},
    0x0C: {"name": "engine_speed", "unit": "rpm", "formula": "(256*A + B) / 4"},
    0x11: {"name": "throttle_position", "unit": "percent", "formula": "100*A / 255"},
    0x42: {"name": "control_module_voltage", "unit": "V", "formula": "(256*A + B) / 1000"},
}


class ObdDecodeError(ValueError):
    """Input cannot be decoded as the requested supported OBD service response."""


def _bytes(response: str | bytes) -> bytes:
    if isinstance(response, bytes):
        try:
            text = response.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ObdDecodeError("response_must_be_ascii_hex") from exc
    elif isinstance(response, str):
        text = response
    else:
        raise ObdDecodeError("response_must_be_string_or_bytes")
    text = re.sub(r"(?i)SEARCHING\.\.\.", " ", text)
    text = text.replace(">", " ").replace("\r", " ").replace("\n", " ")
    tokens = text.split()
    if not tokens:
        raise ObdDecodeError("empty_response")
    if any(token.upper() in {"NO", "DATA", "UNABLE", "ERROR", "STOPPED"} for token in tokens):
        raise ObdDecodeError("adapter_reported_error")
    compact = "".join(tokens)
    if not re.fullmatch(r"[0-9a-fA-F]+", compact) or len(compact) % 2:
        raise ObdDecodeError("malformed_hex_or_unhandled_headers")
    return bytes.fromhex(compact)


def _payload(response: str | bytes, expected_service: int) -> bytes:
    data = _bytes(response)
    if data[0] == 0x7F:
        if len(data) != 3:
            raise ObdDecodeError("malformed_negative_response")
        raise ObdDecodeError(f"negative_response_service_{data[1]:02X}_nrc_{data[2]:02X}")
    if data[0] != expected_service:
        raise ObdDecodeError(f"wrong_response_service_expected_{expected_service:02X}_got_{data[0]:02X}")
    return data[1:]


def decode_pid_record(response: str | bytes, pid: int) -> dict[str, Any]:
    if isinstance(pid, bool) or not isinstance(pid, int) or not 0 <= pid <= 0xFF:
        raise ObdDecodeError("pid_must_be_integer_0_to_255")
    meta = PID_META.get(pid)
    if meta is None:
        raise UnsupportedPidError(f"Mode 01 PID 0x{pid:02X} is not implemented")
    payload = _payload(response, 0x41)
    byte_count = 1 if pid in (0x05, 0x0B, 0x11) else 2
    if len(payload) != byte_count + 1 or payload[0] != pid:
        raise ObdDecodeError(f"expected_41_{pid:02X}_plus_{byte_count}_data_bytes")
    value = decode_pid(response, pid)
    raw = list(payload[1:])
    return {
        "ok": True,
        "operation": "obd2.decode_pid",
        "read_only": True,
        "hardware_access": False,
        "standard_scope": "generic_SAE_OBDII_reference",
        "vehicle_applicability": "not_established",
        "service": {"mode": 1, "response_hex": "41"},
        "pid": {"decimal": pid, "hex": f"{pid:02X}", **meta},
        "raw_bytes": raw,
        "value": value,
    }


def decode_dtc_record(response: str | bytes) -> dict[str, Any]:
    payload = _payload(response, 0x43)
    codes = decode_dtc(response)
    return {
        "ok": True,
        "operation": "obd2.decode_dtc",
        "read_only": True,
        "hardware_access": False,
        "standard_scope": "generic_SAE_OBDII_reference",
        "vehicle_applicability": "not_established",
        "service": {"mode": 3, "response_hex": "43"},
        "raw_bytes": list(payload),
        "dtcs": codes,
    }
