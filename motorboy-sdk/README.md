# MotorBoy SDK (prototype, read-oriented)

Repository release version: [`remap-core v4.5`](../docs/remap-core-v4.5.md); the canonical value is maintained in the repository-root [`VERSION`](../VERSION) file and shown by `python motorboy-sdk/motorboy_cli.py version`. Run `python3 tools/versioning.py` to check synchronized tool metadata.

For the deeper, read-only review of the motorcycle BIN/XDF/MT05 evidence repository, its inventory inconsistencies, and unresolved map/offset/checksum validation, see [`MOTORCYCLE_ECU_EVIDENCE_REVIEW_TH.md`](../MOTORCYCLE_ECU_EVIDENCE_REVIEW_TH.md). That data repository is evidence for offline research, not proof that this SDK supports those ECUs.

MotorBoy is currently a small Python prototype, not a verified vehicle-wide OBD-II diagnostic product. `core/ecu.py` now decodes a limited set of generic SAE Mode 01 PIDs and Mode 03 generic DTCs. `transport/elm327_cheap.py` separates ELM AT control from OBD requests, requires a positive `0100` → `41 00` handshake, reports typed transport errors, uses monotonic timing and supports `close()`.

## Sandbox-first JSON CLI

From repository root, Python 3.10+:

```sh
python motorboy-sdk/motorboy_cli.py profile list
python motorboy-sdk/motorboy_cli.py profile show --ecu pcx125-reference
python motorboy-sdk/motorboy_cli.py profile show --ecu pcx160-k1zg
python motorboy-sdk/motorboy_cli.py live --ecu pcx125-reference --fake
python motorboy-sdk/motorboy_cli.py live --ecu pcx160-k1zg --fake
python motorboy-sdk/motorboy_cli.py read-dtc --ecu pcx125-reference --fake
python motorboy-sdk/motorboy_cli.py live --port COMx --ecu pcx160-k1zg
```

Every invocation emits one JSON object to stdout. `profile_loader.py` reads protocol metadata from the existing Honda parameter XML and PCX125 log, records source hashes, and exposes that pair only as `reference_only`; encrypted parameter content means no PID formula or sensor-normal value is supplied. PCX160 K1ZG is shown as `UNKNOWN`. Fake PCX125 outputs are fabricated fixtures with a clear not-the-target warning; fake PCX160 returns UNKNOWN and no values. Both hardware paths fail closed with `port_opened: false`. The CLI deliberately offers no clear, write, or flash subcommands.

Run all no-hardware tests from repository root:

```sh
PYTHONPATH=motorboy-sdk python -m unittest discover -s motorboy-sdk -p 'test_*.py' -v
```

Tests use fakes and profile validation only. They do not import pyserial, open a real COM/Bluetooth device, or validate any vehicle/ECU.

## Try the hardware example (optional)

A physical ELM327 connection requires pyserial and an adapter/ECU that you are authorized to diagnose. The example is not part of tests and must be run explicitly:

```sh
python -m pip install pyserial
PYTHONPATH=motorboy-sdk python motorboy-sdk/example.py
```

The ELM transport only accepts generic hex OBD requests, requires a Mode 01 PID 00 handshake on connect, and returns False with `last_error` if the handshake fails. Close the adapter in a `finally` block.

## Offline XDFKIT-TH map inspection

`map-bin-xdf-code/XDFKIT-TH` is integrated through an optional, read-only process bridge. Example:

```sh
python motorboy-sdk/motorboy_cli.py map inspect --input definition.xdf --xdfkit /trusted/path/to/xdfkit
```

It converts a copied XDF/KP input to canonical JSON in a temporary directory and returns a compact map inventory. It never connects to an ECU or writes an output map. Build and trust XDFKIT-TH separately; this environment lacks Go, so only the fake-process bridge contract is tested. Read [`XDFKIT_SAFE_INTEGRATION.md`](XDFKIT_SAFE_INTEGRATION.md) before using it.

