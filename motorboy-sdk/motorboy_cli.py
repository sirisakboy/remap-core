"""Sandbox-first, JSON-only MotorBoy CLI. The CLI exposes no write operations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from profile_loader import ProfileSourceError, list_profiles, load_profile
from xdfkit_bridge import XDFKitBridgeError, inspect_definition
from core.obd2_cli import decode_dtc_record, decode_pid_record, ObdDecodeError
from core.ecu import Obd2ProtocolError
from core.honda_dtc import HondaDtcPayloadError, decode_honda_dtc_payload
from core.honda_reference import explain_honda_dlc_code

REPO_ROOT = Path(__file__).resolve().parents[1]


class UsageError(Exception):
    pass


class JsonHelpAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        raise UsageError("help requested")


class JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise UsageError(message)

    def exit(self, status: int = 0, message: str | None = None) -> None:
        if message:
            raise UsageError(message.strip())
        raise UsageError("help requested" if status == 0 else "argument parsing failed")


def _emit(payload: dict[str, Any], exit_code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return exit_code


def _build_parser() -> JsonArgumentParser:
    parser = JsonArgumentParser(prog="motorboy_cli.py", add_help=False)
    parser.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=JsonArgumentParser)

    version_cmd = commands.add_parser("version", add_help=False)
    version_cmd.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)

    profile = commands.add_parser("profile", add_help=False)
    profile.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    profile_commands = profile.add_subparsers(dest="profile_command", required=True,
                                              parser_class=JsonArgumentParser)
    listing = profile_commands.add_parser("list", add_help=False)
    listing.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    show = profile_commands.add_parser("show", add_help=False)
    show.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    show.add_argument("--ecu", required=True, help="profile selector")

    obd = commands.add_parser("obd2", add_help=False)
    obd.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    obd_commands = obd.add_subparsers(dest="obd_command", required=True,
                                     parser_class=JsonArgumentParser)
    decode_pid = obd_commands.add_parser("decode-pid", add_help=False)
    decode_pid.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    decode_pid.add_argument("--pid", required=True, help="Mode 01 PID as hex, e.g. 0C")
    decode_pid.add_argument("--response", required=True, help="received response bytes, e.g. '41 0C 1A F8'")
    decode_dtc = obd_commands.add_parser("decode-dtc", add_help=False)
    decode_dtc.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    decode_dtc.add_argument("--response", required=True, help="Mode 03 response, e.g. '43 01 33 00 00'")

    honda_kline = commands.add_parser("honda-kline", add_help=False)
    honda_kline.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    honda_commands = honda_kline.add_subparsers(dest="honda_command", required=True,
                                                parser_class=JsonArgumentParser)
    honda_dtc = honda_commands.add_parser("decode-dtc", add_help=False)
    honda_dtc.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    honda_dtc.add_argument("--status", required=True, choices=("current", "past"))
    honda_dtc.add_argument("--payload", required=True,
                           help="extracted Honda K-Line response-data hex (not full frame)")
    explain_code = honda_commands.add_parser("explain-dlc", add_help=False)
    explain_code.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    explain_code.add_argument("--code", required=True, type=int,
                              help="numeric Honda DLC/MIL code from the vehicle")

    map_parser = commands.add_parser("map", add_help=False)
    map_parser.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    map_commands = map_parser.add_subparsers(dest="map_command", required=True,
                                             parser_class=JsonArgumentParser)
    inspect = map_commands.add_parser("inspect", add_help=False)
    inspect.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
    inspect.add_argument("--input", required=True, help="XDF or KP file to inspect offline")
    inspect.add_argument("--xdfkit", help="path to a trusted XDFKIT-TH CLI executable")
    inspect.add_argument("--timeout", type=float, default=20.0)

    for name in ("live", "read-dtc"):
        sub = commands.add_parser(name, add_help=False)
        sub.add_argument("-h", "--help", action=JsonHelpAction, nargs=0)
        modes = sub.add_mutually_exclusive_group()
        modes.add_argument("--fake", action="store_true",
                           help="use deterministic fabricated sandbox data; no hardware access")
        modes.add_argument("--port", help="serial adapter port, e.g. COM4")
        sub.add_argument("--ecu", required=True, help="vehicle target alias; PCX160 K1ZG remains UNKNOWN")
    return parser


def _run(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    if args.command == "version":
        version = (REPO_ROOT / "VERSION").read_text(encoding="ascii").strip()
        edition = (REPO_ROOT / "EDITION").read_text(encoding="ascii").strip()
        return {"ok": True, "product": "remap-core", "version": version,
                "edition": edition, "display_version": f"remap-core v{version} (edition {edition})"}, 0

    if args.command == "profile":
        try:
            if args.profile_command == "list":
                profiles = list_profiles(REPO_ROOT)
                return {"ok": True, "command": "profile list", "profiles": profiles}, 0
            profile = load_profile(args.ecu, REPO_ROOT)
            return {
                "ok": True,
                "command": "profile show",
                "profile": profile,
                "warning": profile.get("warning"),
            }, 0
        except ProfileSourceError as exc:
            return {"ok": False, "error_code": "profile_source_error", "error": str(exc)}, 3

    if args.command == "honda-kline" and args.honda_command == "decode-dtc":
        try:
            return decode_honda_dtc_payload(args.payload, status=args.status), 0
        except HondaDtcPayloadError as exc:
            return {
                "ok": False,
                "operation": "honda_kline.decode_dtc_payload",
                "read_only": True,
                "hardware_access": False,
                "error_code": "invalid_honda_kline_dtc_payload",
                "error": str(exc),
            }, 3

    if args.command == "honda-kline" and args.honda_command == "explain-dlc":
        try:
            return explain_honda_dlc_code(args.code), 0
        except ValueError as exc:
            return {
                "ok": False,
                "operation": "honda_reference.explain_dlc_code",
                "read_only": True,
                "hardware_access": False,
                "error_code": "invalid_honda_dlc_code",
                "error": str(exc),
            }, 3

    if args.command == "obd2":
        try:
            if args.obd_command == "decode-pid":
                token = args.pid.lower().removeprefix("0x")
                if not token or len(token) > 2 or any(c not in "0123456789abcdef" for c in token):
                    raise ObdDecodeError("pid_must_be_1_or_2_hex_digits")
                return decode_pid_record(args.response, int(token, 16)), 0
            return decode_dtc_record(args.response), 0
        except (ObdDecodeError, Obd2ProtocolError, ValueError) as exc:
            return {
                "ok": False,
                "operation": f"obd2.{args.obd_command}",
                "read_only": True,
                "hardware_access": False,
                "error_code": "invalid_or_unsupported_obd_response",
                "error": str(exc),
            }, 3

    if args.command == "map" and args.map_command == "inspect":
        try:
            return inspect_definition(args.input, xdfkit=args.xdfkit,
                                      timeout_seconds=args.timeout), 0
        except (XDFKitBridgeError, OSError, ValueError) as exc:
            return {
                "ok": False,
                "operation": "offline_definition_inspection",
                "read_only": True,
                "ecu_connected": False,
                "error": str(exc),
            }, 3

    if args.command in {"live", "read-dtc"}:
        try:
            profile = load_profile(args.ecu, REPO_ROOT)
        except ProfileSourceError as exc:
            return {"ok": False, "error_code": "unknown_profile", "error": str(exc)}, 2

        if profile["status"] == "UNKNOWN":
            return {
                "ok": False,
                "command": args.command,
                "status": "UNKNOWN",
                "ecu": profile["id"],
                "port_opened": False,
                "data": None,
                "dtcs": None,
                "warning": profile["warning"],
            }, 3

        if args.fake:
            common = {
                "command": args.command,
                "mode": "fake_reference_test",
                "ecu": profile["id"],
                "profile_status": "reference_only",
                "applicable_to_pcx160": False,
                "data_origin": "fabricated_test_fixture",
                "warning": profile["warning"] + "; ค่า fake ไม่ได้อ่านหรือคำนวณจาก log/ECU จริง",
            }
            if args.command == "live":
                common.update({
                    "ok": True,
                    "data": {"rpm": 1420, "speed_kph": 0, "eot_c": 76.0,
                             "map_kpa": 34.0, "tps_pct": 2.7},
                })
            else:
                common.update({
                    "ok": True,
                    "code_system": "Honda_KLine_numeric_code_subcode",
                    "dtcs": ["19-01"],
                    "dtc_note": "ตัวอย่าง DTC K-Line แบบตัวเลขจาก reference eculib เท่านั้น; ไม่ใช่รหัสที่อ่านจาก ECU/PCX จริง",
                })
            return common, 0

        if not args.port:
            return {"ok": False, "error": "choose --fake or provide --port"}, 2
        return {
            "ok": False,
            "command": args.command,
            "status": profile["status"],
            "ecu": profile["id"],
            "mode": "hardware",
            "port_opened": False,
            "error_code": "reference_transport_not_implemented",
            "message": "ไฟล์อ้างอิง PCX125 บันทึกการใช้ OpenPort J2534; CLI ยังไม่มี Honda K-Line transport ที่ตรงและผ่านการทดสอบ จึงไม่เปิดพอร์ต",
            "warning": profile["warning"],
        }, 3

    return {"ok": False, "error": "unsupported command"}, 2


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
        payload, code = _run(args)
        return _emit(payload, code)
    except UsageError as exc:
        text = str(exc)
        help_text = parser.format_help() if text == "help requested" else None
        payload = {"ok": text == "help requested", "error": None if text == "help requested" else text}
        if help_text:
            payload["help"] = help_text
        return _emit(payload, 0 if help_text else 2)


if __name__ == "__main__":
    raise SystemExit(main())
