# แผนสกัดโค้ดเดิมเพื่อเริ่มทำงานใน Sandbox

**ทบทวน:** 20 ธันวาคม 2026 (UTC)  
**เป้าหมาย:** เลือกโค้ดที่มีหลักฐานความครบ/มี tests ใน repository มาเป็นฐาน โดยไม่ยกทั้ง repo มาปน ไม่สร้าง universal support จากตัวอย่าง และไม่พึ่ง ECU/adapter จริงในช่วงเริ่มต้น.

## สถานะการลงมือทำ (เฟสแรกเริ่มแล้ว)

**M0 inventory automation — ทำส่วน automation และ contribution gate แล้ว:** เพิ่ม `tools/catalog_repo.py` (stdlib-only; Git file list; SHA-256 streaming; CSV+JSON stable sort), `FILE_CATALOG.csv`, `FILE_CATALOG.json`, `tools/test_catalog_repo.py` และ `CONTRIBUTING.md`. Inventory รอบเริ่ม M0 นับ 1,207 source/data files (ไม่นับไฟล์ catalog ที่สร้างเอง), พบ 340 รายการไม่มี conventional license evidence ใกล้เคียง และ 383 รายการถูก flag `exclude_until_reviewed`. หลังเพิ่ม OBD decoder และ profile registry catalog refresh ล่าสุดเป็น 1,217 รายการ; 350 ไม่มี license evidence ใกล้เคียง และ 383 ถูก flag exclude. ค่าดังกล่าวเป็น triage เท่านั้น ไม่ใช่ผลตรวจสิทธิ์หรือ legal conclusion. Unit tests ของตัว generator **4/4 ผ่าน**; run สร้าง catalog ซ้ำและ `git diff --check` ผ่าน. รอบตรวจซ้ำล่าสุดตรวจ 1,217 path กับไฟล์ปัจจุบันแล้ว size/hash mismatch = 0.

**ยังไม่ครบ M0:** ต้องตรวจ manual ของ 350 unknown-license items และ exceptional licensing; ต้องทำ file owner/source/revision metadata ที่ยังหาอัตโนมัติไม่ได้; ยังไม่มี CI workflow ใน repository.

**ข้ามไว้ก่อน/ต้องวนกลับ:** M1 Go/XDFKIT integration และ M3 XDF adapter integration ยัง blocked เพราะไม่มี Go 1.26.4 ใน sandbox; Go tests ไม่ได้รัน. Hardware ELM/K-Line/L-Line/CAN acceptance และ .NET/C++/Rust builds ก็ยังไม่ทำ. ตามแผนควรเพิ่ม CI matrix/ติดตั้ง toolchain ที่ตรงเวอร์ชัน แล้วกลับมารัน Go/XDFKIT ก่อนเชื่อม parser จริง; ห้ามถือว่า decoder/profile registry ใหม่นี้ทดแทน XDF engine.

**ไฟล์ที่เพิ่ม:** `CONTRIBUTING.md`, `tools/catalog_repo.py`, `tools/test_catalog_repo.py`, `FILE_CATALOG.csv`, `FILE_CATALOG.json`. Rebuild: `python tools/catalog_repo.py`; test: `python -m unittest discover -s tools -p 'test_*.py' -v`.

**เริ่ม Phase 2 (OBD-II read-only extraction) แล้ว — decoder foundation ผ่าน tests:** เพิ่ม `remap_sdk/obd2/` เป็น pure parser/decoder โดยไม่ import serial/hardware: parse ELM headerless hex, supported-PID bitmap, generic Mode 01 PID 05/0B/0C/11/42 และ Mode 03 DTC. ออก error เมื่อข้อมูลผิด/ไม่ครบ/ไม่รองรับ; ไม่มี Mode 04, write, security หรือ flash. เพิ่ม 8 synthetic unit tests; **8/8 ผ่าน**. ทดสอบเดิม CAN/IP เพิ่มอีก **6/6 ผ่าน** และ inventory tests **4/4 ผ่าน**. รวมในรอบนี้ 18 tests ผ่าน (12 unittest: inventory 4 + decoder 8; 6 pytest: virtual CAN/IP localhost), hardware tests 0. `python -m compileall -q remap_sdk tools` ผ่าน.

