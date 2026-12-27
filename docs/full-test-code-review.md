# Full Test and Code Review Report

**Review scope:** Current `arena/25affeee-remap-core` working tree, with emphasis on `motorboy-sdk/`, CLI, protocol parsing, XDF inspection bridge, profile handling, and the Honda reference lookup added from the PDF research. This is a static/code-and-fixture review; no real ECU, adapter, or vehicle was connected.

## Outcome

- The software remains explicitly **read-oriented/prototype**. Generic SAE OBD-II and Honda K-Line numeric codes are kept separate, target compatibility is not inferred from another model, and the CLI does not expose flashing or calibration writes.
- Found and fixed two protocol/session correctness issues during review:
  1. The ELM327 `0100` handshake accepted a bare `41 00` without the required four-byte supported-PID bitmap. It now requires that bitmap and rejects the short response; baud-rate and timing inputs also reject booleans, non-integers, NaN, infinity, and invalid ranges.
  2. A failed second Honda K-Line initialization could leave the previous session marked initialized. Reinitialization now invalidates session state before attempting adapter/wake/link setup.
- Strengthened sensor-profile validation so nonsensical threshold relationships/ranges are rejected rather than used to emit advisories.
- Added offline `honda-kline explain-dlc --code N` lookup for the numeric Honda DLC/MIL reference values extracted from `honda-dlc-codes-2_compress.pdf`. Every response carries source and applicability caveats; unknown codes return no guessed meaning.

## Test and validation results

Executed from the repository root:

```sh
PYTHONPATH=motorboy-sdk python3 -m unittest discover -s motorboy-sdk -p 'test_*.py' -v
node --test motorboy-sdk/test_node_core.mjs
python3 -m compileall -q motorboy-sdk
git diff --check
```

Results: **54 Python tests passed**, **4 Node tests passed**, Python bytecode compilation passed, and `git diff --check` passed. The Python suite includes fake-serial handshake/failure/cleanup checks, reinitialization invalidation, profile validation, JSON CLI behavior, SAE decoding, Honda reference lookup, offline map bridge behavior, and protocol validation. None of these prove physical compatibility.

CLI smoke check:

```sh
python3 motorboy-sdk/motorboy_cli.py honda-kline explain-dlc --code 21
```

Returns JSON with a reference-only sensor-circuit meaning, marked `not_established_for_target_vehicle`; the source labels the code California-only. Code 42 returns `match: false` and no interpretation.

## Review notes / residual risks

1. **No hardware validation:** All ECU/ELM and Honda K-Line tests use fakes or offline response bytes. PCX160 K1ZG remains `UNKNOWN`; do not connect this prototype as evidence of compatibility.
2. **Honda code reference:** The DLC/MIL list is a secondary extracted PDF with model coverage/label uncertainty. Confirm code meaning and prescribed tests using the exact vehicle's Honda service manual. The CLI output is not a repair recommendation.
3. **K-Line framing:** The protocol framing/checksum implementation is based on repository examples and has fixture coverage only. It does not implement the transport's raw-frame/wake hooks in the current ELM driver; the CLI does not offer live Honda K-Line operations.
4. **XDFKIT subprocess:** The bridge is read-only at the project interface and copies inputs into a temporary directory, but it is not an OS sandbox. Only run a trusted local executable. Model parsing does not establish ECU compatibility, checksums, safe calibration, or write support.
5. **Evidence quality:** Extracted motorcycle tables and maps can be misaligned, corrupted, or model-specific. No recovered XDF passwords, BIN definitions, or guessed map values are added to the CLI lookup. Validate source pages and exact ECU identity before any engineering use.
6. **Repository hygiene/security:** Earlier inspection found credential-related/XDF-protected filenames tracked by Git in the repository. This review did not print or copy secret values. Before publishing, separately assess whether those existing assets and their history are appropriate for the intended audience; deleting a working-tree copy alone does not remove Git history. The Drive trading-account PDF credential exposure is unrelated to this code review and still warrants password rotation.
7. **Coverage limits:** No configured project-wide linter/type checker or CI workflow was found in the inspected SDK paths. Tests and compile checks are not a security audit or a substitute for independent vehicle validation.

## Latest tool-version synchronization (2026-12 UTC)

The repository lock is now `remap-core v4.5.005`; `EDITION = 2026-12`. First-party CLI/UI version surfaces and supported package manifests were synchronized. SemVer-only Cargo/npm manifests use the numeric projection `4.5.5` while their product-facing surfaces read the zero-padded root lock. After synchronization, the shared checks passed: **73 MotorBoy Python tests, 41 Remap SDK Python tests, 14 repository-tool Python tests, and 5 Node tests**. The offline checksum utility has 6 passing tests (included in the tools suite); the MotorBoy Core SDK contract/vector suites add 18 passing tests total. XDFKIT frontend production build emits the standalone `flash.html` review screen. `python3 tools/versioning.py`, CLI version smoke checks, JSON manifest parsing, and `git diff --check` also passed. Go and Rust native builds/tests were not run because those toolchains are unavailable in this sandbox; do not describe those components as build-verified.

For future tool changes, follow the test/stamp/increment policy in [`remap-core-v4.5.md`](remap-core-v4.5.md): advance the three-digit patch and `EDITION` only after the required tests pass; if a required toolchain is unavailable, record that verification as blocked.

## Follow-up dependency-security check in the next sandbox session

- GitHub's Dependabot alerts endpoint returned `403 Resource not accessible by integration`; the endpoint requested `vulnerability_alerts:read`. The three previously reported open alerts remain unidentified/unresolved from this workspace. No speculative dependency upgrade was made.
- `npm audit` for `map-bin-xdf-code/XDFKIT-TH/app/frontend` reported 0 known vulnerabilities across 125 dependencies.
- `pip-audit` against the constraints in `ecu_tuner_core_pack/dependencies/ble-serial-3.0.0/requirements.txt` reported no known vulnerabilities for the resolved environment. This is not an exact lockfile audit and does not cover Go/Rust.
- Go/Rust toolchains and `govulncheck`/`cargo-audit` were absent; Go and Cargo dependency manifests/locks remain unaudited here.
- Handoff and owner actions are documented in [`handoff-sandbox-limitations-th.md`](handoff-sandbox-limitations-th.md).

## Files changed in this review pass

- `motorboy-sdk/transport/elm327_cheap.py` — stricter serial parameters and complete positive handshake validation.
- `motorboy-sdk/protocol/iso9141.py` — invalidate old link state before reinitialization.
- `motorboy-sdk/core/sensor_doctor.py` — reject inconsistent/impossible profile thresholds.
- `motorboy-sdk/core/honda_reference.py` and `motorboy-sdk/motorboy_cli.py` — offline, explicitly caveated DLC/MIL lookup.
- `motorboy-sdk/test_elm327_transport.py`, `motorboy-sdk/test_iso9141.py`, `motorboy-sdk/test_fake_transport.py`, `motorboy-sdk/test_honda_reference.py`, `motorboy-sdk/test_cli.py` — regression and CLI tests.
- `motorboy-sdk/README.md` — usage example for the lookup.
