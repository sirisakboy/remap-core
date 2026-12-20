# Safe XDFKIT-TH integration boundary

## Purpose

MotorBoy can request **offline inspection only** of a TunerPro XDF or WinOLS KP definition through `xdfkit_bridge.py`. The adapter invokes a trusted XDFKIT-TH CLI in a temporary working directory and asks only for conversion to canonical JSON on stdout:

```text
xdfkit -f json <temporary-copy.xdf-or-kp> -
```

The bridge accepts no image, merge, fix, lint, flash, ECU, or output-file arguments. It returns a compact map inventory, labels the operation read-only, and does not connect to an ECU. The original input is copied, never passed as an output target, and never modified by the bridge.

CLI example:

```sh
python motorboy-sdk/motorboy_cli.py map inspect \
  --input path/to/definition.xdf --xdfkit /trusted/path/to/xdfkit
```

Alternatively set `XDFKIT_BIN` to a trusted local binary. `map inspect` errors are also JSON. Supported source suffixes are `.xdf` and `.kp`; XDFKIT may reject proprietary/non-XML XDF variants.

## What “sandbox-first” means here

- Fixed argument vector; `shell=False`; no user-supplied XDFKIT subcommand or flags.
- Input copied into an automatically removed temporary directory; working directory is that directory.
- stdin closed; execution has a timeout; source size and emitted JSON size are checked; only XDFKIT canonical schema `xdfkit-model/1` is accepted.
- No output files are requested. No `--force`, `fix`, `merge`, `lint`, or write operations are exposed by MotorBoy.
- The bridge is a **process/workspace isolation measure, not an OS security sandbox**. XDFKIT is executable code with the privileges of the current user. Use only a trusted local build; for genuinely hostile files, run it in an OS/container sandbox with restricted filesystem/network access.
- Conversion success is parser evidence only. It does not validate ECU match, address origin, scaling, checksum, table semantics, or safe tuning.

## Project and license boundary

The in-tree XDFKIT-TH source identifies itself as LGPL-3.0-or-later and includes its upstream/third-party notices. MotorBoy does not copy or link the Go implementation; it communicates with a separately built CLI process. Keep XDFKIT's license/attribution with that tool and review its notices before distributing any combined product.

## Validation status

The environment used for this change has no Go compiler, so XDFKIT-TH was not built and no real XDF/KP file was parsed through its executable. Bridge tests use a disposable fake executable to validate the process contract, JSON schema gate, and input preservation only. The repository's Honda XML parameter file is encrypted in its main node, and the available PCX125 log is not a PCX160/K1ZG definition; this adapter must not be used to infer a PCX160 profile.