**ขอบเขตที่ยังไม่เสร็จใน Phase 2:** ไม่ได้ทำ ELM serial transport/session, reconnect/timing, Mode 09, DTC translation, supported PID request orchestration หรือ adapter/vehicle verification. โมดูล decoder ยอมรับ response แบบ headerless เท่านั้น; CAN header/ISO-TP ต้องถูกแยกจาก layer อื่น. ต้นแบบ `motorboy-sdk` ไม่ได้ถูกยกมาเป็น runtime เพราะมี false-success/exception handling และ raw PID concerns ตาม review.

**เริ่ม M4 (profile registry + definition packaging) และ CLI prototype แบบ offline แล้ว:** เพิ่ม `remap_sdk/profiles/registry.py`, schema, 13 tests; resolver ทำ strict validation, exact ECU part/target matching, unknown/ambiguous conservative resolution. เพิ่ม `remap_sdk/map_package/` สร้าง/ตรวจ deterministic `.remappack` ของ definitions เท่านั้น พร้อม hashes/path/size checks; ปฏิเสธ BIN/ROM/HEX/executables และ verify โดยไม่ extract. เพิ่ม `python -m remap_sdk` CLI: `package create|verify`, `profile validate|list|resolve`, `obd pid|supported|dtc`; output JSON และ exit codes สำหรับ profile match. CLI มี subprocess tests 4/4 ผ่าน. Profile v1 ปฏิเสธ verified-read/write statuses; package status ถูกตรึง candidate; ไม่มี hardware/write/flash/security. Tests รอบนี้ 45 ผ่าน (catalog 4 + OBD 8 + profile 13 + package 10 + CLI 4 + CAN/IP 6), hardware 0. Hash เป็น integrity consistency ไม่ใช่ signature/trust/license/ECU-fit evidence; package ยังไม่ได้ parse semantics ของ XDF/A2L (รอ Go/XDFKIT). คู่มือ CLI: `remap_sdk/README_TH.md`.

## ผลทบทวนรอบนี้: ตัวเลือกที่ควร reuse

