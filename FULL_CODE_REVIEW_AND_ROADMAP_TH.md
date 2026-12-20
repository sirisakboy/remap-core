# Deep review และแผนยกระดับ Remap Core

**วันที่ตรวจ:** 20 ธันวาคม 2026 (UTC)  
**ขอบเขต:** ตรวจ tree ทั้ง repository, source code ที่เป็นแกน, เอกสาร review/profile เดิม, test/build entry points และความพร้อมของ tooling ใน sandbox. Repository มี 1,202 ไฟล์ที่ไม่อยู่ใต้ `.git` ณ เวลานับ; ตัวเลขเปลี่ยนได้เมื่อมีการเพิ่มไฟล์.  
**ข้อจำกัด:** เป็น static review กับการรันทดสอบที่ environment อนุญาต ไม่ได้ต่อ ECU/รถ/อะแดปเตอร์จริง ไม่ใช่การรับรองความปลอดภัยทางยานยนต์, compatibility, สิทธิ์แจกจ่าย หรือความถูกต้องของ calibration.

## 1. สรุปผู้บริหาร

สถานะปัจจุบันคือ **คลัง source, reference, log, ECU definitions และ prototype หลายภาษา** ไม่ใช่ SDK/library เดียวที่ build/test/release ได้ และยังไม่ใช่เครื่องมือ remap หรือ flash ที่พร้อมใช้บนรถจริง. จุดแข็งคือมีข้อมูลเฉพาะ ECU จำนวนมาก, มี XDF/BIN tooling ที่ค่อนข้างจริงจังใน XDFKIT-TH, มีเอกสารคัดกรอง adapters/profiles และมีตัวอย่าง K-Line/OBD2/CAN/J2534. จุดอ่อนหลักคือขาดขอบเขต API กลาง, การจับคู่ profile ที่พิสูจน์ได้, test/replay corpus ที่จัดมาตรฐาน, license/provenance รวมศูนย์, และ workflow ปลอดภัยซึ่งแยก offline editing จาก hardware write.

**คำแนะนำหลัก:** อย่ารื้อหรือรวมทุกภาษาเป็นก้อนเดียวทันที. ให้ยึด **Rust หรือ Go เป็น core service เพียงตัวเดียวในอนาคตหลังตัดสินใจจาก POC**, ใช้ JSON-RPC/JSON Schema เป็น API ข้ามภาษา, รักษา XDFKIT-TH เป็นเครื่องมือ offline แยกจนมี adapter contract ที่ชัด, และย้าย legacy data เป็น versioned profiles โดยไม่คัดลอก binary ที่ไม่มีที่มา. เริ่มจาก offline BIN/XDF inspection + read-only OBD diagnostics; ยังไม่เปิด automatic ECU image generation หรือ write/flash.

### Readiness โดยสรุป

| ความสามารถ | หลักฐานใน tree | สถานะที่ควรแสดง |
|---|---|---|
| ข้อมูล ECU/log/translation | `ECU/`, `Macros/` มีหลายกล่องและรุ่น | Reference data; รุ่น/ความหมาย/สิทธิ์ต้องตรวจรายไฟล์ |
| Honda K-Line implementation | `eculib/`, Honda macro และ reference projects | Prototype เฉพาะบริบท; ยังไม่ผ่าน hardware regression |
| Generic OBD-II | `motorboy-sdk/`, `obd2-code/`, `ECU/OBD2` | Prototype; parser/transport/compatibility ยังไม่ครบ |
| CAN, BLE, serial, IP, J2534 | `ecu_tuner_core_pack/` | Adapter/reference บางตัว; ไม่ได้แปลว่ามี protocol/profile ของ ECU |
| BIN/XDF/A2L/DAMOS/KP tooling | `map-bin-xdf-code/XDFKIT-TH`, TunerPro projects, ECU-ArchID | มีเครื่องมือเฉพาะ format; ต้องยืนยัน coverage/license และแยกจาก flash |
| ECU map package resolution | เอกสารและ candidate profiles จำกัด | ยังไม่มี automatic trusted matching |
| Checksum correction | มีตัวอย่างเฉพาะจุด/candidate | ไม่มี checksum profile ที่อนุมัติเป็นสากล |
| Automatic map/ECU image creation | ยังไม่มี end-to-end evidence | ไม่พร้อม; ต้องห้าม auto-write และ auto-flash |

## 2. โครงสร้างปัจจุบัน — สำรวจทุกกลุ่ม

