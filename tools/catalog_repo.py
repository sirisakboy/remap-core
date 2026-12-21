#!/usr/bin/env python3
"""Generate a deterministic source/data inventory for this repository.

Uses Git's file list (tracked plus non-ignored untracked files), hashes bytes without
interpreting them, and labels unverified material conservatively. No third-party deps.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
LICENSE_NAMES = {
    "license", "license.txt", "license.md", "copying", "copying.txt",
    "copying.md", "notice", "notice.txt", "notice.md",
}
SENSITIVE_EXTENSIONS = {
    ".bin", ".rom", ".hex", ".eep", ".exe", ".dll", ".sys", ".cat",
    ".apk", ".sisx", ".cab", ".pkg", ".hqx",
}
CSV_FIELDS = [
    "path", "size_bytes", "sha256", "extension", "group", "license_evidence",
    "license_status", "review_status", "distribution_flag",
]


def git_paths(root: Path = ROOT) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        check=True, stdout=subprocess.PIPE,
    )
    paths = {p.decode("utf-8", "surrogateescape") for p in result.stdout.split(b"\0") if p}
    # Output manifests cannot hash themselves reproducibly.
    paths.difference_update({"FILE_CATALOG.csv", "FILE_CATALOG.json"})
    return sorted(paths)


def classify_group(path: str) -> str:
    parts = Path(path).parts
    top = parts[0] if parts else ""
    if top == "ECU": return "vehicle_data"
    if top == "Macros": return "legacy_macro"
    if top == "driver": return "legacy_driver"
    if top == "obd2-code": return "legacy_archive"
    if top == "ecu_tuner_core_pack":
        if "dependencies" in parts: return "third_party_dependency"
        if "vehicle_profiles" in parts: return "vehicle_profile_candidate"
        if "adapters" in parts or "transports" in parts: return "adapter_or_transport"
        return "review_pack"
    if top == "map-bin-xdf-code": return "map_tooling_or_reference"
    if top == "motorboy-sdk": return "prototype_sdk"
    if top == "eculib": return "legacy_library"
    if path.lower().endswith((".md", ".txt")): return "documentation"
    if top == "tools": return "repository_tooling"
    return "root_or_other"


def find_license_evidence(path: str, root: Path = ROOT) -> str:
    """Nearest ancestor directory containing a conventional license/notice file."""
    file_path = root / path
    for directory in (file_path.parent, *file_path.parent.parents):
        try:
            directory.relative_to(root)
        except ValueError:
            break
        candidates = sorted(
            p for p in directory.iterdir()
            if p.is_file() and p.name.lower() in LICENSE_NAMES
        )
        if candidates:
            return ";".join(p.relative_to(root).as_posix() for p in candidates)
        if directory == root:
            break
    return ""


def entry_for(path: str, root: Path = ROOT) -> dict[str, str | int]:
    file_path = root / path
    digest = hashlib.sha256()
    size = 0
    with file_path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    evidence = find_license_evidence(path, root)
    ext = file_path.suffix.lower()
    # A nearby LICENSE is evidence only; it does not prove this file is covered.
    license_status = "evidence_found_unverified" if evidence else "unknown_no_nearby_license"
    distribution = "review_before_distribution" if ext in SENSITIVE_EXTENSIONS else "review_provenance_before_distribution"
    if classify_group(path) in {"vehicle_data", "legacy_driver", "legacy_archive", "vehicle_profile_candidate"}:
        distribution = "exclude_until_reviewed"
    return {
        "path": path,
        "size_bytes": size,
        "sha256": digest.hexdigest(),
        "extension": ext or "[no-extension]",
        "group": classify_group(path),
        "license_evidence": evidence,
        "license_status": license_status,
        "review_status": "reference_only",
        "distribution_flag": distribution,
    }


def build_catalog(paths: Iterable[str], root: Path = ROOT) -> list[dict[str, str | int]]:
    return [entry_for(path, root) for path in sorted(paths)]


def write_catalog(rows: list[dict[str, str | int]], csv_path: Path, json_path: Path) -> None:
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with json_path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(rows, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    version = (ROOT / "VERSION").read_text(encoding="ascii").strip()
    edition = (ROOT / "EDITION").read_text(encoding="ascii").strip()
    parser.add_argument("--version", action="version",
                        version=f"remap-core v{version} (edition {edition})")
    parser.add_argument("--csv", default="FILE_CATALOG.csv", help="CSV output path relative to repository root")
    parser.add_argument("--json", default="FILE_CATALOG.json", help="JSON output path relative to repository root")
    args = parser.parse_args()
    try:
        rows = build_catalog(git_paths())
        write_catalog(rows, ROOT / args.csv, ROOT / args.json)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"catalog generation failed: {exc}", file=sys.stderr)
        return 1
    print(f"Catalogued {len(rows)} files into {args.csv} and {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