| ลำดับ | โค้ดเดิม | หลักฐานใน repo | วิธี reuse | เงื่อนไข/ไม่ควรทำ |
|---|---|---|---|---|
| 1 | `map-bin-xdf-code/XDFKIT-TH/{xdf,kp,a2l,dam,model,canon,lint,mapcsv}` | Go engine 78 source files, 39 Go test files, CLI, schemas, format docs, fixtures และเอกสารกล่าวถึง round-trip corpus. Core แยก package จาก Wails UI ได้ | **เลือกเป็น offline map-definition engine ตัวแรก**; เรียก `api`/packages ที่มีอยู่หรือ CLI เป็น process; ทำ wrapper ภายหลังตาม API contract. ทดสอบ core ใน Go CI ก่อน | ยังไม่ได้รัน Go tests ใน sandbox เพราะไม่มี Go. ห้ามถือว่าการแปลง XDF/KP เท่ากับ BIN/ECU match หรือ checksum/flash support. ปฏิบัติตาม LGPL-3.0-or-later, เก็บ notices/modifications. ห้ามคัด GUI/Wails frontend มาเป็น dependency ของ core |
| 2 | `ecu_tuner_core_pack/transports/ip_socket/` | generic TCP/UDP byte transport พร้อม localhost tests; TX off default | ใช้เป็น **ตัวอย่าง/ฐาน raw byte transport**; คง framing protocol ออกจาก transport และใช้ tests ที่มี | ไม่อ้างว่าเข้ากันได้กับ WiCAN/ELM/อะแดปเตอร์ใดจนมี framing spec; IPv4 implementation ปัจจุบันต้องพิจารณา IPv6; TX เปิดได้เฉพาะ authorized adapter |
| 3 | `ecu_tuner_core_pack/adapters/can_jsonl_sidecar/` + schema | virtual CAN tests, default TX deny, JSONL/stdin-out, `python-can` vendored dependency | ใช้เป็น **sandbox virtual-CAN backend** เพื่อทดสอบ CAN frame lifecycle และ service boundary; รัน subprocess integration tests ต่อจาก unit tests | ไม่ใช่ ISO-TP/KWP/UDS หรือ ECU protocol. ปรับ schema/runtime parity ที่รายงานเดิมพบก่อนเผย API; ไม่มี hardware acceptance. dependency runtime ต้องติดตั้งครบ |
| 4 | `ecu_tuner_core_pack/core_contracts/PORTABILITY_AND_PLUGIN_CONTRACT.md` + CAN/IP schemas | มี versioned API/transport/profile/safety draft | ใช้เป็น design seed; ทำ RFC แคบลงเป็น JSON-RPC API v1, typed errors, capabilities, timeouts, events และ common test vectors | เอกสารเป็น draft; schema และ implementation ยังต้องเทียบกันด้วย shared tests |
| 5 | `map-bin-xdf-code/ECU-ArchID/src/EcuArchId.Core` | มี Core/CLI/GUI แยกกัน, signature/calibration JSON, tests และ corpus labels | ใช้เป็น **offline candidate identifier** หลังผ่าน dotnet CI; ส่งผลพร้อม evidence/confidence ไป UI | ไม่ใช่ ECU identity oracle และห้าม auto-select profile/checksum จาก heuristic; ไม่มี .NET ใน sandbox ปัจจุบัน |
| 6 | `ECU/` และ `ecu_tuner_core_pack/vehicle_profiles/` | มี definitions/logs/XDF candidates พร้อมบาง source notes | ใช้เป็น **reference corpus แบบ read-only** ทำ inventory/hash/provenance/schema lint ก่อน | ไม่มี verified write profile; จำกัดข้อมูลตาม license/privacy; candidate ห้ามติดป้าย verified |
| 7 | `motorboy-sdk/` และ `eculib/` | โค้ดต้นแบบสั้น มี protocol snippets/diagnostic heuristic | สกัดเฉพาะ testable protocol facts ที่มี provenance; เขียนใหม่ใน typed modules พร้อม fake transport; ใช้เป็น behavior reference | **ไม่ reuse class เป็น SDK runtime ตอนนี้**: ELM state/error/decode ไม่ครบ; Honda class ผูก hardware, มี destructive methods และ response handling ที่เปราะบาง |
| 8 | `driver/`, `obd2-code/` binaries, legacy UI/projects | มี driver installers/executables เก่าและหลาย target เก่า | เก็บเป็น archive/reference หาก license/provenance อนุญาต; ทำ manifest และ exclude จาก build/release | ห้ามติดตั้ง/โหลด driver จากแอปใหม่อัตโนมัติ; ไม่เอา binary ที่ไม่จำเป็นเข้า CI/runtime |

### ข้อสรุปการเลือกแกน

ไม่ควรตั้ง “core language” จากความชอบหรือปริมาณไฟล์. สำหรับงาน **BIN/XDF offline** โค้ดที่มีหลักฐานสมบูรณ์สุดคือ XDFKIT-TH engine (Go). สำหรับ **transport contract** ใช้ภาษา-agnostic JSON schema และ sidecars ที่ทำงานได้. การเลือกภาษา service รวมในระยะต่อไปให้รอผล POC: (A) Go wrapper ที่เรียก XDFKIT package โดยตรง, (B) Rust service ที่เรียก Go CLI subprocess, เทียบ build/test complexity, license, performance และ packaging. **ห้าม reimplement XDF parser ใน Rust/Python ระหว่างทดลอง.** ถ้า Go CI ผ่านและ wrapper ทำได้ clean ให้ใช้ Go service เป็นตัวเลือกแรกเพื่อลด IPC hop.

## แผน implementation แบบ Sandbox-first

แผนนี้แบ่งเป็น milestone ที่พัฒนา/test ได้โดยไม่มี ECU หรือ hardware. ทุกข้อเป็นงานวิศวกรรม offline/simulation; ไม่มีคำสั่งส่ง frame ไปยัง ECU จริง.