| Path | สิ่งที่พบ | การประเมิน/การดำเนินการ |
|---|---|---|
| `ECU/` | XML parameters, translation, logs, emulator/macro data และ MT05 BIN/definitions/calibration/patches | เป็น corpus มีคุณค่า แต่ต้องทำ catalog, provenance, schema validation และ label แยก `verified/candidate/reference/unknown`. ห้ามถือว่าไฟล์ log หรือ emulator คือ protocol/profile ที่พร้อมใช้. ตรวจสิทธิ์และข้อมูลระบุตัวรถก่อนเผยแพร่ |
| `Macros/` | C# macro scripts และ XML สำหรับ Deni E1700, Honda sniff, Intel 87C196, MT05 sniff | แยกเป็น legacy plug-ins; ตรวจ safety, vendor API, dependencies, execution sandbox และ test harness ก่อน run |
| `driver/` | FTDI driver รุ่นเก่ารวม `.sys/.dll/.exe/.cat`, เอกสาร Windows เก่าและ macOS installer | ไม่ควร bundle/install โดยอัตโนมัติ; มีความเสี่ยงความเข้ากันได้/ลายเซ็น/สิทธิ์. ใช้ official OS/vendor driver และ USB-UART bridge ไม่เท่ากับ K-Line/CAN transceiver |
| `eculib/` | Python K-Line FTDI + Honda protocol implementation | legacy/prototype: import side effects/path mutation, hardware coupling, global timing, direct write/erase/recovery methods; ต้องแยก transport/protocol และทำ mock ECU ก่อน reuse |
| `motorboy-sdk/` | Python ELM327 transport, ECU facade, sensor heuristics และ Honda DTC labels | เป็น stub/prototype ไม่ใช่ SDK: ค่าที่คืนจาก PID ยังเป็น raw strings, ไม่มี OBD response/PID decode, unit/error model, connection state/cleanup. มีความเสี่ยงคำแนะนำวินิจฉัยแบบฟันธงจาก threshold โดยไม่มี vehicle profile |
| `obd2-code/` | แอป/SDK/installer/binary เก่า Windows/Palm/PocketPC/Android, source VB/C และ J2534 package เฉพาะยี่ห้อ | archive/reference; แยก source จาก binary/license; ห้าม runtime dependency และไม่ควรนำ binaries ที่ไม่จำเป็นเข้า SDK |
| `map-bin-xdf-code/AX-Clarity` | Ghidra plugin/scripts Java | static analysis helper, ไม่ใช่ map parser/flasher; Ghidra version/API compatibility ต้องระบุและสร้าง CI เฉพาะ |
| `map-bin-xdf-code/AutoConnect_RT` | C# desktop project | legacy UI/tool; ต้องยืนยัน target framework, build dependencies, behavior และ license ก่อนผสาน |
| `map-bin-xdf-code/ECU-ArchID` | C# core/CLI/UI วิเคราะห์สถาปัตยกรรม ECU, signatures และ tests | มีขอบเขตเหมาะกับ offline identification; แยกผล heuristic ออกจาก authoritative ECU identity; เก็บ corpus labels และ accuracy evidence |
| `map-bin-xdf-code/Ghidra-RH850` | Ghidra language module, SLEIGH source | toolchain-specific, ไม่ใช่ runtime; pin Ghidra version และ build/validate instruction vectors |
| `map-bin-xdf-code/TunerPro-ALS` | Rust app และ C++ plugin | format/editor project; ต้องประเมิน dependency/license และไม่ถือว่า checksum/flash รองรับเพียงเพราะเปิด map ได้ |
| `map-bin-xdf-code/TunerPro-HondaECU` | C++ Honda ECU plugin, FTDI/J2534 backends, K-Line worker และ tests | implementation เฉพาะ Honda; ระวัง device calls, timeouts, threading, destructive commands; ต้องผ่าน simulator และ hardware test matrix แยก |
| `map-bin-xdf-code/XDFKIT-TH` | Go library/CLI, XDF/A2L/DAMOS/KP parsers, model/canonical representation, linter, merge/csv, Wails UI และ tests | เป็น candidate ที่ดีที่สุดสำหรับ offline map-definition workflow. แยก CLI/core/UI module; ต้อง build/test ใน CI และทดสอบ malformed/untrusted inputs, round-trip, endianness, ranges, equations, provenance |
| `map-bin-xdf-code/r8c-id-check-clear` | C++ protocol/session utility, Windows serial และ tests | hardware/protocol specific; แยก protocol evidence, lock down write/clear actions, mock serial, test timeout/disconnect |
| `ecu_tuner_core_pack/` | curated adapters/contracts/dependencies/transports/profile candidates/reports | ใช้เป็น architecture/reference pack ไม่ใช่ runtime bundle. รายงาน `DEEP_REVIEW_TH.md`, `FILE_ANALYSIS_TH.md`, `XDF_CANDIDATE_AUDIT_TH.md`, `EXTENSION_RESEARCH_TH.md` และ `START_HERE_TH.md` เป็นเอกสารหลักที่ควรคงและปรับปรุงตามผลตรวจ |
| root `*.md` | prototype mapping, shortlist, upstream repo analyses | มีข้อมูลและข้อควรระวังที่เป็นประโยชน์; รวม entry point ให้ไม่ซ้ำ/ไม่ขัดกับรายงานนี้ และเพิ่มวันตรวจ/revision/hash |

### บันทึกการตรวจโค้ดตัวอย่างที่สำคัญ

**`motorboy-sdk/transport/elm327_cheap.py`**
- `connect()` ใช้ baud rate ลองหลายค่าและค้นข้อความ banner แต่เมื่อพอร์ตเปิดได้แต่ตอบผิด/หมดรอบ ก็ยังเรียก `_safe_init()` และคืน `True`; caller อาจเข้าใจว่าพร้อมเชื่อมต่อทั้งที่ไม่สำเร็จ.
- ใช้ `except:` กลืนทุก error และอาจเรียก `connect()` ซ้ำจาก request path; ไม่มี bounded reconnect/state machine, close/context manager, command serialization หรือคำอธิบาย timeout ที่สัมพันธ์กับ adapter clone.
- `send_raw()` ล้าง input buffer ก่อนทุกคำสั่ง, sleep คงที่และอ่าน `read_all()`; อาจทิ้ง response ที่มาช้า/แบ่ง packet. ไม่ได้แยก AT command กับ OBD request และผล `None`/ข้อความ prompt/error ไม่มี typed representation.

