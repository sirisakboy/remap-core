"""ELM327 serial transport with explicit AT/OBD command boundaries.

No import-time serial port access. Tests can inject a fake ``serial_factory`` and
clock/sleeper. ``connect`` returns False on every failed baud/handshake attempt and
stores the last typed error in ``last_error``.
"""
from __future__ import annotations

import math
import re
import time
from typing import Callable, Optional


class Elm327Error(Exception):
    """Base transport error."""


class Elm327UnavailableError(Elm327Error):
    """Serial module/device could not be opened or used."""


class Elm327TimeoutError(Elm327Error):
    """Adapter produced no response before its configured timeout."""


class Elm327ProtocolError(Elm327Error):
    """ELM returned an error, malformed response, or failed OBD handshake."""


class CheapELM327:
    INIT_COMMANDS = ("ATE0", "ATL0", "ATS0", "ATH0", "ATAT1", "ATST32", "ATSP0")
    _OBD_COMMAND = re.compile(r"^(?:[0-9A-F]{2})+$")

    def __init__(
        self,
        port: str = "/dev/rfcomm0",
        *,
        serial_factory: Optional[Callable[..., object]] = None,
        baud_rates: tuple[int, ...] = (38400, 9600, 115200, 500000),
        timeout: float = 0.3,
        command_interval: float = 0.10,
        reset_delay: float = 0.5,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not isinstance(port, str) or not port:
            raise ValueError("port must be a non-empty string")
        if not baud_rates or any(
            isinstance(rate, bool) or not isinstance(rate, int) or rate <= 0
            for rate in baud_rates
        ):
            raise ValueError("baud_rates must contain positive integers")
        timing_values = (timeout, command_interval, reset_delay)
        if any(not isinstance(value, (int, float)) or isinstance(value, bool)
               or not math.isfinite(value) for value in timing_values):
            raise ValueError("timeouts and delays must be finite numbers")
        if timeout <= 0 or command_interval < 0 or reset_delay < 0:
            raise ValueError("timeouts and delays are out of range")
        self.port = port
        self.baud_rates = baud_rates
        self.timeout = float(timeout)
        self.command_interval = float(command_interval)
        self.reset_delay = float(reset_delay)
        self._serial_factory = serial_factory
        self._clock = clock
        self._sleep = sleep
        self.ser = None
        self.is_clone = True
        self.is_connected = False
        self.baudrate: int | None = None
        self.last_error: Elm327Error | None = None
        self._last_command_at: float | None = None

    def _factory(self) -> Callable[..., object]:
        if self._serial_factory is not None:
            return self._serial_factory
        try:
            import serial  # type: ignore[import-not-found]
        except ImportError as exc:
            raise Elm327UnavailableError("pyserial is required to open a physical ELM327") from exc
        return serial.Serial

    def connect(self) -> bool:
        """Try baud rates and require a positive Mode 01 PID 00 response (41 00)."""
        self.close()
        self.last_error = None
        try:
            factory = self._factory()
        except Elm327Error as exc:
            self.last_error = exc
            return False

        for baud in self.baud_rates:
            try:
                self.ser = factory(self.port, baudrate=baud, timeout=self.timeout)
                self.is_connected = True
                self.baudrate = baud
                self._last_command_at = None
                self.send_at("ATZ")
                if self.reset_delay:
                    self._sleep(self.reset_delay)
                for command in self.INIT_COMMANDS:
                    self.send_at(command)
                response = self.request_obd("0100")
                compact = self._compact_hex(response)
                # 41 00 must be followed by the four-byte supported-PID bitmap.
                # A bare 41 00 is not enough to prove a valid Mode 01 handshake.
                if not compact.startswith("4100") or len(compact) < 12:
                    raise Elm327ProtocolError(
                        "ELM handshake failed: expected 41 00 plus four PID-bitmap bytes"
                    )
                return True
            except Elm327Error as exc:
                self.last_error = exc
                self.close()
            except Exception as exc:
                self.last_error = Elm327UnavailableError(f"serial adapter failure at {baud} baud: {exc}")
                self.close()
        return False

    def close(self) -> None:
        """Close the serial handle; safe to call repeatedly."""
        serial_port, self.ser = self.ser, None
        self.is_connected = False
        self.baudrate = None
        self._last_command_at = None
        if serial_port is not None:
            try:
                serial_port.close()
            except Exception as exc:
                # Cleanup should not hide the handshake/request error that caused it.
                if self.last_error is None:
                    self.last_error = Elm327UnavailableError(f"failed to close serial adapter: {exc}")

    def _ensure_connected(self) -> None:
        if not self.is_connected or self.ser is None:
            raise Elm327UnavailableError("ELM327 is not connected")

    def _pace(self) -> None:
        now = self._clock()
        if self._last_command_at is not None:
            wait = self.command_interval - (now - self._last_command_at)
            if wait > 0:
                self._sleep(wait)
        self._last_command_at = self._clock()

    def _read_response(self) -> str:
        self._ensure_connected()
        try:
            raw = self.ser.read_until(b">")
        except Exception as exc:
            raise Elm327UnavailableError(f"failed reading from ELM327: {exc}") from exc
        if not raw:
            raise Elm327TimeoutError("ELM327 returned no response")
        try:
            text = raw.decode("ascii") if isinstance(raw, bytes) else str(raw)
        except UnicodeDecodeError as exc:
            raise Elm327ProtocolError("ELM327 response is not ASCII") from exc
        text = text.replace(">", " ").replace("\r", " ").replace("\n", " ").strip()
        if not text:
            raise Elm327TimeoutError("ELM327 returned an empty response")
        return text

    def _exchange(self, command: str) -> str:
        self._ensure_connected()
        self._pace()
        try:
            if hasattr(self.ser, "reset_input_buffer"):
                self.ser.reset_input_buffer()
            self.ser.write((command + "\r").encode("ascii"))
        except Exception as exc:
            raise Elm327UnavailableError(f"failed writing to ELM327: {exc}") from exc
        return self._read_response()

    @staticmethod
    def _compact_hex(response: str) -> str:
        text = re.sub(r"(?i)SEARCHING\.\.\.", " ", response).replace(">", " ")
        compact = "".join(text.split()).upper()
        if not compact or len(compact) % 2 or not re.fullmatch(r"[0-9A-F]+", compact):
            raise Elm327ProtocolError("OBD response is empty or malformed hex")
        return compact

    @staticmethod
    def _raise_adapter_error(response: str, command: str) -> None:
        upper = response.upper()
        if any(token in upper for token in ("NO DATA", "UNABLE TO CONNECT", "BUS INIT", "STOPPED", "BUFFER FULL", "?")):
            raise Elm327ProtocolError(f"ELM rejected {command}: {response}")

    def send_at(self, command: str) -> str:
        """Send one adapter-control command; AT commands are never treated as OBD."""
        if not isinstance(command, str) or not re.fullmatch(r"AT[A-Z0-9]+", command.upper()):
            raise ValueError("AT command must begin with AT and contain only letters/digits")
        response = self._exchange(command.upper())
        self._raise_adapter_error(response, command.upper())
        return response

    def request_obd(self, command: str) -> str:
        """Send a hexadecimal OBD request (not an AT command) and return raw text."""
        if not isinstance(command, str):
            raise TypeError("OBD command must be a string")
        normalized = "".join(command.split()).upper()
        if not self._OBD_COMMAND.fullmatch(normalized):
            raise ValueError("OBD command must contain pairs of hexadecimal digits only")
        response = self._exchange(normalized)
        self._raise_adapter_error(response, normalized)
        if "SEARCHING..." in response.upper():
            response = re.sub(r"(?i)SEARCHING\.\.\.", "", response).strip()
        return response

    def request_pid(self, pid: str) -> str:
        """Compatibility alias; accepts an OBD request such as 010C or 03."""
        return self.request_obd(pid)
