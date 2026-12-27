"""Offline validator for descriptive ECU profile JSON (no hardware access)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / "ecu_profile.schema.json"
HEX_BYTES = re.compile(r"^(?:[0-9A-Fa-f]{2})*$")
PROFILE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,127}$")
ROOT_FIELDS = {"schema_version", "profile_id", "status", "target", "ecu", "transport", "live_tables", "checksum_blocks", "provenance", "notes"}


class ProfileValidationError(ValueError):
    """Profile file does not satisfy the offline v1 contract."""


def _obj(value: Any, name: str, required: set[str], allowed: set[str] | None = None) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ProfileValidationError(f"{name} must be an object")
    missing = required - set(value)
    extra = set(value) - (allowed or required)
    if missing or extra:
        raise ProfileValidationError(f"{name}: missing={sorted(missing)}, unknown={sorted(extra)}")
    return value


def _text(value: Any, name: str, *, nullable: bool = False) -> None:
    if nullable and value is None:
        return
    if not isinstance(value, str) or not value.strip():
        raise ProfileValidationError(f"{name} must be a non-empty string" + (" or null" if nullable else ""))


def _hex(value: Any, name: str, *, nullable: bool = False) -> None:
    if nullable and value is None:
        return
    if not isinstance(value, str) or not HEX_BYTES.fullmatch(value):
        raise ProfileValidationError(f"{name} must be even-length hexadecimal bytes" + (" or null" if nullable else ""))


def validate_profile(data: Any) -> dict[str, Any]:
    root = _obj(data, "profile", ROOT_FIELDS - {"notes"}, ROOT_FIELDS)
    if root["schema_version"] != 1 or isinstance(root["schema_version"], bool):
        raise ProfileValidationError("schema_version must be integer 1")
    if not isinstance(root["profile_id"], str) or not PROFILE_ID.fullmatch(root["profile_id"]):
        raise ProfileValidationError("profile_id must be a lowercase id (2-128 characters)")
    if not isinstance(root["status"], str) or root["status"] not in {"reference_only", "candidate", "offline_format_verified"}:
        raise ProfileValidationError("unsupported status; hardware-verified/write-enabled states are not accepted")

    target = _obj(root["target"], "target", {"make", "model", "year", "market", "module"})
    for key, value in target.items():
        _text(value, f"target.{key}")
    if target["module"] not in {"engine_ecu", "abs", "tcu", "instrument_cluster", "bms_motor_controller", "other"}:
        raise ProfileValidationError("target.module is not supported by schema v1")

    ecu = _obj(root["ecu"], "ecu", {"manufacturer", "family", "part_number", "mcu_id", "hardware_id", "software_id", "calibration_id", "rom_size_bytes"},
               {"manufacturer", "family", "part_number", "part_number_evidence", "mcu_id", "hardware_id", "software_id", "calibration_id", "rom_size_bytes"})
    for key in ("manufacturer", "family", "part_number"):
        _text(ecu[key], f"ecu.{key}")
    for key in ("mcu_id", "hardware_id", "software_id", "calibration_id"):
        _text(ecu[key], f"ecu.{key}", nullable=True)
    if "part_number_evidence" in ecu and ecu["part_number_evidence"] not in {"manufacturer_document", "label_photo", "filename_only", "unknown"}:
        raise ProfileValidationError("ecu.part_number_evidence is invalid")
    size = ecu["rom_size_bytes"]
    if size is not None and (isinstance(size, bool) or not isinstance(size, int) or not 1 <= size <= 16_777_216):
        raise ProfileValidationError("ecu.rom_size_bytes must be null or 1..16777216")

    transport = _obj(root["transport"], "transport", {"protocol", "interface", "baudrate", "wakeup"})
    if transport["protocol"] not in {"iso9141", "iso14230_kwp", "can_raw", "can_isotp", "unknown"}:
        raise ProfileValidationError("transport.protocol is invalid")
    if transport["interface"] not in {"serial_kline_transceiver", "j2534", "can_adapter", "ble_bridge", "wifi_bridge", "unknown"}:
        raise ProfileValidationError("transport.interface is invalid")
    baud = transport["baudrate"]
    if baud is not None and (isinstance(baud, bool) or not isinstance(baud, int) or not 1 <= baud <= 1_000_000):
        raise ProfileValidationError("transport.baudrate must be null or 1..1000000")
    wake = _obj(transport["wakeup"], "transport.wakeup", {"method", "request_bytes_hex", "evidence_status", "source"})
    if wake["method"] not in {"none", "five_baud", "fast_init", "profile_specific", "unknown"}:
        raise ProfileValidationError("transport.wakeup.method is invalid")
    _hex(wake["request_bytes_hex"], "transport.wakeup.request_bytes_hex", nullable=True)
    if wake["evidence_status"] not in {"unverified", "documented", "bench_verified"}:
        raise ProfileValidationError("transport.wakeup.evidence_status is invalid")
    _text(wake["source"], "transport.wakeup.source")

    tables = root["live_tables"]
    if not isinstance(tables, list):
        raise ProfileValidationError("live_tables must be an array")
    table_ids: set[str] = set()
    for index, item in enumerate(tables):
        entry = _obj(item, f"live_tables[{index}]", {"id", "request_hex", "decoder_id", "evidence_status"},
                     {"id", "request_hex", "decoder_id", "evidence_status", "source"})
        for key in ("id", "decoder_id"):
            _text(entry[key], f"live_tables[{index}].{key}")
        if entry["id"] in table_ids:
            raise ProfileValidationError(f"duplicate live table id: {entry['id']}")
        table_ids.add(entry["id"])
        _hex(entry["request_hex"], f"live_tables[{index}].request_hex")
        if entry["evidence_status"] not in {"unverified", "synthetic_vector", "documented", "bench_verified"}:
            raise ProfileValidationError(f"live_tables[{index}].evidence_status is invalid")

    blocks = root["checksum_blocks"]
    if not isinstance(blocks, list):
        raise ProfileValidationError("checksum_blocks must be an array")
    block_ids: set[str] = set()
    checksum_spans: list[tuple[int, int, int, int, str]] = []
    for index, item in enumerate(blocks):
        entry = _obj(item, f"checksum_blocks[{index}]", {"id", "range_start", "range_end_exclusive", "checksum_offset", "width_bytes", "algorithm", "endian", "evidence_status"},
                     {"id", "range_start", "range_end_exclusive", "checksum_offset", "width_bytes", "algorithm", "endian", "evidence_status", "source", "test_vector_ids"})
        label = f"checksum_blocks[{index}]"
        _text(entry["id"], f"{label}.id")
        if entry["id"] in block_ids:
            raise ProfileValidationError(f"duplicate checksum block id: {entry['id']}")
        block_ids.add(entry["id"])
        start, end, offset, width = (entry[k] for k in ("range_start", "range_end_exclusive", "checksum_offset", "width_bytes"))
        if any(isinstance(n, bool) or not isinstance(n, int) for n in (start, end, offset, width)):
            raise ProfileValidationError(f"{label}: offsets and width must be integers")
        if start < 0 or end <= start or end > 16_777_216 or offset < 0 or width not in {1, 2, 4}:
            raise ProfileValidationError(f"{label}: invalid range/offset/width")
        if size is not None and (end > size or offset + width > size):
            raise ProfileValidationError(f"{label}: range/field exceeds declared ROM size")
        if start < offset + width and offset < end:
            raise ProfileValidationError(f"{label}: checksum field overlaps its calculation range")
        if entry["algorithm"] not in {"sum-complement", "byte-sum-complement", "unknown"}:
            raise ProfileValidationError(f"{label}.algorithm is invalid")
        if entry["endian"] not in {"little", "big", "not_applicable"}:
            raise ProfileValidationError(f"{label}.endian is invalid")
        if entry["evidence_status"] not in {"unverified", "synthetic_vector", "documented", "bench_verified"}:
            raise ProfileValidationError(f"{label}.evidence_status is invalid")
        if entry["algorithm"] == "sum-complement" and (end - start) % width:
            raise ProfileValidationError(f"{label}: word-sum range length must align to width")
        checksum_spans.append((start, end, offset, offset + width, entry["id"]))
        if "test_vector_ids" in entry and (not isinstance(entry["test_vector_ids"], list) or any(not isinstance(v, str) for v in entry["test_vector_ids"])):
            raise ProfileValidationError(f"{label}.test_vector_ids must be an array of strings")
    for i, (range_start, range_end, field_start, field_end, name) in enumerate(checksum_spans):
        for other_range_start, other_range_end, other_field_start, other_field_end, other_name in checksum_spans[i + 1:]:
            if field_start < other_field_end and other_field_start < field_end:
                raise ProfileValidationError(f"checksum fields overlap: {name} and {other_name}")
            if (range_start < other_field_end and other_field_start < range_end) or (
                other_range_start < field_end and field_start < other_range_end
            ):
                raise ProfileValidationError(f"checksum field overlaps another block's calculation range: {name} / {other_name}")

    provenance = _obj(root["provenance"], "provenance", {"source_note", "license", "content_sha256", "evidence_status"})
    _text(provenance["source_note"], "provenance.source_note")
    _text(provenance["license"], "provenance.license")
    if not isinstance(provenance["content_sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", provenance["content_sha256"]):
        raise ProfileValidationError("provenance.content_sha256 must be 64 lowercase hex characters")
    if provenance["evidence_status"] not in {"user_supplied_unverified", "public_reference", "manufacturer_document", "bench_captured"}:
        raise ProfileValidationError("provenance.evidence_status is invalid")
    if "notes" in root and (not isinstance(root["notes"], list) or any(not isinstance(note, str) for note in root["notes"])):
        raise ProfileValidationError("notes must be an array of strings")

    return root


def validate_file(path: str | Path) -> dict[str, Any]:
    profile_path = Path(path)
    try:
        raw = profile_path.read_bytes()
        if len(raw) > 1_048_576:
            raise ProfileValidationError("profile exceeds 1 MiB limit")
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProfileValidationError(f"cannot parse profile JSON: {exc}") from exc
    return validate_profile(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate descriptive ECU profile JSON offline; no hardware is opened.")
    parser.add_argument("profile", type=Path)
    parser.add_argument("--schema", type=Path, default=SCHEMA_PATH, help="schema path (for traceability; validation rules are implemented in this module)")
    args = parser.parse_args(argv)
    try:
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        if schema.get("$id") != "https://remap-core.invalid/schema/ecu_profile_v1.schema.json":
            raise ProfileValidationError("unexpected profile schema id")
        profile = validate_file(args.profile)
    except (OSError, json.JSONDecodeError, ProfileValidationError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"valid": True, "profile_id": profile["profile_id"], "status": profile["status"],
                      "hardware_access": False, "operations_enabled": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