## Python + Node.js CLI core (source-based reference implementation)

Both runtimes expose the same offline JSON decoders. They accept already-captured generic SAE OBD-II responses; they do not open ports or infer bike fitment.

```sh
python motorboy-sdk/motorboy_cli.py obd2 decode-pid --pid 0C --response "41 0C 1A F8"
python motorboy-sdk/motorboy_cli.py obd2 decode-dtc --response "43 01 33 00 00"  # SAE generic, not Honda K-Line
python motorboy-sdk/motorboy_cli.py honda-kline decode-dtc --status current --payload "00 00 00 13 01 00 00 00 00"
python motorboy-sdk/motorboy_cli.py honda-kline explain-dlc --code 21
node motorboy-sdk/node_cli.mjs obd2 decode-pid --pid 0C --response "41 0C 1A F8"
node motorboy-sdk/node_cli.mjs honda-kline decode-dtc --status current --payload "00 00 00 13 01 00 00 00 00"
```

The generic Mode 01/03 decoder is explicitly SAE OBD-II and is not the motorcycle K-Line DTC decoder. For Honda K-Line, `honda-kline decode-dtc` accepts the extracted response-data bytes and emits numeric pairs such as `19-01`, following the offsets used by the raw `eculib/eculib/honda.py:get_faults` implementation (slots at data bytes 3/4, 5/6, 7/8). The input must be the response-data portion after a transport has handled framing/checksum; it is not a full K-Line frame. No vehicle-specific translation is asserted. Python and Node outputs are compared by `test_cli_core_parity.py`; these are offline reference-parity tests, not motorcycle/hardware validation.

Tests:

```sh
PYTHONPATH=motorboy-sdk python -m unittest discover -s motorboy-sdk -p 'test_*.py' -v
node --test motorboy-sdk/test_node_core.mjs
```

## Core contracts for future clients

See [`CORE_CONTRACTS_TH.md`](CORE_CONTRACTS_TH.md) for the draft cross-platform frame transport interface, ECU profile schema, pure byte codecs, and clearly labeled synthetic raw-frame vectors. This adds contracts and tests, not a verified FTDI/Wi-Fi/Bluetooth backend or real ECU support.

## Current support and limits

- Implemented generic Mode 01 decoders: PID 05 coolant temperature, 0B MAP, 0C RPM, 11 throttle position, 42 control-module voltage. Values are decoded with SAE formulas; unsupported or malformed replies raise typed errors.
- Mode 03 returns generic P/C/B/U DTC identifiers. No OEM/Honda translation is inferred by this module.
- `MotorBoyECU` is read-only and has no `clear_dtc` method. Mode 04 is isolated in `core/maintenance.py` and requires explicit `confirmed=True`; clearing faults changes emissions-readiness/diagnostic state.
- No verified motorcycle sensor profile is included. Legacy prototype threshold constants are retained only at `ecu_profiles/unassigned/legacy_motorboy_thresholds_unmapped.json`; they have no established make/model/year/ECU identity, and the loader intentionally rejects them for vehicle analysis. Do not use these values for diagnosis or calibration. A profile requires exact identity fields and independently sourced thresholds before it can be used.
- `protocol/iso9141.py` contains a read-only Honda Keihin K-Line framing prototype with ATSP3/ATAT1/ATST32 setup, a raw-frame transport contract, checksum/length validation, single-table requests, and 180 ms pacing. It is validated only by fake transport; PCX 160 K1ZG-N21 compatibility is unverified, and the current ELM transport does not implement the required raw-frame/wake hooks. See [`PCX160_K1ZG-N21_PILOT_TEST.md`](PCX160_K1ZG-N21_PILOT_TEST.md) for the blocked real-vehicle test record.
- No K-Line/L-Line hardware adapter, CAN, J2534, ECU image write, programming or flashing support is validated or included. The protocol module must not be used to imply write/flash support.
