"""Deterministic, offline ECU map-definition packages (no firmware images)."""

from .package import PackageError, build_package, verify_package

__all__ = ["PackageError", "build_package", "verify_package"]
