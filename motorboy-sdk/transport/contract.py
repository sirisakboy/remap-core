"""Compatibility exports for the canonical transport interface.

New consumers should import from ``transport.interface``. No hardware backend is
provided by either module.
"""
from dataclasses import dataclass

from transport.interface import ECUTransport, FrameError, KLineWakeConfig, TransportError

FrameTransport = ECUTransport


class TransportClosed(TransportError):
    """Operation requested while an adapter is closed."""
