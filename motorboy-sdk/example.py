"""Hardware example only; does not auto-connect when imported."""
from pathlib import Path

from core.ecu import MotorBoyECU
from core.sensor_doctor import load_sensor_profile
from transport.elm327_cheap import CheapELM327


def main() -> None:
    adapter = CheapELM327(port="/dev/rfcomm0")
    if not adapter.connect():
        raise RuntimeError(f"ELM327 handshake failed: {adapter.last_error}")
    profile_path = Path(__file__).parent / "ecu_profiles" / "unassigned" / "legacy_motorboy_thresholds_unmapped.json"
    profile = load_sensor_profile(profile_path)
    ecu = MotorBoyECU(adapter)
    try:
        print("Sensor profile:", profile["profile_id"], profile["verification_status"])
        print("Generic DTC:", ecu.read_dtc())
        print("Decoded live data:", ecu.live_data())
        print("SensorDoctor requires paired readings for the selected model profile; no diagnosis is inferred here.")
    finally:
        adapter.close()


if __name__ == "__main__":
    main()
