"""Cautious lookup for codes transcribed from a secondary Honda DLC reference.

This is a lookup aid, not a model-specific diagnostic. Entries must be checked
against the exact motorcycle's service manual before parts or repair decisions.
"""
from __future__ import annotations


# Transcribed from honda-dlc-codes-2_compress.pdf as summarized in
# docs/drive-pdf-research-update.md. The source has label/OCR issues and unclear
# model coverage; keep the caveat attached to every result.
_REFERENCE: dict[int, dict[str, object]] = {
    1: {"area": "MAP sensor/circuit", "note": None},
    2: {"area": "MAP sensor/circuit", "note": None},
    7: {"area": "engine coolant temperature (ECT) sensor/circuit", "note": None},
    8: {"area": "throttle position (TP) sensor/circuit", "note": None},
    9: {"area": "intake air temperature (IAT) sensor/circuit", "note": None},
    11: {"area": "vehicle speed sensor/circuit", "note": None},
    12: {"area": "fuel injector circuit", "note": "cylinder/channel 1 in the source list"},
    13: {"area": "fuel injector circuit", "note": "cylinder/channel 2 in the source list"},
    14: {"area": "fuel injector circuit", "note": "cylinder/channel 3 in the source list"},
    15: {"area": "fuel injector circuit", "note": "cylinder/channel 4 in the source list"},
    18: {"area": "pulse-generator / ignition-pulse circuit", "note": None},
    19: {"area": "pulse-generator / ignition-pulse circuit", "note": None},
    21: {"area": "oxygen sensor / heater circuit", "note": "source marks California-only"},
    23: {"area": "oxygen sensor / heater circuit", "note": "source marks California-only"},
    33: {"area": "ECM E2-PROM", "note": None},
}

_SOURCE = "honda-dlc-codes-2_compress.pdf (secondary reference; extracted text)"
_WARNING = (
    "Reference-only mapping. Honda blink-code meanings vary by model/year/ECU; "
    "the source has extraction/label uncertainties. Confirm the exact code and "
    "diagnostic procedure in the vehicle-specific Honda service manual. This is "
    "not a diagnosis or instruction to replace parts."
)


def explain_honda_dlc_code(code: int) -> dict[str, object]:
    """Return a caveated reference mapping for a numeric Honda DLC/MIL code."""
    if isinstance(code, bool) or not isinstance(code, int) or not 0 <= code <= 99:
        raise ValueError("code_must_be_an_integer_from_0_to_99")
    item = _REFERENCE.get(code)
    return {
        "ok": True,
        "operation": "honda_reference.explain_dlc_code",
        "read_only": True,
        "hardware_access": False,
        "code_system": "Honda_numeric_DLC_MIL_reference",
        "code": code,
        "match": item is not None,
        "reference_meaning": item["area"] if item else None,
        "source_note": item["note"] if item else None,
        "source": _SOURCE,
        "applicability": "not_established_for_target_vehicle",
        "warning": _WARNING,
    }