**`motorboy-sdk/core/ecu.py`**
- `live_data()` ส่งผลดิบกลับโดยตรง; ไม่ parse Mode 01 response (`41 PID ...`), คำนวณ SAE formula, หน่วย หรือ unsupported PID. `read_dtc()` ก็คืน response raw ไม่ decode P/C/B/U code.
- throttle/cache ใช้ `time.time()` ซึ่งไม่ใช่ monotonic clock; cache ไม่แยก command failure/None/vehicle session และไม่มี concurrency guard. PID cache 800ms และ minimum interval เป็นค่าคงที่โดยไม่มี adapter capability/config.
- `clear_dtc()` ส่ง Mode 04 ซึ่งมีผลต่อสถานะ readiness/diagnostic; ไม่มี confirmation/capability gate และไม่มี typed result. ควรเป็น explicit action พร้อมคำเตือน/authorization และไม่เปิดโดย default.

**`motorboy-sdk/core/sensor_doctor.py`**
- ตรรกะ EOT/MAP/O2/TP ฝังค่าคงที่และ assumption (เช่น MAP เครื่องดับควร ≥90 kPa, TPS closed 0%, O2 swing 0.1–0.9) โดยไม่ระบุชนิด sensor/เครื่องยนต์/ระดับความสูง/closed-loop/หน่วย/ข้อมูลคุณภาพ.
- ผลเป็น PASS/FAIL พร้อมค่าอะไหล่/คำแนะนำเปลี่ยนอะไหล่โดยไม่มีแหล่งอ้างอิงหรือ uncertainty; ห้ามแสดงเป็นการวินิจฉัยยืนยัน. ปรับเป็น advisory ที่มีหลักฐาน, เงื่อนไข applicability, confidence และให้ผู้ใช้ยืนยันด้วย service manual.

**`eculib/eculib/honda.py`**
- มี state enum, checksum, framing และ Honda ECU commands แต่ protocol timing/errors/response bounds ต้องทดสอบด้วย fake transport ก่อน.
- `send_command(..., data=[])` ใช้ mutable default; การ parse length/response ควรตรวจขอบเขตและ malformed frames อย่างเข้มงวด.
- มี `do_erase`, `do_init_write`, `do_post_write`, recover และการเขียน ECU ภายใน class เดียวกับ diagnostics. ห้ามเรียกจาก UI/SDK โดยไม่มี capability gates; ย้าย write implementation ไป isolated opt-in component, เริ่มต้น disabled.
- `get_faults()` dereference `send_command(...)[2]` โดยไม่ตรวจ `None`/length; disconnect/timeout อาจทำให้ exception แทน error result. มีการผสม bytearray/string และ timing แบบ sleep ที่ต้อง normalize/test.

**`ecu_tuner_core_pack`**
- รายงานเดิมได้บันทึกประเด็นสำคัญ: XDF reference parser บางตัวมี `eval()` กับ formula และ calculation defects, CAN schema/runtime mismatch, J2534/OpenPort test collateral ไม่ครบ, BLE sidecar ยังไม่ build, profile candidates ยังไม่ exact-match/checksum verified, และ unresolved license/provenance. ดูรายละเอียดพร้อม evidence ใน `ecu_tuner_core_pack/DEEP_REVIEW_TH.md`; ข้อค้นพบเหล่านี้ยังเป็น release blockers.
- CAN/IP transports เป็น low-level; TX ถูกปิดโดย default ในบางส่วนแต่ opt-in ยังส่งข้อมูลทั่วไปได้. ต้อง enforce policy ที่ service layer ด้วย ไม่ใช่หวังพึ่ง frontend.

## 3. ผลการทดสอบที่ทำซ้ำได้ในรอบนี้

| รายการ | ผล | ความหมาย |
|---|---|---|
| `python -m compileall` สำหรับ `eculib`, `motorboy-sdk`, CAN sidecar และ IP transport | ผ่าน (exit 0) | ยืนยันเพียง syntax compile ของ Python ที่ระบุ ไม่ใช่ behavior/hardware |
| pytest: CAN JSONL sidecar + IP socket tests | ผ่าน 6 tests | ติดตั้ง pytest และ runtime dependencies ลง `/tmp` (ไม่เปลี่ยน repo); ทดสอบ virtual CAN + localhost เท่านั้น ไม่มี hardware |
| `go test ./...` ใน `XDFKIT-TH` | รันไม่ได้ | sandbox ไม่มี Go (`go: command not found`); test suite มีอยู่แต่ยังไม่ได้ execute ในรอบนี้ |
| hardware/vehicle | ไม่ได้ทำ | ไม่มีผลการยืนยันกับ ECU, CAN/K-Line, J2534, BLE, USB adapter หรือรถจริง |
| source/toolchain อื่น | ไม่ได้ build | sandbox ไม่มี dotnet, cargo/rustc, node toolchain build context ที่ตรวจพบ; ต้องให้ CI ทำตาม matrix |

> รายงานก่อนหน้าใน `ecu_tuner_core_pack/README_TH.md` ระบุผลทดสอบ 6 รายการของ virtual CAN/localhost จากรอบเดิม; ผลดังกล่าวไม่ใช่การทดสอบใหม่ในรอบนี้. ควรเก็บ commit/hash, environment และคำสั่งของทุก CI run เพื่อแยกหลักฐานแต่ละรอบ.