### M0 — Inventory และ gate ที่ทำได้ทันที (ครึ่งวัน–1 วัน)
1. สร้าง machine-readable catalog จาก tree: path, size, SHA-256, extension/file signature, group, upstream/source, revision, license, status, PII/vehicle-data flag.
2. `reference_only`, `candidate`, `offline_format_verified`, `read_only_verified`, `write_verified` เป็น enum เดียวกลาง; default ของข้อมูลเดิมคือ `reference_only`.
3. ทำ exclusion list สำหรับ `.bin`, `.exe`, `.dll`, `.sys`, `.apk`, installer/logs ที่มี data identifiable; inventory ไม่ย้าย/ลบไฟล์และไม่เปิดเผย content.
4. เพิ่ม `CONTRIBUTING` guidance ว่าการเพิ่ม profile ต้องแนบ source, license, hashes, exact target, test vector และ reviewer.

**DoD:** catalog ทำซ้ำได้ (sort-stable), report บอก unknown provenance/license, working tree ไม่มี generated cache/fixture changes.

### M1 — Re-run tests และทำ CI toolchain (1–2 วัน)
- Python: ใช้ temporary venv/cache (ไม่ commit `.venv`) ลง pytest และ dependency ที่จำเป็น; รัน sidecar/transport tests. รอบตรวจนี้ทำได้แล้ว: **6 passed** ด้วย virtual CAN + localhost; ไม่มี hardware.
- Go: ใช้ CI runner ติดตั้ง Go version ที่ `go.mod` ระบุ (ปัจจุบัน Go 1.26.4); รัน `go test ./...` ใน `map-bin-xdf-code/XDFKIT-TH` และ `go test ./...` ใน `app/` ตาม docs หลัง frontend build ตามข้อกำหนด. Local sandbox ไม่มี Go จึงยังยืนยันไม่ได้.
- Rust/C#/C++/Java: ทำ matrix jobs แยกตาม target, ใช้ upstream documented versions และ lockfiles. ถ้า toolchain ไม่มีใน workspace ให้รายงาน `not run` ไม่ใช่ `pass`.
- เก็บผล CI เป็น artifacts: commit SHA, tool versions, exact command, test count, skipped tests, OS.

**DoD:** PR gate แยก green/blocked; test failure ไม่ถูกกลบด้วย fallback; test hardware labeled opt-in.

### M2 — Offline BIN inspection + XDF read path (2–4 วัน)
1. ใช้ Go `xdf` parser เดิมเพื่ออ่าน XDF เป็น definition; ใช้ XDFKIT canonical model โดยตรง ไม่คัด logic/duplicate parser.
2. เพิ่ม `image` module เล็กแยกจาก SDK: open read-only, file length/hash, offset bounds, extract bytes by definition type/endian, preview values; ไม่มี save/patch ใน milestone นี้.
3. เพิ่ม fixture synthetic ที่สร้างเอง (ไม่ยืม ROM) สำหรับ little/big endian, signed/unsigned, 8/16/32-bit, axis/dimensions, invalid address, short/truncated file.
4. Output เป็น report JSON+CSV: image SHA256, definition id/source/hash/status, map metadata, warnings, extracted raw values; ห้ามกล่าวว่า ECU ตรงจาก map value.
5. Safety: reject integer overflow/negative offset/oversized dimensions; cap file size and memory usage; formula parser allowlist; test malformed XML/entity expansion/huge value and no arbitrary evaluation.

**DoD:** read-only end-to-end testผ่าน synthetic files, input ไม่เปลี่ยน hash, deterministic report, malformed input กลายเป็น typed error.

### M3 — XDFKIT compatibility adapter (3–5 วัน)
- สร้าง thin adapter ที่ map public APIs ของ XDFKIT ไป domain model: `parse_definition`, `list_maps`, `read_map_values`, `validate_definition`, `convert_definition`.
- Adapter เก็บ source parser version + warnings ไม่แปลง unknown fields ทิ้งเงียบ ๆ.
- คง conversion/export ตาม capability ที่ parser รองรับจริง; แสดง loss report สำหรับ features ที่ KP/XDF format ไม่รองรับ.
- เพิ่ม golden tests จาก fixtures ที่ license/redistribution ชัด และ synthetic round-trip tests.
- อย่า import Wails app package หรือ frontend เข้า engine adapter.

