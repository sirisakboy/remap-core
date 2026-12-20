"""Profile-driven sensor advisory checks; results are not diagnoses."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


class SensorProfileError(ValueError):
    """Invalid or incomplete sensor threshold profile."""


REQUIRED_THRESHOLDS = {
    "eot_implausible_low_c", "eot_implausible_high_c", "cold_compare_below_c",
    "cold_delta_max_c", "warm_min_c", "tp_closed_max_pct", "tp_wide_open_min_pct",
    "map_engine_off_min_kpa", "map_idle_max_kpa", "o2_min_voltage_swing_v",
}


def load_sensor_profile(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SensorProfileError(f"cannot load sensor profile: {exc}") from exc
    return validate_sensor_profile(data)


def validate_sensor_profile(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise SensorProfileError("sensor profile must be a JSON object with schema_version 1")
    for identity_field in ("make", "model", "model_year", "ecu_part_number"):
        value = data.get(identity_field)
        if not isinstance(value, str) or not value.strip() or "unverified" in value.lower():
            raise SensorProfileError(f"profile must include exact {identity_field}; generic/unmapped profiles are not applicable")
    if data.get("verification_status") not in {"reference_only", "candidate", "offline_format_verified"}:
        raise SensorProfileError("sensor profile status is unsupported")
    source = data.get("threshold_source")
    if not isinstance(source, str) or not source.strip():
        raise SensorProfileError("threshold_source is required")
    thresholds = data.get("thresholds")
    if not isinstance(thresholds, dict) or set(thresholds) != REQUIRED_THRESHOLDS:
        raise SensorProfileError("profile thresholds are missing or contain unknown fields")
    for key, value in thresholds.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise SensorProfileError(f"threshold {key} must be a finite number")
    if thresholds["eot_implausible_low_c"] >= thresholds["eot_implausible_high_c"]:
        raise SensorProfileError("EOT lower threshold must be below upper threshold")
    if thresholds["cold_delta_max_c"] < 0:
        raise SensorProfileError("cold_delta_max_c must be non-negative")
    if not thresholds["eot_implausible_low_c"] <= thresholds["cold_compare_below_c"] <= thresholds["eot_implausible_high_c"]:
        raise SensorProfileError("cold comparison threshold must lie inside the EOT plausibility range")
    if not thresholds["eot_implausible_low_c"] <= thresholds["warm_min_c"] <= thresholds["eot_implausible_high_c"]:
        raise SensorProfileError("warm_min_c must lie inside the EOT plausibility range")
    if not 0 <= thresholds["tp_closed_max_pct"] < thresholds["tp_wide_open_min_pct"] <= 100:
        raise SensorProfileError("TP thresholds must be ordered within 0..100 percent")
    if not 0 <= thresholds["map_engine_off_min_kpa"] <= 255:
        raise SensorProfileError("MAP engine-off threshold must be within the 0..255 kPa PID range")
    if not 0 <= thresholds["map_idle_max_kpa"] <= 255:
        raise SensorProfileError("MAP idle threshold must be within the 0..255 kPa PID range")
    if thresholds["o2_min_voltage_swing_v"] < 0:
        raise SensorProfileError("O2 voltage swing threshold must be non-negative")
    return data


class SensorDoctor:
    """Return cautious advisories using a required model-specific JSON profile."""

    def __init__(self, ecu, profile: dict[str, Any]):
        self.ecu = ecu
        self.profile = validate_sensor_profile(profile)
        self.thresholds = self.profile["thresholds"]
        self.profile_label = f"{self.profile['make']} {self.profile['model']} ({self.profile['verification_status']})"

    @staticmethod
    def _number(values: dict[str, Any], key: str) -> float | None:
        value = values.get(key) if isinstance(values, dict) else None
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return None
        return float(value)

    def _advisory(self, text: str, status: str = "ADVISORY") -> tuple[str, str]:
        return status, f"[{self.profile_label}] {text}; ตรวจยืนยันกับคู่มือซ่อม/ข้อมูลที่ตรง ECU ก่อนสรุป"

    def judge_eot(self, on: dict[str, Any], idle: dict[str, Any]) -> tuple[str, str]:
        eot = self._number(on, "eot")
        iat = self._number(on, "iat")
        warm_eot = self._number(idle, "eot")
        if eot is None or iat is None or warm_eot is None:
            return self._advisory("ข้อมูล EOT/IAT ไม่ครบหรือไม่ใช่ตัวเลข", "INSUFFICIENT_DATA")
        t = self.thresholds
        if eot < t["eot_implausible_low_c"] or eot > t["eot_implausible_high_c"]:
            return self._advisory(f"EOT {eot:g}°C อยู่นอกช่วง threshold ใน profile", "ADVISORY")
        if eot < t["cold_compare_below_c"] and abs(eot - iat) > t["cold_delta_max_c"]:
            return self._advisory(f"ตอนเครื่องเย็น EOT {eot:g}°C ต่างจาก IAT {iat:g}°C เกิน threshold", "ADVISORY")
        if warm_eot < t["warm_min_c"]:
            return self._advisory(f"EOT {warm_eot:g}°C ยังต่ำกว่า warm threshold; ข้อมูลนี้ไม่ยืนยันความเสียหาย", "OBSERVATION")
        return self._advisory(f"อ่านค่า EOT ได้ {warm_eot:g}°C; ยังไม่ใช่ผลวินิจฉัย", "OBSERVATION")

    def judge_tp(self, on: dict[str, Any], snap: dict[str, Any]) -> tuple[str, str]:
        closed = self._number(on, "tp")
        open_value = self._number(snap, "tp")
        if closed is None or open_value is None:
            return self._advisory("ข้อมูล TP ไม่ครบหรือไม่ใช่ตัวเลข", "INSUFFICIENT_DATA")
        t = self.thresholds
        if closed > t["tp_closed_max_pct"]:
            return self._advisory(f"ค่า TP ขณะปิด {closed:g}% สูงกว่า threshold ใน profile")
        if open_value < t["tp_wide_open_min_pct"]:
            return self._advisory(f"ค่า TP ที่เปิดสุด {open_value:g}% ต่ำกว่า threshold ใน profile")
        return self._advisory(f"อ่านค่า TP ได้ {closed:g}% ถึง {open_value:g}%; ยังไม่ใช่ผลวินิจฉัย", "OBSERVATION")

    def judge_map(self, on: dict[str, Any], idle: dict[str, Any]) -> tuple[str, str]:
        engine_off = self._number(on, "map")
        idle_map = self._number(idle, "map")
        if engine_off is None or idle_map is None:
            return self._advisory("ข้อมูล MAP ไม่ครบหรือไม่ใช่ตัวเลข", "INSUFFICIENT_DATA")
        t = self.thresholds
        if engine_off < t["map_engine_off_min_kpa"]:
            return self._advisory(f"MAP ขณะเครื่องดับ {engine_off:g} kPa ต่ำกว่า threshold ใน profile")
        if idle_map > t["map_idle_max_kpa"]:
            return self._advisory(f"MAP ขณะเดินเบา {idle_map:g} kPa สูงกว่า threshold ใน profile")
        return self._advisory(f"อ่านค่า MAP ได้ {idle_map:g} kPa; ยังไม่ใช่ผลวินิจฉัย", "OBSERVATION")

    def judge_o2(self, samples: list[float]) -> tuple[str, str]:
        if not isinstance(samples, list) or not samples or any(
            isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in samples
        ):
            return self._advisory("ตัวอย่าง O2 ว่างหรือมีค่าที่ไม่ใช่ตัวเลข finite", "INSUFFICIENT_DATA")
        swing = max(samples) - min(samples)
        minimum = self.thresholds["o2_min_voltage_swing_v"]
        if swing < minimum:
            return self._advisory(f"ช่วงแกว่ง O2 {swing:g} V ต่ำกว่า threshold ใน profile", "ADVISORY")
        return self._advisory(f"ช่วงแกว่ง O2 {swing:g} V; ต้องตรวจเงื่อนไข closed-loop/อุณหภูมิประกอบ", "OBSERVATION")