## 4. โครงสร้างเป้าหมาย

```text
remap-core/
  apps/
    desktop/                     # UI เรียก service; ไม่มี protocol/checksum logic
    cli/
  services/
    remapd/                      # JSON-RPC 2.0 local service; capability/policy/audit
  schemas/
    api/v1/                      # request/response/error, versioned JSON Schema
    profile/v1/
    map-definition/v1/
  crates-or-modules/
    domain/                      # ECU identity, units, capability, typed errors
    transport-api/                # byte stream / CAN frames / J2534 abstractions
    transport-serial/
    transport-can/
    transport-j2534/              # optional OS/device plugin, not default dependency
    protocol-obd2/                # SAE generic only, explicit supported services/PIDs
    protocol-kwp2000/             # standard framing/session primitives, no OEM assumptions
    protocol-uds/                 # เพิ่มเมื่อมี target และ validation vectors
    formats-bin/                 # immutable image, regions, hashes, diff/patch
    formats-xdf-a2l-kp/          # parser adapter; reuse XDFKIT only after evaluation
    map-analysis/                # candidate detection + confidence/evidence
    checksum/                    # algorithms separate from per-ECU verified profiles
    profile-registry/             # signed/versioned profile packages and provenance
    dtc-registry/                 # generic/OEM codes, applicability, language, source
    replay/                       # deterministic log and virtual adapter harness
  profiles/
    manufacturers/<make>/<ecu-id>/profile.yaml
    maps/<definition-id>/definition.xdf|json
    checksums/<profile-id>/vectors.json
  tests/
    fixtures/                     # synthetic/public-authorized fixtures only
    replay/                       # recorded messages with redaction/provenance
    hardware/                     # opt-in bench tests, never CI default
  docs/
    architecture/ safety/ licensing/ support-matrix/
```

### หลักแบ่งชั้น

1. **Electrical hardware:** K-Line/L-Line transceiver, CAN transceiver, isolation/protection, voltage/surge and connector wiring. USB-UART/FTDI ไม่ใช่ transceiver. กำหนด electrical compatibility แยกจาก software.
2. **Transport:** Serial, CAN, J2534, BLE GATT, BLE serial, TCP/UDP. ส่ง/รับ frame/bytes และรายงาน timing/errors; ไม่รู้ว่า ECU ยี่ห้อใด.
3. **Protocol:** OBD-II/ISO-TP/KWP2000/UDS primitives. แยก addressing/session/timing ตามมาตรฐานและ transport; ไม่อนุมาน OEM services.
4. **ECU profile:** exact manufacturer/model/year/region, module, ECU part/HW/SW/calibration IDs, address origin, memory regions, supported protocols/services/PIDs, evidence/source, checksum references, limitations.
5. **Map definition:** ชื่อ/axis/type/endianness/scaling/equation/units/address + source/provenance + binary fingerprint applicability. XDF เป็น metadata ไม่ใช่ BIN และไม่ได้พิสูจน์ target fit.
6. **Operations:** diagnostics/read-only แยกจาก offline editing; image generation, checksum correction และ flash เป็น capability คนละชั้นพร้อม gates แยก.

### รูปแบบ profile ขั้นต่ำ

Profile ต้องมี `schema_version`, stable ID, target identity (ค่าที่รู้/ไม่รู้แยกชัด), `match_rules` แบบ exact และ bounded, module, bus/protocol/transport requirements, supported operations, parameter definitions/units/scaling, memory region(s), checksum profile reference (optional), known-good test vectors, provenance/license, verification status, reviewer, dates, limitations, safety notes. Unknown field ห้าม wildcard-match. Profile package ต้องมี hash/signature; resolver คืน candidate list + match evidence + confidence, ไม่เลือก write target อัตโนมัติ.

## 5. แผนงานตามเฟสและ Definition of Done

### Phase 0 — ปิดความเสี่ยงและทำ inventory ให้เป็นข้อมูล (1–2 สัปดาห์)
- สร้าง machine-readable manifest ของ 1,202 ไฟล์: path, size, SHA-256, file type, owner/source/revision/license/status, contains binary/log/vehicle data. ไม่จัดการเนื้อหา binary โดยไม่จำเป็น.
- แบ่ง `product source`, `reference`, `legacy archive`, `profile/data`, `third-party dependencies`, `unresolved`; ตัด driver installer/EXE/APK/ROM ที่ไม่จำเป็นออกจาก distribution.
- ทำ license matrix: repo-level + per-file exception + notices; หยุด redistribution ของรายการไม่มี license/ambiguous จนเคลียร์.
- เพิ่ม `SUPPORT_MATRIX` กลาง สถานะ `not reviewed/reference/candidate/verified-read/verified-write` และนิยามแต่ละสถานะ.
- เปิด CI ขั้นต่ำสำหรับ formatting, lint, Python compile, schema validation, Go test, C/C++ test, C# test, Rust build โดยแยก platform-dependent jobs.

**ผ่านเมื่อ:** ทุกไฟล์ใน release manifest มีสถานะและแหล่งที่มา; ไม่มีรายการ license/secret/vehicle data ที่ unresolved ใน artifact แจกจ่าย; CI ออกรายงานจริงและ fail เมื่อ test ไม่ผ่าน.