**DoD:** read/convert fixtures ผ่าน, unsupported metadata surfaced, parser upgrades ทำให้ golden diff review required.

### M4 — profile registry แบบ evidence-first (3–5 วัน)
- เริ่ม schema read-only: module, exact IDs known/unknown, `match_status`, protocol/transport references, supported operations, map definitions, checksum reference (initially null), source/license/hash, validation status.
- Import XDF candidates ปัจจุบันเป็น `candidate` โดยเก็บ unresolved offset/region mismatch; ห้าม auto match.
- Resolver รอบแรกทำเพียง compare declared metadata กับ user-supplied metadata แล้วคืน `{exact|ambiguous|unknown, evidence[]}`; ไม่มี fuzzy wildcard. ถ้า IDs ไม่ครบ => unknown.
- Registry verify package hash; source notes link locally and no internet calls.

**DoD:** fixture exact/mismatch/unknown tests, deterministic result, ไม่มี profile ใด unlock edit/write capability.

### M5 — Diagnostic simulation, ไม่ต่อรถ (3–7 วัน)
- ทำ **virtual ELM327 protocol harness** จาก test adapter interface; ใช้ canned transcripts สำหรับ `ATZ`, `ATE0`, supported PID bitmap, Mode 01, Mode 03 และ malformed responses.
- แยก AT command parser, OBD request/response, PID decoder เป็น modules; typed `Unsupported`, `NoData`, `Timeout`, `Malformed`, `Disconnected`.
- ทดสอบ supported-PID negotiation; decode ตาม formula จาก standard ที่ตรวจแล้ว; ไม่ decode OEM-specific PID จาก Honda map โดยเดา.
- Mode 04 clear DTC ไม่อยู่ใน default API; simulator tests ต้องพิสูจน์ policy denies destructive command.
- SensorDoctor output เปลี่ยนเป็น advisory, requires applicable profile/data units/source; ไม่สั่งเปลี่ยนอะไหล่.

**DoD:** replay tests ที่มี expected raw/decoded values, malformed behavior, clock injection (monotonic), no hardware API access; claims ระบุ generic OBD2 เท่านั้น.

### M6 — API service/prototype (5–10 วัน)
- JSON-RPC local process API v1, stdio transport ใน CI (หลีกเลี่ยง local network listener), methods: `health`, `formats.list`, `image.inspect`, `definition.validate`, `profile.resolve`, `diagnostics.replay`.
- JSON schema validate inbound/outbound; limits on message/frame/file sizes, request IDs, cancellation/timeout; stdout only protocol JSON; logs to stderr.
- Python + TypeScript clients generated/manual thin wrappers use same golden request corpus.
- Plugin declares backend identity/version/capabilities; simulator and offline parser are plugins; hardware backend remains absent.

**DoD:** subprocess contract tests, schema tests, malformed-input and resource-limit tests, no network/hardware side effects. API ไม่มี `flash`, `write`, `erase`, `security` operation.

### M7 — Map edits/export (ทำได้หลัง M0–M6 และ independent review)
เริ่มด้วย patch proposal แบบ delta และ synthetic image เท่านั้น. กำหนด allowed edits, type/range/axis checks, original immutable, output ใหม่พร้อม changed-ranges/hash/audit report. ห้ามเปิด checksum auto-correction จนได้ ECU-specific known-good vectors จาก rights-cleared sample และ independent oracle. ผลยังเป็น offline candidate, ไม่ใช่ calibration ใช้งานจริง.

### M8 — Hardware readiness (นอก sandbox, ยังไม่ใช่ scope ปัจจุบัน)
ต้องมี adapter/ECU เป้าหมายที่ได้รับอนุญาต, bench supply/current limits, correct electrical K/L-line transceiver หรือ CAN-H/L interface, isolation, test plan, recovery strategy, independent reviewers, service manual/protocol evidence และ safety signoff. Sandbox tests ไม่สามารถแทนขั้นตอนเหล่านี้. การพัฒนา flash tool ต้องเป็น workstream แยกและ capability disabled โดย default.

