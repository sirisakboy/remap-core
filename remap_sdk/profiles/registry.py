"""Read-only ECU profile registry with exact identity matching only.

Profiles are metadata, not ECU support claims. This module cannot access adapters,
write images, calculate checksums, or enable programming operations.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterable


class ProfileError(ValueError):
    """Profile package is invalid, unsafe, duplicate, or too large."""


PROFILE_STATUSES = {
    "reference_only", "candidate", "offline_format_verified",
    "read_only_verified", "write_verified",
}
IDENTITY_FIELDS = {"make", "model", "module", "year", "region"}
MATCH_FIELDS = {"ecu_part_number", "hardware_id", "software_id", "calibration_id"}
SAFE_OPERATIONS = {
    "identify", "read_live_data", "read_dtc", "read_calibration",
    "edit_offline", "verify_checksum",
}
MAX_PROFILE_BYTES = 1_048_576
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_PROFILE_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{1,127}$")


@dataclass(frozen=True)
class Profile:
    profile_id: str
    schema_version: int
    status: str
    target: dict[str, str]
    match_fields: dict[str, str]
    provenance: dict[str, str]
    operations: tuple[str, ...]
    maps: tuple[dict[str, Any], ...]
    content_sha256: str


@dataclass(frozen=True)
class Resolution:
    status: str  # exact | ambiguous | unknown
    profile: Profile | None
    candidates: tuple[str, ...]
    missing_fields: tuple[str, ...]
    evidence: tuple[str, ...]


def _nonempty_string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProfileError(f"{label} must be a non-empty string")
    if value != value.strip():
        raise ProfileError(f"{label} must not have leading or trailing whitespace")
    return value


def validate_profile(data: Any) -> Profile:
    if not isinstance(data, dict):
        raise ProfileError("profile root must be a JSON object")
    allowed = {
        "schema_version", "profile_id", "status", "target", "match_fields",
        "provenance", "operations", "maps",
    }
    extra = set(data) - allowed
    missing = allowed - set(data)
    if extra:
        raise ProfileError(f"unknown profile field(s): {', '.join(sorted(extra))}")
    if missing:
        raise ProfileError(f"missing profile field(s): {', '.join(sorted(missing))}")
    if data["schema_version"] != 1 or isinstance(data["schema_version"], bool):
        raise ProfileError("schema_version must be integer 1")

    profile_id = _nonempty_string(data["profile_id"], "profile_id")
    if not _PROFILE_ID.fullmatch(profile_id):
        raise ProfileError("profile_id must be 2-128 lowercase ASCII letters, digits, '.', '_' or '-'")
    status = _nonempty_string(data["status"], "status")
    if status not in PROFILE_STATUSES:
        raise ProfileError(f"unsupported profile status: {status}")
    if status in {"read_only_verified", "write_verified"}:
        raise ProfileError(f"profile status {status} requires signed review evidence and is not accepted by this registry version")

    target_data = data["target"]
    if not isinstance(target_data, dict) or not {"make", "model", "module"} <= set(target_data):
        raise ProfileError("target must include make, model, and module")
    if set(target_data) - IDENTITY_FIELDS:
        raise ProfileError("target contains an unsupported identity field")
    target = {key: _nonempty_string(value, f"target.{key}") for key, value in target_data.items()}

    match_data = data["match_fields"]
    if not isinstance(match_data, dict) or not match_data:
        raise ProfileError("match_fields must be a non-empty object")
    if set(match_data) - MATCH_FIELDS:
        raise ProfileError("match_fields contains an unsupported field")
    if "ecu_part_number" not in match_data:
        raise ProfileError("match_fields must include exact ecu_part_number")
    match_fields = {key: _nonempty_string(value, f"match_fields.{key}") for key, value in match_data.items()}

    provenance_data = data["provenance"]
    if not isinstance(provenance_data, dict) or set(provenance_data) != {"source", "license", "content_sha256"}:
        raise ProfileError("provenance must include exactly source, license, and content_sha256")
    provenance = {key: _nonempty_string(value, f"provenance.{key}") for key, value in provenance_data.items()}
    digest = provenance["content_sha256"]
    if not _SHA256.fullmatch(digest):
        raise ProfileError("provenance.content_sha256 must be 64 lowercase hex characters")

    operations_data = data["operations"]
    if not isinstance(operations_data, list) or any(not isinstance(item, str) for item in operations_data):
        raise ProfileError("operations must be an array of strings")
    if len(set(operations_data)) != len(operations_data):
        raise ProfileError("operations must not contain duplicates")
    forbidden = set(operations_data) - SAFE_OPERATIONS
    if forbidden:
        raise ProfileError(f"unsupported or unsafe operation(s): {', '.join(sorted(forbidden))}")
    # This registry version is metadata-only and has no trusted review/signature workflow.
    allowed_for_status = {"identify"} if status in {"reference_only", "candidate"} else {"identify", "edit_offline"}
    if set(operations_data) - allowed_for_status:
        raise ProfileError(f"profile status {status} may only declare {', '.join(sorted(allowed_for_status))}")

    maps_data = data["maps"]
    if not isinstance(maps_data, list) or any(not isinstance(item, dict) for item in maps_data):
        raise ProfileError("maps must be an array of objects")
    map_ids: set[str] = set()
    maps: list[dict[str, Any]] = []
    for index, map_data in enumerate(maps_data):
        map_id = _nonempty_string(map_data.get("id"), f"maps[{index}].id")
        if map_id in map_ids:
            raise ProfileError(f"duplicate map id: {map_id}")
        map_ids.add(map_id)
        # Preserve data for downstream format adapters; validate IDs only here.
        maps.append(dict(map_data))

    return Profile(
        profile_id=profile_id,
        schema_version=1,
        status=status,
        target=target,
        match_fields=match_fields,
        provenance=provenance,
        operations=tuple(operations_data),
        maps=tuple(maps),
        content_sha256=digest,
    )


def load_profile(path: str | Path) -> Profile:
    profile_path = Path(path)
    try:
        size = profile_path.stat().st_size
        if size > MAX_PROFILE_BYTES:
            raise ProfileError(f"profile exceeds {MAX_PROFILE_BYTES} byte limit")
        raw = profile_path.read_bytes()
    except OSError as exc:
        raise ProfileError(f"cannot read profile: {exc}") from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProfileError(f"profile is not valid UTF-8 JSON: {exc}") from exc
    return validate_profile(data)


def _norm(value: str) -> str:
    return value.strip().casefold()


class ProfileRegistry:
    def __init__(self, profiles: Iterable[Profile] = ()) -> None:
        self._profiles: dict[str, Profile] = {}
        for profile in profiles:
            if profile.profile_id in self._profiles:
                raise ProfileError(f"duplicate profile_id: {profile.profile_id}")
            self._profiles[profile.profile_id] = profile

    @classmethod
    def from_directory(cls, directory: str | Path) -> "ProfileRegistry":
        root = Path(directory).resolve()
        if not root.is_dir():
            raise ProfileError("profile registry path must be a directory")
        profiles: list[Profile] = []
        for path in sorted(root.glob("*.json")):
            # Resolve symlinks and refuse profiles outside the registry root.
            resolved = path.resolve()
            if not resolved.is_relative_to(root):
                raise ProfileError(f"profile path escapes registry directory: {path.name}")
            profiles.append(load_profile(resolved))
        return cls(profiles)

    def list_profiles(self) -> tuple[Profile, ...]:
        return tuple(self._profiles[key] for key in sorted(self._profiles))

    def resolve(self, observed: dict[str, Any]) -> Resolution:
        if not isinstance(observed, dict):
            raise TypeError("observed identity must be a dictionary")
        if set(observed) - IDENTITY_FIELDS - MATCH_FIELDS:
            raise ValueError("observed identity contains unsupported fields")
        for key, value in observed.items():
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"observed.{key} must be a non-empty string when provided")

        exact: list[Profile] = []
        unresolved: list[Profile] = []
        mismatch_evidence: list[str] = []
        missing_union: set[str] = set()
        for profile in self.list_profiles():
            expected = {**profile.target, **profile.match_fields}
            missing = [key for key in expected if key not in observed]
            mismatches = [
                key for key in expected
                if key in observed and _norm(str(observed[key])) != _norm(expected[key])
            ]
            if mismatches:
                mismatch_evidence.extend(f"{profile.profile_id}: {key} mismatch" for key in mismatches)
            elif missing:
                unresolved.append(profile)
                missing_union.update(missing)
            else:
                exact.append(profile)

        if len(exact) == 1 and not unresolved:
            match = exact[0]
            return Resolution(
                status="exact", profile=match, candidates=(match.profile_id,),
                missing_fields=(), evidence=tuple(f"exact {key} match" for key in sorted({**match.target, **match.match_fields})),
            )
        if exact or len(unresolved) > 1:
            possible = exact + unresolved
            reason = (
                "multiple profiles match all supplied identity fields"
                if len(exact) > 1 else
                "an incomplete profile could also match; additional identity fields are required"
            )
            return Resolution(
                status="ambiguous", profile=None,
                candidates=tuple(profile.profile_id for profile in possible),
                missing_fields=tuple(sorted(missing_union)), evidence=(reason,),
            )
        return Resolution(
            status="unknown", profile=None,
            candidates=tuple(profile.profile_id for profile in unresolved),
            missing_fields=tuple(sorted(missing_union)),
            evidence=tuple(mismatch_evidence) or ("no exact profile match",),
        )


def sha256_bytes(content: bytes) -> str:
    """Utility for profile packagers/tests; it does not establish source rights."""
    return hashlib.sha256(content).hexdigest()