### Phase 1 — SDK/API + offline safe core (2–4 สัปดาห์)
- ตัดสิน core runtime จาก POC Go (มี XDFKIT) เทียบ Rust (มี TunerPro-ALS/BLE) โดยเกณฑ์ portability, dependency/license, parser maturity, bindings, CI; ไม่ย้ายโค้ดทั้งหมดก่อนตัดสิน.
- กำหนด JSON-RPC API: `health`, `list_adapters`, `connect`, `disconnect`, `identify`, `read_dtc`, `read_pid`, `read_log`, `inspect_image`, `compare_images`, `validate_profile`. เริ่มต้นไม่มี write/flash method.
- กำหนด typed errors, timeouts/cancellation, event/log format, capability negotiation, version compatibility และ API schema tests.
- ทำ BIN reader แบบ immutable: file size/offset validation, hash, address origin/region metadata, diff report; ไม่แก้ต้นฉบับ.
- ทำ parser surface สำหรับ XDF/A2L/KP แยก plugin; untrusted formula ใช้ expression AST allowlist ห้าม `eval`.

**ผ่านเมื่อ:** deterministic unit tests, fuzz/property tests สำหรับ malformed files, no source mutation, report reproducible hashes, SDK clients อย่างน้อย Python + TypeScript ใช้ API เดียวกัน.

### Phase 2 — OBD-II diagnostics read-only (3–5 สัปดาห์)
- แยก ELM327 adapter, serial transport, OBD-II protocol; implement AT init state machine/echo/prompt/timeout/reconnect และ adapter compatibility detection.
- รองรับเฉพาะ generic services ที่ทดสอบแล้ว: Mode 01 supported PID bitmap + decode (RPM/coolant/MAP/TPS/battery ตาม PID support), Mode 03 read DTC, Mode 09 identification เฉพาะ response ที่มีมาตรฐาน. Mode 04 clear DTC ปิดจนมี user confirmation + explicit capability.
- ทำ PID/DTC model: raw bytes, decoded value, unit, timestamp, quality/unsupported/error, source; แยก generic กับ OEM code.
- สร้าง virtual ELM/ECU simulator, replay logs, baud/clone matrix, tests for fragmented response/no-data/garbage/disconnect.
- เปลี่ยน SensorDoctor เป็น advisory ruleset ที่ผูก profile และ manual/source, ไม่สั่งซื้ออะไหล่แบบฟันธง.

**ผ่านเมื่อ:** test vectors เทียบ normative formulas, negative cases แสดง unsupported/error แทนค่าปลอม, ไม่มีขอบเขตการรองรับที่อ้างเกินจริง, bench read-only verification 2 adapters ขั้นต่ำ.

### Phase 3 — K-Line/L-Line + CAN foundation (4–8 สัปดาห์)
- ออกแบบ transport API ตาม capability: serial bit timing / 5-baud init / fast init, K/L-line electrical interface requirements; ห้ามเข้าขา TTL ตรง.
- KWP2000 ทำ framing, checksum, session/timing เป็น standard layer; Honda/MT05/OEM-specific rules เก็บใน verified profile/plugin. L-Line ใช้สำหรับ init เฉพาะเมื่อหลักฐาน ECU/adapter ระบุ ไม่สรุปว่ามีทุกคัน.
- CAN physical interface (CAN-H/CAN-L, termination/isolation/bitrate) แยกจาก CAN frame backend; เพิ่ม ISO-TP เป็น transport protocol แล้วค่อย generic OBD/UDS.
- เขียน virtual CAN/K-Line responders และ replay; rate limit, bus load guards, ID allowlists, TX off default, hardware emergency stop.
- รองรับ J2534 เป็น optional backend เมื่อ build/test ตาม OS/driver มีจริง ไม่ให้ OpenPort reference เป็นสถานะ support โดยอัตโนมัติ.

**ผ่านเมื่อ:** conformance vectors และ simulator ครบ, bench read-only test ผ่านต่อ adapter/OS matrix ที่ประกาศ, electrical checklist และ error recovery ตรวจแล้ว; generic CAN send ไม่สามารถถูกเรียกผ่าน read-only API.

### Phase 4 — profile registry + map packaging/analysis (4–10 สัปดาห์; ต่อเนื่อง)
- ทำ profile package format versioned/signed: ECU identity, map definitions, address origin, byte order, dimensions, units/equations, applicability evidence, source/license, reviewer and validation vectors.
- ทำ exact resolver จาก part/HW/SW/calibration ID และ binary fingerprints; report hash/offset/region evidence; ถ้า match ไม่ครบให้ `unknown`/`ambiguous`, ไม่เดาจากชื่อรุ่น.
- ทำ map packager: validate schema, duplicate/overlap/range, address bounds, map table dimensions, units, XDF parse warnings, binary compatibility, provenance, license, digest/signature.
- ทำ candidate detection เป็น assistive only: confidence + evidence + false-positive measurement, ห้ามเขียน map auto-generated จาก heuristic ลง image.
- ทำ dataset policy: เฉพาะ BIN ที่ผู้ใช้มีสิทธิ์/authorized, synthetic fixtures, metadata redaction; raw ROM ไม่ sync/cloud โดย default.

**ผ่านเมื่อ:** fixture ที่มี rights ครบ, exact-match tests และ mismatch tests, deterministic package verify, parser security tests, independent reviewer signoff. Candidate definitions ห้ามแสดง `verified`.