## แผนใช้งานพื้นที่และคำสั่งทดสอบ

ไม่มีเหตุผลให้ copy dependency/vendor trees ซ้ำ. ทำงานใน directory เดิม และเก็บ temp test packages ภายนอก git. ตัวอย่าง Python ที่ผ่านใน sandbox:

```sh
cd ecu_tuner_core_pack
python -m pip install --target /tmp/remap-test-deps pytest typing_extensions msgpack wrapt
PYTHONPATH="/tmp/remap-test-deps:dependencies/python-can-4.6.1:." \
  python -m pytest -q \
  adapters/can_jsonl_sidecar/test_can_jsonl_sidecar.py \
  transports/ip_socket/test_raw_socket_transport.py
```

ผลในรอบทบทวน: `6 passed in 0.13s`, ทั้งหมด virtual CAN/localhost; ไม่มี interface จริง. ติดตั้งใน `/tmp` เพื่อหลีกเลี่ยง PEP 668 และไม่เพิ่ม dependency files เข้า repository. Go command ที่ต้องรันบน CI:

```sh
cd map-bin-xdf-code/XDFKIT-TH && go test ./...
cd map-bin-xdf-code/XDFKIT-TH/app && go test ./...
```

คำสั่ง Go ยัง **not run** ใน sandbox นี้เพราะ executable Go ไม่มี. ไม่ติดตั้ง toolchain โดยสุ่ม/ไม่เปลี่ยน `go.mod` (ต้อง match `go 1.26.4`).

## ความเสี่ยงที่ทบทวนเพิ่ม

1. **XDFKIT เป็นส่วนที่ครบที่สุดสำหรับ definition conversion แต่ไม่ใช่ BIN writer/ECU flasher.** Readme ระบุข้อจำกัดจริงของ XDF/KP/A2L/DAMOS และ transformations ที่สูญหาย; adapter ต้องส่ง warnings/loss report ต่อ.
2. **CAN dependencies ไม่อาจถือว่าครบเพียงเพราะ source tree อยู่ใน repo.** Runtime ต้องใช้ `typing_extensions`, `msgpack`, `wrapt` ใน environment นี้; CI ต้อง pin/install dependency และทดสอบจาก clean environment.
3. **Python tests ผ่านเมื่อเติม dependency** แต่มีเพียง 6 hardware-free tests; ไม่ครอบคลุม process shutdown/error recovery, JSON Schema parity, timing/rate limits หรือ actual hardware.
4. **`motorboy-sdk` ไม่ควรเป็นจุดเริ่มของ supported SDK.** ให้ทำ simulator และ OBD parse ใหม่แบบ typed; reuse ได้เพียง concept/labels ที่มี provenance.
5. **Honda K-Line `eculib` ไม่ควรต่อรถใน sandbox/release.** แยก command protocol, fake transport, remove write/erase from read-only façade, and validate test cases first.
6. **Sandbox limitation เป็น planning input, ไม่ใช่เหตุผลลด test quality.** Python/CAN/IP test local; Go and hardware tasks CI/bench; .NET/Rust/C++/Ghidra target-specific CI; status remains `not run` until evidence exists.
7. **Automatic file generation must be bounded.** Candidate discovery/map packaging can be automated with logs and human review; generating valid tune values/checksum is not justified by available data. Use signed package/hash and no auto flashing.

## 30-day sequencing suggestion

- **Week 1:** inventory, license/provenance and CI; run Python tests; configure Go CI and run XDFKIT suites.
- **Week 2:** offline BIN inspector using XDFKIT definitions; synthetic fixtures and parser security/resource limits.
- **Week 3:** profile schema + resolver + map validation/packaging; import candidates as candidate only.
- **Week 4:** JSON-RPC stdio service + virtual OBD replay; docs/support matrix and audit review. Decide whether the work meets readiness before adding any write/flash capability.

**Exit target after 30 days:** demonstrable offline inspect/validate/compare and read-only diagnostic replay SDK, reproducible CI, profile provenance/status, no hardware writes. Not a production ECU tuner and not proof of vehicle compatibility.
