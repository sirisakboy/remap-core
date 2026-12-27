# remap-core v4.5

- **Release label:** `remap-core v4.5`
- **Locked version value:** `4.5.005` (stored in the repository-root `VERSION` file)
- **Edition:** `2026-12` (UTC year-month; authoritative value in repository-root `EDITION`)
- **Update rule:** keep `4.5` fixed and increment only the three-digit patch: `4.5.004` → `4.5.005` → … → `4.5.999`.
- **Manifest projection:** ecosystems requiring strict SemVer use `4.5.3` for locked release `4.5.003`, `4.5.4` for `4.5.004`, `4.5.5` for `4.5.005`, and so on. Tool-facing release labels remain the exact zero-padded value from `VERSION`.
- **Scope:** first-party tools maintained in this repository. Vendored libraries and embedded upstream runtimes retain their upstream versions.

`VERSION` is the single source of truth for the release number; `EDITION` is the single source of truth for its latest passing-test year-month. Version commands and tool metadata report both fields. `python3 tools/versioning.py` validates the supported package manifests and the edition format. The first-party tool surfaces read/report those same locks:

- `python3 motorboy-sdk/motorboy_cli.py version`
- `python3 -m remap_sdk version`
- `node motorboy-sdk/node_cli.mjs version`
- `python3 tools/catalog_repo.py --version`
- `make -C map-bin-xdf-code/XDFKIT-TH version` and `xdfkit version` (after building)
- BLE scan sidecar JSON-RPC method `remap.version`
- TunerPro ALS desktop title and XDFKIT-TH desktop version metadata

Cargo and npm package manifests use the semver projection `4.5.5` because those ecosystems reject a zero-padded numeric patch component; their user-facing product version still reports `4.5.005`. Vendored Wails runtime and third-party dependencies keep their upstream versions. A version label does not itself create a Git tag, GitHub Release, or guarantee a frozen source tree; publish those separately when explicitly approved.

## Update-and-test rule

Whenever a first-party tool is changed: run its relevant tests; run the shared Python/Node suites and `python3 tools/versioning.py`; set `EDITION` to the current UTC `YYYY-MM` (exposed in metadata as `edition`) **only after every available required test succeeds**; increment the zero-padded patch (`4.5.NNN`) and sync the package SemVer projections; then rerun the consistency check and affected tests. If a required test fails or the toolchain is unavailable, do not mark the tool update as fully verified or advance the release stamp. Record unavailable checks as skipped/blocked instead of treating them as passing.
