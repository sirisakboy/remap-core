"""Command-line interface for hardware-free Remap SDK workflows."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from remap_sdk.map_package import PackageError, build_package, verify_package
from remap_sdk.obd2 import DecodeError, decode_dtc_response, decode_pid_response, decode_supported_pids
from remap_sdk.profiles import ProfileError, ProfileRegistry, load_profile


def _json_dump(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False))


def _read_json(path: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON file {path}: {exc}") from exc


def _profile_dict(profile) -> dict[str, Any]:
    return {
        "profile_id": profile.profile_id,
        "schema_version": profile.schema_version,
        "status": profile.status,
        "target": profile.target,
        "match_fields": profile.match_fields,
        "operations": list(profile.operations),
        "map_count": len(profile.maps),
        "provenance": profile.provenance,
    }


def _add_parser(subparsers, name: str, **kwargs):
    return subparsers.add_parser(name, **kwargs)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="remap",
        description="Hardware-free Remap SDK CLI. No command connects to a vehicle or writes an ECU.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("version", help="show the locked remap-core release version")

    package = commands.add_parser("package", help="create or verify an offline map-definition package")
    package_commands = package.add_subparsers(dest="package_command", required=True)
    create = package_commands.add_parser("create", help="create deterministic .remappack; definitions only")
    create.add_argument("--id", required=True, dest="package_id")
    create.add_argument("--source", required=True, help="provenance source label/reference")
    create.add_argument("--license", required=True, dest="license_id", help="license label; not legally verified")
    create.add_argument("--output", required=True)
    create.add_argument("files", nargs="+", help="definition files (.xdf, .a2l, .dam, .kp, .json, .yaml)")
    verify = package_commands.add_parser("verify", help="verify package structure and hashes without extracting")
    verify.add_argument("package")

    profile = commands.add_parser("profile", help="validate and resolve metadata-only ECU profiles")
    profile_commands = profile.add_subparsers(dest="profile_command", required=True)
    validate = profile_commands.add_parser("validate", help="validate a profile JSON")
    validate.add_argument("profile")
    listing = profile_commands.add_parser("list", help="list profiles from a directory")
    listing.add_argument("directory")
    resolve = profile_commands.add_parser("resolve", help="resolve exact identity metadata from JSON")
    resolve.add_argument("directory")
    resolve.add_argument("--identity", required=True, help="path to JSON identity object")

    obd = commands.add_parser("obd", help="decode generic read-only OBD response text")
    obd_commands = obd.add_subparsers(dest="obd_command", required=True)
    pid = obd_commands.add_parser("pid", help="decode supported Mode 01 PID")
    pid.add_argument("--pid", required=True, help="PID number (e.g. 0x0C)")
    pid.add_argument("--response", required=True, help="headerless ELM response hex")
    supported = obd_commands.add_parser("supported", help="decode supported-PID bitmap")
    supported.add_argument("--requested-pid", default="0x00")
    supported.add_argument("--response", required=True)
    dtc = obd_commands.add_parser("dtc", help="decode generic Mode 03 DTC response")
    dtc.add_argument("--response", required=True)
    return parser


def run(args: argparse.Namespace) -> int:
    if args.command == "version":
        root = Path(__file__).resolve().parents[1]
        version = (root / "VERSION").read_text(encoding="ascii").strip()
        edition = (root / "EDITION").read_text(encoding="ascii").strip()
        _json_dump({"ok": True, "product": "remap-core", "version": version,
                    "edition": edition, "display_version": f"remap-core v{version} (edition {edition})"})
        return 0

    if args.command == "package" and args.package_command == "create":
        path = build_package(
            args.files, args.output, package_id=args.package_id,
            source=args.source, license_id=args.license_id,
        )
        manifest = verify_package(path)
        _json_dump({
            "ok": True,
            "package": str(path),
            "package_id": manifest["package_id"],
            "package_status": manifest["package_status"],
            "files": manifest["files"],
            "note": "Integrity verified; ECU compatibility, map semantics, checksum, rights and signature are not verified.",
        })
        return 0

    if args.command == "package" and args.package_command == "verify":
        manifest = verify_package(args.package)
        _json_dump({"ok": True, "package": str(Path(args.package)), **manifest})
        return 0

    if args.command == "profile" and args.profile_command == "validate":
        profile = load_profile(args.profile)
        _json_dump({"ok": True, "profile": _profile_dict(profile)})
        return 0

    if args.command == "profile" and args.profile_command == "list":
        registry = ProfileRegistry.from_directory(args.directory)
        _json_dump({"ok": True, "profiles": [_profile_dict(p) for p in registry.list_profiles()]})
        return 0

    if args.command == "profile" and args.profile_command == "resolve":
        registry = ProfileRegistry.from_directory(args.directory)
        result = registry.resolve(_read_json(args.identity))
        _json_dump({
            "ok": result.status == "exact",
            "match_status": result.status,
            "profile_id": result.profile.profile_id if result.profile else None,
            "profile_status": result.profile.status if result.profile else None,
            "candidate_ids": list(result.candidates),
            "missing_fields": list(result.missing_fields),
            "evidence": list(result.evidence),
            "note": "Identity metadata match only; this does not verify vehicle support or enable an ECU operation.",
        })
        return {"exact": 0, "unknown": 2, "ambiguous": 3}[result.status]

    if args.command == "obd" and args.obd_command == "pid":
        try:
            pid = int(args.pid, 0)
        except ValueError as exc:
            raise ValueError("--pid must be a decimal or 0x-prefixed integer") from exc
        value = decode_pid_response(args.response, pid=pid)
        _json_dump({"ok": True, "pid": f"0x{value.pid:02X}", "name": value.name,
                    "value": value.value, "unit": value.unit, "raw_hex": value.raw.hex()})
        return 0

    if args.command == "obd" and args.obd_command == "supported":
        try:
            requested = int(args.requested_pid, 0)
        except ValueError as exc:
            raise ValueError("--requested-pid must be a decimal or 0x-prefixed integer") from exc
        pids = decode_supported_pids(args.response, requested_pid=requested)
        _json_dump({"ok": True, "requested_pid": f"0x{requested:02X}",
                    "supported_pids": [f"0x{value:02X}" for value in pids]})
        return 0

    if args.command == "obd" and args.obd_command == "dtc":
        _json_dump({"ok": True, "dtcs": list(decode_dtc_response(args.response)),
                    "note": "Generic DTC codes only; no OEM interpretation or repair advice."})
        return 0

    raise ValueError("unsupported command")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (PackageError, ProfileError, DecodeError, ValueError, OSError) as exc:
        _json_dump({"ok": False, "error": str(exc)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
