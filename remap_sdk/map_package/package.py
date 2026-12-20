"""Build and verify deterministic offline map-definition packages.

Only definition/document formats are accepted; ECU firmware images and executable
content are intentionally excluded. Verification checks package integrity, not ECU
compatibility, map semantics, checksum correctness, rights, or permission to use.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tempfile
from typing import Any, Iterable
import zipfile


class PackageError(ValueError):
    """A definition package is invalid, unsafe, inconsistent, or too large."""


SCHEMA_VERSION = 1
MANIFEST_NAME = "manifest.json"
ALLOWED_EXTENSIONS = {".xdf", ".a2l", ".dam", ".kp", ".json", ".yaml", ".yml"}
MAX_ENTRIES = 256
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_MANIFEST_BYTES = 256 * 1024
_PACKAGE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,127}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _safe_name(name: str) -> str:
    if not isinstance(name, str):
        raise PackageError("package filename must be a string")
    path = PurePosixPath(name)
    if (not name or "\\" in name or path.is_absolute() or len(path.parts) != 1
            or path.name in {".", ".."} or name == MANIFEST_NAME):
        raise PackageError(f"unsafe or reserved package filename: {name!r}")
    if Path(name).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise PackageError(f"unsupported definition file type: {name}")
    return name


def _zip_info(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    return info


def build_package(
    definition_paths: Iterable[str | Path],
    output_path: str | Path,
    *,
    package_id: str,
    source: str,
    license_id: str,
) -> Path:
    """Create a deterministic `.remappack` ZIP; never overwrites existing output."""
    if not isinstance(package_id, str) or not _PACKAGE_ID.fullmatch(package_id):
        raise PackageError("package_id must be 2-128 lowercase ASCII letters, digits, '.', '_' or '-'")
    if not isinstance(source, str) or not source.strip() or source != source.strip():
        raise PackageError("source must be non-empty provenance text")
    if not isinstance(license_id, str) or not license_id.strip() or license_id != license_id.strip():
        raise PackageError("license_id must be non-empty; use an explicit unknown marker if unresolved")

    files: dict[str, bytes] = {}
    total = 0
    for source_path in definition_paths:
        path = Path(source_path)
        try:
            if path.is_symlink() or not path.is_file():
                raise PackageError(f"definition must be a regular, non-symlink file: {path}")
            name = _safe_name(path.name)
            if name in files:
                raise PackageError(f"duplicate definition filename: {name}")
            data = path.read_bytes()
        except OSError as exc:
            raise PackageError(f"cannot read definition file {path}: {exc}") from exc
        if len(data) > MAX_FILE_BYTES:
            raise PackageError(f"definition exceeds per-file limit: {name}")
        total += len(data)
        if total > MAX_TOTAL_BYTES:
            raise PackageError("definitions exceed total uncompressed size limit")
        if not data:
            raise PackageError(f"definition is empty: {name}")
        files[name] = data
        if len(files) > MAX_ENTRIES:
            raise PackageError("too many definition files")
    if not files:
        raise PackageError("at least one definition file is required")

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "package_id": package_id,
        "package_status": "candidate",
        "provenance": {"source": source, "license": license_id},
        "files": [
            {"path": name, "size_bytes": len(content), "sha256": _digest(content)}
            for name, content in sorted(files.items())
        ],
        "limitations": [
            "Definition package only; contains no ECU firmware image.",
            "Integrity does not establish vehicle compatibility, map semantics, checksum validity, or redistribution rights.",
            "Candidate status is not an authorization to edit, write, or flash an ECU.",
        ],
    }
    manifest_bytes = _json_bytes(manifest)
    target = Path(output_path)
    if target.exists() or target.is_symlink():
        raise PackageError(f"output already exists; refusing overwrite: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)

    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix=".remappack-", suffix=".tmp", dir=target.parent, delete=False) as tmp:
            temp_name = tmp.name
        with zipfile.ZipFile(temp_name, "w", allowZip64=False) as archive:
            archive.writestr(_zip_info(MANIFEST_NAME), manifest_bytes)
            for name, content in sorted(files.items()):
                archive.writestr(_zip_info(name), content)
        # Recheck to avoid clobbering a path created while the package was being built.
        if target.exists() or target.is_symlink():
            raise PackageError(f"output appeared during package build; refusing overwrite: {target}")
        os.replace(temp_name, target)
        temp_name = None
    except (OSError, zipfile.BadZipFile) as exc:
        raise PackageError(f"failed to create package: {exc}") from exc
    finally:
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
    return target


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise PackageError(f"duplicate JSON key in package manifest: {key}")
        obj[key] = value
    return obj


def _validate_manifest(raw: bytes) -> dict[str, Any]:
    if len(raw) > MAX_MANIFEST_BYTES:
        raise PackageError("package manifest exceeds size limit")
    try:
        manifest = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_json_keys)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PackageError(f"invalid UTF-8 JSON manifest: {exc}") from exc
    if not isinstance(manifest, dict):
        raise PackageError("package manifest must be a JSON object")
    if set(manifest) != {"schema_version", "package_id", "package_status", "provenance", "files", "limitations"}:
        raise PackageError("package manifest has missing or unknown fields")
    if manifest["schema_version"] != SCHEMA_VERSION or isinstance(manifest["schema_version"], bool):
        raise PackageError("unsupported package schema version")
    if manifest["package_status"] != "candidate":
        raise PackageError("package status must remain candidate")
    if not isinstance(manifest["package_id"], str) or not _PACKAGE_ID.fullmatch(manifest["package_id"]):
        raise PackageError("invalid package_id")
    provenance = manifest["provenance"]
    if not isinstance(provenance, dict) or set(provenance) != {"source", "license"}:
        raise PackageError("invalid package provenance")
    for field in ("source", "license"):
        if not isinstance(provenance[field], str) or not provenance[field].strip():
            raise PackageError(f"provenance.{field} must be non-empty")
    if not isinstance(manifest["limitations"], list) or any(not isinstance(x, str) for x in manifest["limitations"]):
        raise PackageError("limitations must be an array of strings")
    entries = manifest["files"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_ENTRIES:
        raise PackageError("files must contain between 1 and the entry limit")
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "size_bytes", "sha256"}:
            raise PackageError("invalid file entry in manifest")
        name = _safe_name(entry["path"])
        if name in seen:
            raise PackageError(f"duplicate manifest filename: {name}")
        seen.add(name)
        if isinstance(entry["size_bytes"], bool) or not isinstance(entry["size_bytes"], int):
            raise PackageError(f"invalid size for {name}")
        if not 1 <= entry["size_bytes"] <= MAX_FILE_BYTES:
            raise PackageError(f"size outside allowed range for {name}")
        if not isinstance(entry["sha256"], str) or not _SHA256.fullmatch(entry["sha256"]):
            raise PackageError(f"invalid sha256 for {name}")
    if sum(e["size_bytes"] for e in entries) > MAX_TOTAL_BYTES:
        raise PackageError("manifest total size exceeds limit")
    return manifest


def verify_package(package_path: str | Path) -> dict[str, Any]:
    """Verify archive structure and each definition digest without extracting files."""
    path = Path(package_path)
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if len(infos) > MAX_ENTRIES + 1:
                raise PackageError("package contains too many archive entries")
            names = [info.filename for info in infos]
            if len(names) != len(set(names)):
                raise PackageError("package contains duplicate archive paths")
            if MANIFEST_NAME not in names:
                raise PackageError("manifest.json is missing")
            for info in infos:
                if info.filename != MANIFEST_NAME:
                    _safe_name(info.filename)
                mode = (info.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)
                if stat.S_ISLNK(mode) or file_type not in (0, stat.S_IFREG):
                    raise PackageError(f"non-regular archive entry is not allowed: {info.filename}")
                if info.flag_bits & 0x1:
                    raise PackageError("encrypted archive entries are not allowed")
                if info.file_size > (MAX_MANIFEST_BYTES if info.filename == MANIFEST_NAME else MAX_FILE_BYTES):
                    raise PackageError(f"archive entry exceeds size limit: {info.filename}")
            manifest = _validate_manifest(archive.read(MANIFEST_NAME))
            declared = {entry["path"]: entry for entry in manifest["files"]}
            actual = set(names) - {MANIFEST_NAME}
            if actual != set(declared):
                raise PackageError("archive entries do not match manifest file list")
            total = 0
            for name, entry in declared.items():
                content = archive.read(name)
                total += len(content)
                if len(content) != entry["size_bytes"]:
                    raise PackageError(f"size mismatch for {name}")
                if _digest(content) != entry["sha256"]:
                    raise PackageError(f"sha256 mismatch for {name}")
            if total > MAX_TOTAL_BYTES:
                raise PackageError("actual package content exceeds total size limit")
            return manifest
    except PackageError:
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        raise PackageError(f"cannot verify package: {exc}") from exc
