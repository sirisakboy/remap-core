"""Read-only, offline adapter for a trusted XDFKIT-TH CLI binary.

Only the explicit conversion-to-JSON operation is allowed. Inputs are copied
into a temporary directory; the caller's source file is never passed by path or
modified. This is a process boundary, not an OS security sandbox: only run a
trusted locally-built XDFKIT-TH executable.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any


class XDFKitBridgeError(RuntimeError):
    """XDFKIT is missing, failed, timed out, or returned an unsupported model."""


SUPPORTED_INPUTS = {".xdf", ".kp"}
MAX_INPUT_BYTES = 32 * 1024 * 1024


def _find_xdfkit(explicit: str | None) -> str:
    candidate = explicit or os.environ.get("XDFKIT_BIN")
    if candidate:
        path = Path(candidate).expanduser()
        if not path.is_file() or not os.access(path, os.X_OK):
            raise XDFKitBridgeError("XDFKIT executable path is missing or not executable")
        return str(path.resolve())
    found = shutil.which("xdfkit")
    if not found:
        raise XDFKitBridgeError(
            "XDFKIT-TH CLI is not built/installed; build the trusted project and pass --xdfkit PATH"
        )
    return str(Path(found).resolve())


def inspect_definition(input_path: str | Path, *, xdfkit: str | None = None,
                       timeout_seconds: float = 20.0) -> dict[str, Any]:
    """Convert an XDF/KP definition to canonical JSON in a temporary sandbox.

    Returns a small map inventory only. No output is written beside the source,
    no map edits are applied, and no ECU/vehicle connection is possible here.
    """
    requested = Path(input_path).expanduser()
    if requested.suffix.lower() not in SUPPORTED_INPUTS:
        raise XDFKitBridgeError("only .xdf and .kp map definitions are accepted")
    try:
        source = requested.resolve(strict=True)
    except OSError as exc:
        raise XDFKitBridgeError(f"input file cannot be resolved: {exc}") from exc
    if not source.is_file():
        raise XDFKitBridgeError("input must be a regular XDF or KP file")
    size = source.stat().st_size
    if size <= 0 or size > MAX_INPUT_BYTES:
        raise XDFKitBridgeError(f"input size must be between 1 and {MAX_INPUT_BYTES} bytes")
    executable = _find_xdfkit(xdfkit)

    with tempfile.TemporaryDirectory(prefix="motorboy-xdfkit-") as temp_dir:
        scratch = Path(temp_dir)
        isolated_input = scratch / ("input" + source.suffix.lower())
        shutil.copyfile(source, isolated_input)
        command = [executable, "-f", "json", str(isolated_input), "-"]
        try:
            completed = subprocess.run(
                command,
                cwd=scratch,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout_seconds,
                check=False,
                shell=False,
                env={"PATH": os.environ.get("PATH", ""), "LANG": "C.UTF-8"},
            )
        except subprocess.TimeoutExpired as exc:
            raise XDFKitBridgeError("XDFKIT conversion timed out") from exc
        except OSError as exc:
            raise XDFKitBridgeError(f"could not run XDFKIT: {exc}") from exc
        if completed.returncode != 0:
            detail = completed.stderr.decode("utf-8", errors="replace")[:1200].strip()
            raise XDFKitBridgeError(f"XDFKIT exited {completed.returncode}: {detail or 'no details'}")
        if len(completed.stdout) > MAX_INPUT_BYTES:
            raise XDFKitBridgeError("XDFKIT JSON output exceeded the size limit")
        try:
            model = json.loads(completed.stdout)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise XDFKitBridgeError("XDFKIT did not return valid UTF-8 JSON") from exc

    if not isinstance(model, dict) or model.get("schema") != "xdfkit-model/1":
        raise XDFKitBridgeError("XDFKIT returned an unsupported canonical model schema")
    objects = model.get("objects")
    if not isinstance(objects, list):
        raise XDFKitBridgeError("canonical model is missing its objects array")

    maps: list[dict[str, Any]] = []
    for item in objects:
        if not isinstance(item, dict):
            raise XDFKitBridgeError("canonical model contains a malformed map entry")
        value = item.get("value") if isinstance(item.get("value"), dict) else {}
        maps.append({
            "id": item.get("id"),
            "name": item.get("name") or item.get("id") or item.get("key"),
            "address": item.get("address"),
            "shape": item.get("shape"),
            "rows": item.get("rows"),
            "cols": item.get("cols"),
            "unit": value.get("units"),
            "conversion": value.get("conversion"),
        })
    provenance = model.get("provenance") if isinstance(model.get("provenance"), dict) else {}
    return {
        "ok": True,
        "operation": "offline_definition_inspection",
        "read_only": True,
        "ecu_connected": False,
        "source_name": source.name,
        "source_sha256": provenance.get("sha256"),
        "map_count": len(maps),
        "maps": maps,
        "warning": "XDFKIT parsing is not evidence of ECU compatibility, checksum validity, or safe writes. No map data was changed.",
    }
