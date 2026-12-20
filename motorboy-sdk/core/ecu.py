"""Read-only generic OBD-II facade with decoded values and typed failures."""
from __future__ import annotations

import re
import time
from typing import Callable


class MotorBoyError(Exception):
    """Base error for the MotorBoy ECU facade."""


class Obd2ProtocolError(MotorBoyError):
    """Malformed, negative, incomplete, or unexpected OBD response."""


class UnsupportedPidError(Obd2ProtocolError):
    """Requested PID is not implemented by this facade."""


def _response_bytes(response: str | bytes) -> bytes:
    if isinstance(response, bytes):
        try:
            text = response.decode("ascii")
        except UnicodeDecodeError as exc:
            raise Obd2ProtocolError("OBD response is not ASCII") from exc
    elif isinstance(response, str):
        text = response
    else:
        raise TypeError("transport response must be str or bytes")
    text = re.sub(r"(?i)SEARCHING\.\.\.", " ", text)
    text = text.replace(">", " ").replace("\r", " ").replace("\n", " ")
    tokens = text.split()
    if not tokens:
        raise Obd2ProtocolError("empty OBD response")
    if any(token.upper() in {"NO", "DATA", "UNABLE", "ERROR", "STOPPED"} for token in tokens):
        raise Obd2ProtocolError(f"ELM returned an error response: {' '.join(tokens)}")
    compact = "".join(tokens)
    if not re.fullmatch(r"[0-9A-Fa-f]+", compact) or len(compact) % 2:
        raise Obd2ProtocolError("OBD response contains malformed hex or unsupported CAN headers")
    return bytes.fromhex(compact)


def _positive_service(response: str | bytes, service: int) -> bytes:
    data = _response_bytes(response)
    if data[0] == 0x7F:
        if len(data) < 3:
            raise Obd2ProtocolError("truncated negative OBD response")
        raise Obd2ProtocolError(f"negative response to service 0x{data[1]:02X}, NRC 0x{data[2]:02X}")
    if data[0] != service:
        raise Obd2ProtocolError(f"expected response service 0x{service:02X}, got 0x{data[0]:02X}")
    return data[1:]


_PID_INFO = {
    0x05: ("eot", "temperature_c", 1),
    0x0B: ("map", "kpa", 1),
    0x0C: ("rpm", "rpm", 2),
    0x11: ("tp", "percent", 1),
    0x42: ("batt", "volts", 2),
}


def decode_pid(response: str | bytes, pid: int) -> float:
    if isinstance(pid, bool) or not isinstance(pid, int) or pid not in _PID_INFO:
        raise UnsupportedPidError(f"Mode 01 PID {pid!r} is not supported")
    name, _unit, width = _PID_INFO[pid]
    data = _positive_service(response, 0x41)
    if len(data) != width + 1 or data[0] != pid:
        raise Obd2ProtocolError(f"expected PID 0x{pid:02X} with {width} data byte(s)")
    raw = data[1:]
    a = raw[0]
    if pid == 0x05:
        return float(a - 40)
    if pid == 0x0B:
        return float(a)
    if pid == 0x0C:
        return ((raw[0] << 8) | raw[1]) / 4.0
    if pid == 0x11:
        return a * 100.0 / 255.0
    if pid == 0x42:
        return ((raw[0] << 8) | raw[1]) / 1000.0
    raise UnsupportedPidError(f"PID 0x{pid:02X} has no decoder")


def _format_dtc(first: int, second: int) -> str:
    system = "PCBU"[(first >> 6) & 0x03]
    digit1 = (first >> 4) & 0x03
    return f"{system}{digit1}{first & 0x0F:X}{second >> 4:X}{second & 0x0F:X}"


def decode_dtc(response: str | bytes) -> list[str]:
    payload = _positive_service(response, 0x43)
    if len(payload) % 2:
        raise Obd2ProtocolError("Mode 03 response has an incomplete DTC pair")
    result = []
    for index in range(0, len(payload), 2):
        first, second = payload[index:index + 2]
        if first or second:
            result.append(_format_dtc(first, second))
    return result


class MotorBoyECU:
    """Generic Mode 01/03 facade. No clear-DTC, programming, or write methods."""

    PID_REQUESTS = ((0x0C, "010C"), (0x05, "0105"), (0x0B, "010B"),
                    (0x11, "0111"), (0x42, "0142"))

    def __init__(
        self,
        transport,
        *,
        min_interval: float = 0.18,
        cache_seconds: float = 0.8,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if min_interval < 0 or cache_seconds < 0:
            raise ValueError("request timing values must be non-negative")
        self.transport = transport
        self.min_interval = float(min_interval)
        self.cache_seconds = float(cache_seconds)
        self._clock = clock
        self._sleep = sleep
        self._last_req: float | None = None
        self._cache: dict[str, tuple[object, float]] = {}

    def _send(self, request: str):
        sender = getattr(self.transport, "request_obd", None)
        if sender is None:
            sender = getattr(self.transport, "request_pid", None)
        if sender is None:
            raise MotorBoyError("transport must implement request_obd(command) or request_pid(command)")
        return sender(request)

    def _throttled_request(self, request: str):
        now = self._clock()
        cached = self._cache.get(request)
        if cached is not None and now - cached[1] < self.cache_seconds:
            return cached[0]
        if self._last_req is not None:
            wait = self.min_interval - (now - self._last_req)
            if wait > 0:
                self._sleep(wait)
        self._last_req = self._clock()
        value = self._send(request)
        if value is None:
            raise Obd2ProtocolError(f"no response for OBD request {request}")
        self._cache[request] = (value, self._clock())
        return value

    def live_data(self) -> dict[str, float]:
        """Read generic PIDs and return decoded values, not raw ELM text."""
        values: dict[str, float] = {}
        for pid, request in self.PID_REQUESTS:
            response = self._throttled_request(request)
            name = _PID_INFO[pid][0]
            values[name] = decode_pid(response, pid)
        return values

    def read_dtc(self) -> list[str]:
        """Read Mode 03 generic codes as P0xxx/C0xxx/B0xxx/U0xxx identifiers."""
        self._cache.clear()
        response = self._send("03")
        if response is None:
            raise Obd2ProtocolError("no response for OBD request 03")
        return decode_dtc(response)
