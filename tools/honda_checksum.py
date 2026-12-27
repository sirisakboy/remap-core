#!/usr/bin/env python3
"""Offline checksum inspection/repair for explicitly described Honda ECU dumps.

This tool never identifies a vehicle/ECU, guesses checksum locations, or flashes hardware.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile
from typing import Callable


class ChecksumError(ValueError):
    pass


def _check_bounds(data: bytes, start: int, end: int, offset: int, width: int) -> None:
    if width not in (1, 2, 4):
        raise ChecksumError("checksum width must be 1, 2, or 4 bytes")
    if not (0 <= start < end <= len(data)):
        raise ChecksumError("checksum range must be a non-empty half-open range within the file")
    if not (0 <= offset <= len(data) - width):
        raise ChecksumError("checksum field is outside the file")
    if start < offset + width and offset < end:
        raise ChecksumError("checksum field overlaps the calculation range; define an explicit excluded-field method instead")


def calculate(data: bytes, *, start: int, end: int, offset: int, width: int,
              algorithm: str, endian: str) -> tuple[int, int, int]:
    """Return (stored, expected, sum); end is exclusive, checksum bytes are excluded."""
    _check_bounds(data, start, end, offset, width)
    if endian not in ("big", "little"):
        raise ChecksumError("endian must be big or little")
    chunk = data[start:end]
    modulus = 1 << (8 * width)
    if algorithm == "sum-complement":
        if len(chunk) % width:
            raise ChecksumError("range length must be a multiple of checksum width")
        total = sum(int.from_bytes(chunk[i:i + width], endian) for i in range(0, len(chunk), width)) % modulus
        expected = (-total) % modulus
    elif algorithm == "byte-sum-complement":
        total = sum(chunk) % modulus
        expected = (-total) % modulus
    else:
        raise ChecksumError("algorithm must be sum-complement or byte-sum-complement")
    stored = int.from_bytes(data[offset:offset + width], endian)
    return stored, expected, total


def repair(data: bytes, **params: object) -> tuple[bytes, dict[str, int | str | bool]]:
    stored, expected, total = calculate(data, **params)  # type: ignore[arg-type]
    offset = int(params["offset"])
    width = int(params["width"])
    endian = str(params["endian"])
    output = bytearray(data)
    output[offset:offset + width] = expected.to_bytes(width, endian)
    return bytes(output), {"stored": stored, "expected": expected, "sum": total,
                           "changed": stored != expected}


def atomic_write(path: Path, data: bytes, *, force: bool) -> None:
    path = path.resolve()
    if path.exists() and not force:
        raise ChecksumError(f"output exists (use --force to replace): {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists() and not force:
            raise ChecksumError(f"output appeared during write: {path}")
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="input ECU binary; never modified")
    parser.add_argument("output", type=Path, nargs="?", help="repaired output path; omit for verify-only")
    parser.add_argument("--range-start", type=lambda s: int(s, 0), required=True)
    parser.add_argument("--range-end", type=lambda s: int(s, 0), required=True,
                        help="exclusive end offset")
    parser.add_argument("--checksum-offset", type=lambda s: int(s, 0), required=True)
    parser.add_argument("--width", type=int, choices=(1, 2, 4), required=True)
    parser.add_argument("--algorithm", choices=("sum-complement", "byte-sum-complement"), required=True)
    parser.add_argument("--endian", choices=("big", "little"), required=True)
    parser.add_argument("--force", action="store_true", help="allow replacing output file")
    args = parser.parse_args(argv)
    try:
        data = args.input.read_bytes()
        params = {"start": args.range_start, "end": args.range_end,
                  "offset": args.checksum_offset, "width": args.width,
                  "algorithm": args.algorithm, "endian": args.endian}
        output, result = repair(data, **params)
        print(json.dumps({"input_bytes": len(data), **result}, sort_keys=True))
        if args.output is None:
            return 0 if not result["changed"] else 1
        if result["changed"]:
            atomic_write(args.output, output, force=args.force)
            print(f"repaired copy written: {args.output}")
        else:
            atomic_write(args.output, data, force=args.force)
            print(f"checksum already valid; copy written: {args.output}")
        return 0
    except (OSError, ChecksumError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
