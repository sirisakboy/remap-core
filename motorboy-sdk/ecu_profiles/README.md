# MotorBoy ECU profile records

The canonical candidate-profile schema is [`remap_sdk/schemas/ecu_profile.schema.json`](../../remap_sdk/schemas/ecu_profile.schema.json); the old `ecu-profile-v1.schema.json` here is only a compatibility `$ref` alias. The sole sample candidate lives at [`remap_sdk/profiles/honda_keihin_64k_candidate.json`](../../remap_sdk/profiles/honda_keihin_64k_candidate.json) and is checked by [`remap_sdk/profile_validator.py`](../../remap_sdk/profile_validator.py).

A valid profile is descriptive metadata only. It does not establish ECU fitment or grant connection, write, erase, or flash capability. Honda part number is filename-only evidence; ECU identity, exact family, protocol, wakeup, live tables and checksum blocks remain unknown or empty. See [`README_ADDITIONS.md`](../../README_ADDITIONS.md).

Existing files under `unassigned/` remain unmapped legacy thresholds, not supported vehicle profiles. Never infer wake-up/checksum values from vehicle name or ROM size alone.
