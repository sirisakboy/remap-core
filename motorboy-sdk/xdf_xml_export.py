#!/usr/bin/env python3
"""Safe XDF XML batch exporter/validator.

Copies only already-well-formed XML XDF files. It does not decrypt, unlock,
modify, or infer proprietary binary XDF formats. Outputs are new files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET


def inspect_xdf(path: Path) -> dict:
    raw = path.read_bytes()
    result = {
        "source": str(path),
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "classification": "xml" if raw.lstrip().startswith((b"<?xml", b"<!--", b"<")) else "binary_or_unknown",
        "xml_valid": False,
        "reason": None,
    }
    try:
        ET.fromstring(raw)
        result["xml_valid"] = True
        result["reason"] = "well_formed_xml"
    except (ET.ParseError, UnicodeDecodeError, ValueError) as exc:
        result["reason"] = f"not_readable_xml: {exc}"
    return result


def export_one(source: Path, destination: Path, overwrite: bool = False) -> dict:
    info = inspect_xdf(source)
    if not info["xml_valid"]:
        info.update(status="refused", destination=None)
        return info
    if destination.exists() and not overwrite:
        info.update(status="refused", destination=str(destination), reason="destination_exists")
        return info
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Atomic write, preserving the source bytes exactly.
    fd, tmp = tempfile.mkstemp(prefix=".xdf-export-", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(source.read_bytes())
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, destination)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    info.update(status="exported_xml_copy", destination=str(destination))
    return info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path, help="XDF file or directory to inspect")
    ap.add_argument("--output", type=Path, help="new output directory; XML inputs only")
    ap.add_argument("--overwrite", action="store_true", help="replace existing output files")
    args = ap.parse_args(argv)
    paths = sorted(args.input.rglob("*.xdf")) if args.input.is_dir() else [args.input]
    if not paths or any(not p.is_file() for p in paths):
        print(json.dumps({"error": "input_missing_or_no_xdf_files"}), file=sys.stderr)
        return 2
    reports = []
    for source in paths:
        if args.output:
            # Preserve relative paths for directory input; a single file uses its basename.
            relative = source.relative_to(args.input) if args.input.is_dir() else Path(source.name)
            reports.append(export_one(source, args.output / relative, args.overwrite))
        else:
            reports.append(inspect_xdf(source))
    print(json.dumps({"read_only_input": True, "reports": reports}, ensure_ascii=False, indent=2))
    return 0 if all(r.get("xml_valid") for r in reports) else 3


if __name__ == "__main__":
    raise SystemExit(main())