### Phase 5 — Offline edit/สร้าง output แบบมีการควบคุม (6–12 สัปดาห์; หลัง Phase 4)
- เปิด editor ให้แก้ definition-approved scalar/table เฉพาะ region; บันทึก patch เป็น delta manifest ไม่ overwrite ต้นฉบับ; undo/redo และ before-after diff.
- ตรวจ domain limits/axis monotonicity/units/ranges/overlap; map edit ต้องมี reviewer/user acknowledgment และ audit trail.
- Checksum algorithm primitives เป็น library แยก; profile-specific ranges/parameters อนุญาตเฉพาะเมื่อมี independent known-good vectors + binary fixtures. ห้าม fallback/เดาสูตร.
- Output image สร้างในไฟล์ใหม่ มี source/output hash, changed ranges, profile/version, checksum validation result, warning/license metadata; ปิดการส่งเข้า hardware.
- เพิ่ม reproducibility: การแก้ค่าเดิม+เดิมต้องได้ output/hash เดิม; test corruption/overflow/partial write.

**ผ่านเมื่อ:** known-good before/after vectors ครบทุก checksum profile ที่เปิด, independent test oracle, no destructive overwrite, reviewable provenance report; ยังไม่ถือว่า flash-ready.

### Phase 6 — Flashing เฉพาะ ECU ที่อนุมัติ (แยกโครงการและ gate สูงสุด)
ไม่เริ่มจน exact ECU target, programming protocol evidence, recovery/boot strategy ที่ถูกต้องตามผู้ผลิต, power/voltage monitoring, adapter/bench validation, licensing และ safety case ผ่านการทบทวน. ต้องมี backup/verification, preflight identity, voltage/power checks, explicit operator authorization, progress/error recovery, write audit, cancellation safety และ physically isolated bench tests. **ไม่มี universal flash flow.** หากเงื่อนไขใดไม่ครบ ให้คง capability นี้ปิด.

## 6. ความปลอดภัยและขอบเขตอัตโนมัติ

- `read-only` เป็นค่าเริ่มต้นทุก transport; protocol plug-in ประกาศ capability ที่อนุญาตได้ แต่ UI ไม่สามารถข้าม service policy.
- แยก permission: diagnostics, clear-DTC, offline-edit, image-export, hardware-write; เปิดเฉพาะสิ่งที่จำเป็นต่อ session.
- ห้าม auto-identify แล้ว flash, ห้ามสร้าง calibration ใหม่จาก heuristic/AI แล้วเขียนลง ECU, ห้าม seed-key/immobilizer bypass/disable emissions/safety controls.
- จำกัด frame IDs, payload size, bus rate, session duration และ target address; มี dry-run, confirmation, audit log, emergency stop และ no-network/no-cloud defaults.
- ทุกผลวิเคราะห์แสดง evidence + uncertainty + profile version; คำแนะนำเกี่ยวกับ sensor เป็น reference ไม่แทนช่าง/คู่มือ.
- ทดสอบเฉพาะ bench/ECU ที่ได้รับอนุญาต. ห้ามต่อกับรถกำลังใช้งานหรือพึ่ง safety-critical ECU โดยไม่มี validation.

## 7. API และข้อมูลที่ควรทำให้เป็นมาตรฐาน

### ECU identity
`make`, `model`, `year`, `region`, `module`, `ecu_part_number`, `hardware_id`, `software_id`, `calibration_id`, `protocol`, `match_evidence[]`, `match_status`.

### Diagnostic value
`name`, `raw`, `value`, `unit`, `timestamp`, `quality`, `source_pid_or_did`, `profile_id`, `decode_version`, `warnings[]`.

### Map definition
`id`, `name`, `category`, `address_or_offset`, `origin`, `element_type`, `endianness`, `dimensions`, `axes`, `scale/equation`, `units`, `bounds`, `applicability`, `provenance`, `verification_status`.

### Image operation result
`input_sha256`, `output_sha256`, `profile_id`, `changed_ranges[]`, `checksum_status`, `validation[]`, `warnings[]`; operation ต้องเขียน output ใหม่และเก็บ original ไว้.

ใช้ stable IDs, schema version, UTC timestamp, explicit units (ไม่ส่งเลขเปล่า), structured error code; ห้ามใช้ `null`/ข้อความอิสระแทน state machine.

## 8. รายการงานลำดับแรก (Backlog)

1. ทำ `FILE_CATALOG.csv/json` และ license/provenance inventory พร้อมกฎ exclusion สำหรับ distribution.
2. เขียน profile/schema/API RFC และ support status vocabulary; ห้ามเพิ่ม vehicle support โดยไม่มี evidence.
3. สร้าง CI matrix และติดตั้ง Go/Python test dependencies ใน CI; รอบนี้ pytest CAN/IP ผ่าน 6 tests และ OBD/inventory ผ่าน 12 unittest; Go tests ยังรันไม่ได้เพราะ sandbox ไม่มี Go.
4. ทำ regression tests สำหรับ `motorboy-sdk`: ELM handshake false-positive, response fragmentation, PID/DTC decode, monotonic cache, concurrent requests, DTC `None`/short response.
5. แยก Honda K-Line command tables จาก transport; fake transport test framing/checksum/length/timeouts; ตัด write methods ออกจาก facade read-only.
6. Audit XDF parser expression evaluation และ defects ที่ `DEEP_REVIEW_TH.md` ระบุ; แก้พร้อม regression testsหรือเอาออกจาก release.
7. ทำ support matrix ของ K-Line, L-Line, CAN-H/L, OBD-II, KWP, UDS, J2534, BLE/Wi-Fi โดยระบุ adapter+OS+protocol+profile เป็นคนละสถานะ.
8. ทำ offline map inspector: inspect → identify candidate → validate → diff; ยังไม่มี edit/export auto-checksum ใน milestone แรก.
9. ตัดสิน core language จาก POC เท่านั้น; หลีกเลี่ยงการ duplicate parser/transport ใน Go, Rust, C#, Python.
10. คัดแยก data binaries และ legacy drivers ออกจาก product artifact; ให้มี download/license provenance แยกถ้าจำเป็น.

