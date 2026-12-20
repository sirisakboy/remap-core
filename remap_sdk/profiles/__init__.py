"""Conservative ECU profile validation and exact-match resolution."""

from .registry import (
    ProfileError,
    ProfileRegistry,
    Resolution,
    load_profile,
    validate_profile,
)

__all__ = ["ProfileError", "ProfileRegistry", "Resolution", "load_profile", "validate_profile"]
