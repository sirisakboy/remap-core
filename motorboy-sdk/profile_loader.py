"""Load the Honda K-Line reference metadata that already exists in the repo.

This module does not synthesize a PCX160 profile. The only vehicle log present
is for PCX125 (2014-17); it is returned as reference_only. PCX160 K1ZG remains
UNKNOWN until a matching, identified log/profile is added to the source repo.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from typing import Any


class ProfileSourceError(RuntimeError):
    """An existing reference file is missing, malformed, or inconsistent."""


PARAMETERS_REL = Path(
    "ECU/Honda KLine/Bin-Xdf/ECU/Honda KLine/Parameters/Honda.xml"
)
PCX125_LOG_REL = Path(
    "ECU/Honda KLine/Bin-Xdf/ECU/Honda KLine/LogFiles/Honda PCX 125 (2014-17).xml"
)
PCX160_ALIASES = {"pcx160", "pcx160-k1zg", "pcx160-k1zg-n21", "30400-k1zg-n21"}
PCX125_ALIASES = {"pcx125-reference", "honda-kline-pcx125-reference"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_xml(path: Path) -> ET.Element:
    try:
        return ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise ProfileSourceError(f"cannot read reference XML {path}: {exc}") from exc


def load_honda_kline_reference(repo_root: str | Path) -> dict[str, Any]:
    """Extract protocol/log metadata; intentionally no PID formulas or normals."""
    root = Path(repo_root).resolve()
    params_path = root / PARAMETERS_REL
    log_path = root / PCX125_LOG_REL
    if not params_path.is_file():
        raise ProfileSourceError(f"required source file is missing: {PARAMETERS_REL}")
    if not log_path.is_file():
        raise ProfileSourceError(f"required source file is missing: {PCX125_LOG_REL}")

    params = _parse_xml(params_path)
    settings = params.find("./KLine/Settings")
    main = params.find("./Main")
    if settings is None or main is None:
        raise ProfileSourceError("Honda parameter XML lacks KLine settings or Main node")
    protocol = settings.get("Protocol")
    bus_init = settings.get("BusInit")
    baud_text = settings.get("Baudrate")
    try:
        baud = int(baud_text or "")
    except ValueError as exc:
        raise ProfileSourceError("Honda parameter XML has invalid Baudrate") from exc
    encrypted = main.get("Encrypted", "").lower() == "true"

    log_root = _parse_xml(log_path)
    info = log_root.findtext("Info", default="")
    adapter_match = re.search(r"Adapter:\s*([^\r\n]+)", info)
    protocol_match = re.search(
        r"J2534 adapter,\s*Protocol:\s*([^,]+),\s*(\d+)\s*baud,\s*BusInit:\s*([^\r\n]+)",
        info,
    )
    if adapter_match is None or protocol_match is None:
        raise ProfileSourceError("PCX125 log does not contain parseable adapter/protocol metadata")
    adapter = adapter_match.group(1)
    log_protocol, log_baud, log_bus_init = protocol_match.groups()
    if (protocol, bus_init, baud) != (log_protocol.strip(), log_bus_init.strip(), int(log_baud)):
        raise ProfileSourceError("Honda parameter XML and PCX125 log protocol metadata disagree")

    return {
        "id": "honda-kline-pcx125-reference",
        "status": "reference_only",
        "brand": "Honda",
        "model": "PCX 125",
        "model_year": "2014-17",
        "ecu_part_number": None,
        "hw_id": None,
        "sw_id": None,
        "cal_id": None,
        "transport": {
            "protocol": protocol,
            "bus_init": bus_init,
            "baud": baud,
            "adapter_from_log": adapter.strip(),
        },
        "source_files": [
            {"path": PARAMETERS_REL.as_posix(), "sha256": _sha256(params_path)},
            {"path": PCX125_LOG_REL.as_posix(), "sha256": _sha256(log_path)},
        ],
        "log_metadata": {
            "date": log_root.get("Date"),
            "ecu_family_label": log_root.get("ECU"),
        },
        "parameter_data_encrypted": encrypted,
        "pid_formulas": None,
        "sensor_normal": None,
        "applicable_to_pcx160": False,
        "warning": "ข้อมูลอ้างอิง PCX125 เท่านั้น ไม่ใช่โปรไฟล์ตรงรุ่น PCX160/K1ZG และไม่มีสูตร PID/ค่า sensor normal ที่ดึงได้จากไฟล์นี้",
    }


def load_profile(ecu: str, repo_root: str | Path) -> dict[str, Any]:
    """Return existing PCX125 reference or an explicit UNKNOWN for PCX160."""
    key = ecu.strip().lower()
    if key in PCX125_ALIASES:
        return load_honda_kline_reference(repo_root)
    if key in PCX160_ALIASES:
        return {
            "id": "pcx160-k1zg",
            "status": "UNKNOWN",
            "brand": "Honda",
            "model": "PCX 160",
            "ecu_part_number": None,
            "hw_id": None,
            "sw_id": None,
            "cal_id": None,
            "source_files": [],
            "warning": "ไม่มี log/profile ที่ยืนยันว่าเป็น PCX160 K1ZG; ห้ามเดา compatibility หรือใช้ข้อมูล PCX125 แทน",
        }
    raise ProfileSourceError(f"unknown profile selector: {ecu}")


def list_profiles(repo_root: str | Path) -> list[dict[str, Any]]:
    """List the existing reference and the unresolved pilot target."""
    return [
        load_honda_kline_reference(repo_root),
        load_profile("pcx160-k1zg", repo_root),
    ]
