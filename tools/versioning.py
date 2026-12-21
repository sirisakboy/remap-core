"""Repository release version helpers and consistency validation."""
from __future__ import annotations

from datetime import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_VERSION_PATTERN = re.compile(r"^(4\.5)\.(\d{3})$")


class VersionError(ValueError):
    """The repository release version is missing or inconsistent."""


def release_version(root: Path = ROOT) -> str:
    try:
        value = (root / "VERSION").read_text(encoding="ascii").strip()
    except (OSError, UnicodeDecodeError) as exc:
        raise VersionError(f"cannot read repository VERSION: {exc}") from exc
    if not _VERSION_PATTERN.fullmatch(value):
        raise VersionError("VERSION must use the locked 4.5.NNN format (three-digit patch)")
    return value


def edition(root: Path = ROOT) -> str:
    try:
        value = (root / "EDITION").read_text(encoding="ascii").strip()
        if not re.fullmatch(r"\d{4}-\d{2}", value):
            raise ValueError("not YYYY-MM")
        datetime.strptime(value, "%Y-%m")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise VersionError("EDITION must be a valid UTC year-month in YYYY-MM format") from exc
    return value


def semver_projection(version: str) -> str:
    """Map custom zero-padded patch to SemVer-compatible numeric patch."""
    match = _VERSION_PATTERN.fullmatch(version)
    if not match:
        raise VersionError("version must use the locked 4.5.NNN format")
    return f"{match.group(1)}.{int(match.group(2))}"


def validate_tool_versions(root: Path = ROOT) -> list[str]:
    """Check first-party package metadata and release stamp; return error messages."""
    version = release_version(root)
    current_edition = edition(root)
    semver = semver_projection(version)
    errors: list[str] = []
    cargo_files = (
        "ecu_tuner_core_pack/adapters/btleplug_scan/Cargo.toml",
        "map-bin-xdf-code/TunerPro-ALS/app/Cargo.toml",
    )
    for rel in cargo_files:
        try:
            content = (root / rel).read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"{rel}: {exc}")
            continue
        package_section = re.search(r"(?ms)^\[package\]\s*(.*?)(?=^\[|\Z)", content)
        version_match = re.search(r'(?m)^version\s*=\s*"([^"]+)"', package_section.group(1)) if package_section else None
        actual = version_match.group(1) if version_match else None
        if actual != semver:
            errors.append(f"{rel}: expected SemVer projection {semver}, got {actual!r}")

    json_versions = (
        ("map-bin-xdf-code/XDFKIT-TH/app/frontend/package.json", "version", semver),
        ("map-bin-xdf-code/XDFKIT-TH/app/frontend/package-lock.json", "version", semver),
        ("map-bin-xdf-code/XDFKIT-TH/app/wails.json", "info.productVersion", version),
    )
    for rel, key, expected in json_versions:
        try:
            data = json.loads((root / rel).read_text(encoding="utf-8"))
            actual = data
            for part in key.split("."):
                actual = actual[part]
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            errors.append(f"{rel}: {exc}")
            continue
        if actual != expected:
            errors.append(f"{rel}: expected {expected!r}, got {actual!r}")

    lock_path = root / "map-bin-xdf-code/XDFKIT-TH/app/frontend/package-lock.json"
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        if lock.get("packages", {}).get("", {}).get("version") != semver:
            errors.append(f"{lock_path.relative_to(root)}: root package entry must use {semver}")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError) as exc:
        errors.append(f"{lock_path.relative_to(root)}: {exc}")

    app_go = root / "map-bin-xdf-code/XDFKIT-TH/app/app.go"
    try:
        content = app_go.read_text(encoding="utf-8")
        if f'var AppVersion = "{version}"' not in content:
            errors.append(f"{app_go.relative_to(root)}: AppVersion does not match {version}")
        if f'var AppEdition = "{current_edition}"' not in content:
            errors.append(f"{app_go.relative_to(root)}: AppEdition does not match {current_edition}")
    except OSError as exc:
        errors.append(f"{app_go.relative_to(root)}: {exc}")
    source_checks = {
        "map-bin-xdf-code/XDFKIT-TH/Makefile": ("../../VERSION", "../../EDITION"),
        "map-bin-xdf-code/XDFKIT-TH/app/build.ps1": ("..\\..\\..\\VERSION", "..\\..\\..\\EDITION"),
        "ecu_tuner_core_pack/adapters/btleplug_scan/src/main.rs": ("../../../../VERSION", "../../../../EDITION"),
        "map-bin-xdf-code/TunerPro-ALS/app/src/app.rs": ("../../../../VERSION", "../../../../EDITION"),
        "motorboy-sdk/motorboy_cli.py": ('"VERSION"', '"EDITION"'),
        "motorboy-sdk/node_cli.mjs": ("../VERSION", "../EDITION"),
        "remap_sdk/cli.py": ('"VERSION"', '"EDITION"'),
        "tools/catalog_repo.py": ('"VERSION"', '"EDITION"'),
    }
    for rel, markers in source_checks.items():
        try:
            content = (root / rel).read_text(encoding="utf-8")
            if any(marker not in content for marker in markers):
                errors.append(f"{rel}: does not read both central VERSION and EDITION files")
        except OSError as exc:
            errors.append(f"{rel}: {exc}")
    return errors


def main() -> int:
    try:
        version = release_version()
        updated = edition()
        errors = validate_tool_versions()
    except VersionError as exc:
        print(f"version check failed: {exc}")
        return 1
    if errors:
        print("Version mismatch:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"remap-core v{version} (tool manifests synchronized; updated {updated} UTC)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
