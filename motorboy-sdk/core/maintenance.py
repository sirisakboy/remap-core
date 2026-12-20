"""Explicitly gated diagnostic maintenance operations, separate from MotorBoyECU."""
from __future__ import annotations

from .ecu import MotorBoyError, Obd2ProtocolError, _positive_service


class OperationNotConfirmedError(MotorBoyError):
    """Caller did not explicitly confirm a state-changing diagnostic operation."""


class DtcMaintenance:
    """Mode 04 DTC clearing; not exposed by the primary MotorBoyECU facade."""

    def __init__(self, transport) -> None:
        self.transport = transport

    def clear_dtc(self, *, confirmed: bool = False) -> bool:
        if confirmed is not True:
            raise OperationNotConfirmedError("clearing DTCs requires confirmed=True")
        sender = getattr(self.transport, "request_obd", None)
        if sender is None:
            raise MotorBoyError("maintenance transport must implement request_obd(command)")
        response = sender("04")
        if response is None:
            raise Obd2ProtocolError("no response to Mode 04 clear-DTC request")
        _positive_service(response, 0x44)
        return True
