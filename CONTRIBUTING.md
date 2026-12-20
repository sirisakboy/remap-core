# Contribution and profile-data rules

This repository contains legacy applications, third-party code, ECU logs and firmware/map data. Presence in the repository is not proof of support, permission to redistribute, or suitability for use with a vehicle.

## Before adding or promoting files

1. Add source/upstream URL, pinned revision or acquisition context, author where known, license evidence, SHA-256, and any applicable redistribution conditions.
2. Keep profile status conservative: `reference_only` (default), `candidate`, `offline_format_verified`, `read_only_verified`, or `write_verified`. A format parse alone can only support `offline_format_verified`.
3. Never claim ECU compatibility from make/model alone. Include exact module, part number and available HW/SW/calibration identifiers plus evidence and known limitations.
4. Do not include customer-identifiable logs, credentials, secrets, immobilizer material, or vehicle images unless there is a clear need and documented authorization. Do not add bypass or disable data.
5. Firmware images, executables, installers, drivers and vehicle-specific data are excluded from release artifacts until provenance, license, privacy, integrity and safety review is complete.
6. Do not add write/erase/flash operations to default client paths. Transport transmit permissions must default to disabled and be enforced outside the UI.
7. Tests must use synthetic or rights-cleared fixtures and fake/virtual transports by default. Hardware tests are opt-in, documented separately, and never represented as sandbox/CI tests.

## Rebuild the file inventory

From the repository root:

```sh
python tools/catalog_repo.py
python -m unittest discover -s tools -p 'test_*.py' -v
```

The generator writes `FILE_CATALOG.csv` and `FILE_CATALOG.json` from Git's tracked plus non-ignored untracked file list. It hashes file bytes but does not inspect binary contents. `license_evidence` records only the nearest conventional LICENSE/COPYING/NOTICE path; `evidence_found_unverified` does **not** establish that the file is covered by that license. All entries default to `reference_only`; the distribution flag is a conservative triage hint, not a legal conclusion.