## 9. แผนสกัดโค้ดเดิมให้ทำได้ใน sandbox

รายละเอียดการเลือก reuse ตามหลักฐาน, milestone แบบ sandbox-first, DoD, dependency/toolchain, ข้อจำกัด และคำสั่งทดสอบ อยู่ใน [`SANDBOX_IMPLEMENTATION_PLAN_TH.md`](SANDBOX_IMPLEMENTATION_PLAN_TH.md). สรุปการเลือกในรอบนี้:

- **XDFKIT-TH engine (Go)** เป็นฐาน offline map-definition conversion ที่สมบูรณ์สุดใน tree (78 Go source, 39 test files, CLI/schema/docs); ยังต้องผ่าน Go CI เพราะ sandbox ไม่มี Go. ไม่ใช่ flasher/checksum engine.
- **CAN JSONL sidecar + IP socket transport (Python)** ใช้เป็น simulation/transport seeds ได้; hardware-free tests รันผ่าน 6/6 หลังติดตั้ง pytest และ dependencies ชั่วคราวใน `/tmp`.
- **ECU-ArchID Core** เป็น candidate identifier offline หลัง .NET CI; heuristic ไม่ใช่ ECU identity authority.
- **`motorboy-sdk` / `eculib`** ไม่ควรยกเป็น runtime SDK โดยตรง; ควรใช้ข้อมูลเป็น reference แล้วทำ typed parser, fake transport และ tests ก่อน.
- เริ่ม implementation เป็น offline image inspect/definition validate/profile resolve/diagnostic replay; ไม่มี write/flash API.

## 10. สถานะเริ่มดำเนินเฟสแรก

เริ่ม M0, Phase 2 OBD-II decoder, M4 profile/definition packaging และ CLI prototype แบบ offline แล้ว: มี `python -m remap_sdk` สำหรับ package create/verify, profile validate/list/resolve และ OBD PID/supported/DTC decode; outputs เป็น JSON, profile resolver มี exit codes. Definition package deterministic พร้อม per-file hashes/path/size checks; ปฏิเสธ BIN/ROM/HEX. Tests: catalog 4/4, OBD 8/8, registry 13/13, package 10/10, CLI 4/4, CAN/IP 6/6; รวม 45 ผ่าน; compileall ผ่าน. Package status คง `candidate`; hash consistency ไม่ใช่ signature/trust/license/ECU-fit. Profile `exact` คือ metadata match เท่านั้น. ไม่มี hardware/write/flash. คู่มือ CLI: `remap_sdk/README_TH.md`; รายละเอียด/ข้อจำกัดใน [`SANDBOX_IMPLEMENTATION_PLAN_TH.md`](SANDBOX_IMPLEMENTATION_PLAN_TH.md).

## 11. ผลตรวจซ้ำแบบ repository-wide (20 ธันวาคม 2026)

- Catalog ปัจจุบันมี **1,225 files** แบ่งเป็น map tooling/reference 463, third-party dependency 262, legacy archive 178, vehicle data 119, legacy drivers 69, adapters/transports 41, review pack 22, vehicle profile candidates 17, legacy macros 16, documentation 11, root/other 15, prototype SDK 6, legacy library 4 และ repository tooling 2.
- ตรวจ SHA-256 และขนาดไฟล์ทั้งหมดที่อยู่ใน catalog เทียบกับ filesystem แล้ว **0 mismatch**. Conventional license evidence อยู่ใกล้ไฟล์ 867 รายการ แต่เป็นเพียง path evidence; **358 รายการไม่มี license evidence ใกล้เคียง** และแม้มีไฟล์ LICENSE ก็ยังไม่ยืนยันว่าครอบคลุมทุกไฟล์ในโฟลเดอร์.
- XML 128 ไฟล์ parse ผ่าน `xml.etree.ElementTree`; การ parse ได้ไม่ได้ตรวจ schema, semantics, vehicle applicability หรือความปลอดภัยของ macro.
- Test ซ้ำ: catalog 4/4 unittest, OBD decoder 8/8 unittest, CAN/IP 6/6 pytest; Python compile และ `git diff --check` ผ่าน. ไม่มี hardware/vehicle test.
- `go`, `cargo`, `rustc`, `dotnet` ไม่อยู่ใน PATH; ไม่มี `.github` CI workflow ณ เวลาตรวจ. ดังนั้น XDFKIT Go suite, Rust/C#/C++/Java/Ghidra projects **ยังไม่ได้ build/test ในรอบนี้**.
- Static grep ระบุ reference `xdf_merge.py` ใช้ `eval()` กับ formula text; เป็น reference-only และไม่ควรนำเข้ารันกับ untrusted definitions จนเปลี่ยนเป็น allowlisted expression parser. พบ destructive/programming entry points ใน Honda K-Line, J2534/OpenPort และ CAN sidecar; ให้อยู่แยกจาก default read-only path.

ข้อจำกัดของคำว่า “All Files”: catalog/hash/type และ XML well-formedness ครอบคลุมทุกไฟล์ตามที่ระบุ; code review เป็น static review ของ source ที่เป็นแกนและ code paths เสี่ยง ไม่ได้ทำ line-by-line manual audit ครบทุก source ในทุกภาษา. การอ้างว่าผ่าน hardware หรือ security certification จะไม่ถูกต้อง.

## 12. ผลตรวจเพิ่ม: Smart Key / immobilizer

ตรวจชื่อไฟล์และ source/text ทั่ว repo ด้วยคำค้น `smart key`, `immobilizer`, `transponder`, `key ID`, `barcode` และตรวจ snippets ที่ตรงกับผลค้น:

- ภาพที่ผู้ใช้แนบแสดง UI ชื่อ **SMARTKEY ID**, รายการรุ่น/หมายเลข ECM และปุ่ม **READ ID** พร้อมข้อความภาษาอินโดนีเซีย “PROSES BACA ID BARCODE”; เป็นภาพหน้าจอ ไม่ใช่ source code หรือ binary ของโปรแกรม จึงถอด logic จากภาพไม่ได้.
- **ไม่พบโปรเจ็ค/source ที่ชื่อ SmartKey ID หรือโค้ดอ่าน/ลงทะเบียนกุญแจ Honda motorbike ใน repo.** พบเพียง DTC descriptions ทั่วไปเกี่ยวกับ immobilizer/transponder ใน `obd2-code/Pocket PC/Source/DTC-Generic.txt`, DTC labels บางรายการใน `ECU/OBD2/Translation/*.xml`, และตัวแปร/labels `u_immo`, `WFSIDLE0/1`, `WFS5B` ใน automotive A2L/DAMOS sample ของ XDFKIT. สิ่งเหล่านี้เป็นรายการ fault/ชื่อ field ใน test data ไม่ใช่ Smart Key reader, key bytes, หรือ implementation ที่ใช้กับรถในภาพได้.
- `ecu_tuner_core_pack/vehicle_profiles/PROFILE_COVERAGE.csv` ระบุ immobilizer ว่า excluded security scope; CBR XDF derivative กรอง Disable Immobilizer/XDFPATCH controls ออกแล้ว. ไม่มี key/secret/seed-key/bypass profile ที่อนุมัติให้ใช้.

**ขอบเขตที่ทำได้ต่อ:** จัดทำ inventory ของ DTC สถานะ immobilizer แบบ read-only พร้อม source/applicability; ออกแบบ module identification/status diagnostics ที่ได้รับอนุญาตและไม่แสดงข้อมูลลับ. ไม่ reverse engineer key barcode algorithm, อ่าน/สร้าง key secret, key-learning/programming, seed-key, pairing bypass หรือ disable immobilizer. หากต้องตรวจแอปในภาพ ต้องมี source/package ที่มีสิทธิ์ตรวจอย่างชัดเจน; screenshot อย่างเดียวไม่เพียงพอ.

## 13. รายงานและหลักฐานที่เกี่ยวข้อง

เอกสารนี้เป็น entry point รวม ไม่แทนการ audit รายไฟล์ที่มีรายละเอียดเฉพาะ:
- `ecu_tuner_core_pack/DEEP_REVIEW_TH.md` — findings, severity, evidence และ release gates ของ curated pack.
- `ecu_tuner_core_pack/FILE_ANALYSIS_TH.md` — วิเคราะห์ไฟล์ที่เลือกเข้า pack.
- `ecu_tuner_core_pack/XDF_CANDIDATE_AUDIT_TH.md` — candidate fit, provenance และ exclusions.
- `ecu_tuner_core_pack/EXTENSION_RESEARCH_TH.md`, `START_HERE_TH.md`, `SOURCES_AND_REVISIONS.md` — research, usage, upstream revisions.
- `ecu_tuner_prototype_repo_mapping_th.md`, `ecu_tuner_core_reuse_shortlist_th.md` — architecture mapping และ reuse strategy เดิม.
- `github_aeaphichart_ecu_flash_analysis_th.md`, `github_autotroniccommunity_ecu_flash_analysis_th.md` — upstream project analysis.

**ข้อสรุปสุดท้าย:** โปรเจ็คมีวัตถุดิบและเครื่องมือวิเคราะห์ที่นำมาต่อยอดได้ แต่ยังขาดแกน SDK ที่ผ่านการทดสอบจริง และขาด ECU profiles/checksum vectors ที่ยืนยันได้. เป้าหมาย “ทำไฟล์ map/ECU อัตโนมัติในอนาคต” ทำได้ในฐานะ **candidate discovery + assisted offline workflow** เมื่อมีข้อมูล exact-match และ provenance; ไม่ควรสัญญาการสร้างไฟล์ ECU ที่ปลอดภัย/ใช้งานได้กับรถโดยอัตโนมัติจนกว่าจะมี validation ต่อ ECU แบบเจาะจง.
