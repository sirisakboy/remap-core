# วิเคราะห์เชิงลึก `obd2-code/`

ตรวจวันที่ 2026-12-20 จากไฟล์ใน workspace: source, readme/license, XML, DTC datasets และ binary inventory. ไม่ได้รัน executable/APK/keygen, ไม่ติดตั้ง driver, ไม่เปิด COM/J2534 และไม่ต่อ ECU.

## สรุปผู้บริหาร

`obd2-code/` เป็น **คลังซอฟต์แวร์ OBD-II ยุคเก่าและเอกสารหลายแพลตฟอร์ม** มากกว่าจะเป็น SDK เดียวที่ build/run ได้ทันที. มี source บางส่วนของ OBD Gauge (Palm/Pocket PC/Windows) และ ScanTool.net สำหรับ OBD-II ทั่วไป, XML configuration ของ HUD ECU Hacker, DTC dictionaries, คู่มือ/driver installers, plus executable/APK จาก third party.

มีประโยชน์เป็น **reference สำหรับ OBD-II มาตรฐาน** เช่น Mode 01 PID, Mode 02 freeze-frame, Mode 03/07 DTC, Mode 04 clear, basic sensor equations, KWP/ISO/VPW/PWM/ELM interfaces และ logging. แต่ไม่พบ implementation ที่ยืนยันการอ่าน/แปล **Honda K-Line proprietary live-data tables, Honda ECU identity, PCX-specific sensor formulas, BIN/XDF map definitions, checksum หรือ ROM remap**. จึงไม่ควรใช้ generic SAE PID list แทน Honda motorcycle profile.

ประเด็นเสี่ยงเด่น: legacy software/source อายุเก่าและไม่มี regression/build matrix ปัจจุบัน; มี DTC-clear command; มี J2534 vendor driver packages; มี executable แบบ proprietary/ไม่ทราบ source และไฟล์ชื่อ `Keygen.exe` (ไม่ได้รัน); license และที่มาของ binaries หลายตัวต้องตรวจแยก.

## Inventory และการจัดกลุ่ม

ตรวจพบ 178 ไฟล์ รวมประมาณ 29.3 MB.

| กลุ่ม | เนื้อหา | ประเมิน |
|---|---|---|
| `Palm/Source/` | C source ของ OBD Gauge 1.9: serial, ELM/multiplex framing, supported PIDs, sensors, DTC, clear codes, UI/log | Legacy OBD-II reference; Palm OS API/build chain เก่า |
| `Pocket PC/Source/` | C# source OBD Gauge 1.3, serial/port abstractions, ELM/multiplex preferences, sensor data and generic DTC file | Legacy Windows CE reference; no modern .NET project/runtime validation |
| `PC/Source/` | VB.NET OBDGraph 1.1, read/visualize recorded sensor data, CSV/bitmap export; project depends on Visual Studio .NET 2003 and Chart FX Lite | Data viewer, not an ECU map editor; obsolete dependency |
| `ScanTool.net_win/source/` | C source for ScanTool.net v1.13, serial ELM adapter, PID formulas, trouble-code handling | Generic car OBD-II; GPL 2-or-later per source/readme |
| `Autodetect OBD2.xml` | HUD ECU Hacker-style config with CAN/K-Line settings, commands, RxParams, enums, dashboard groups | Data/config reference; generic multi-ECU profile, not proof of compatibility with a particular motorcycle |
| `SAE_DTC.tsv`, `Pocket PC/.../DTC-Generic.txt`, `ScanTool.../codes.dat` | Multiple generic DTC tables | Different formats/coverage; do not merge without normalization/provenance |
| `EasyObdII_Ver2_2_0.exe`, `OBD2Spy/`, `OBDScope`, `bFULwOBD/`, Android APK | Third-party compiled apps and setup packages | No source or reproducible builds for several; old platform/driver dependencies and unclear redistribution rights |
| `J2534/MongoosePro JLR/` | MPConfigApp, J2534-related DLL, INF/CAT, kernel driver and manual | Vendor/model-specific package, not a general Honda adapter stack; do not install/load in sandbox |
| `OBDScope v1.21/Keygen.exe` | File explicitly named keygen | Not executed or analyzed dynamically; avoid running; provenance/safety/licensing concern |
| `Licence.txt` / `License.txt` | GPL license text and separate product license | Similar filenames can cause attribution confusion; verify file-to-project relationship before redistribution |

`Autodetect OBD2.xml` and `PC/Source/Autodetect OBD2.xml` parse as XML and are byte-identical (SHA-256 `ca0080a1ecec7ab30fdf17eb691c69a7e79393336dac75d04af66bf36d994009`). File contains one CAN and one K-Line configuration section, 122 command entries, 223 `RxParam` definitions, enums and dashboard descriptors. `SAE_DTC.tsv` has 195 lines; Pocket PC generic DTC file 3,206 lines; ScanTool `codes.dat` 351 lines. Counts are raw file rows, not normalized unique-code coverage.

## Protocol/data-flow observations

### OBD Gauge (Palm source)

- Uses serial abstraction with ELM ASCII or a multiplex interface; setup state machine initializes, requests supported PIDs (`01 00`), reads sensor values, MIL, stored DTC (`03`), pending DTC (`07`), and clears codes (`04`).
- `mSupportedPids` gates sensor polling, and data formulas are registered by PID and expected byte count. This is a useful historical example of capability discovery and scheduled polling.
- It exposes a clear-codes action that sends OBD service `04`. Clearing can reset emissions/readiness/freeze-frame information; should require explicit confirmation and preserve pre-clear evidence in a modern application.
- Source comments/license indicate GPL-2-or-later; portability depends on Palm OS SDK and legacy APIs.

### ScanTool.net (C source)

- Classic ELM ASCII command and serial transport for ISO/VPW/PWM/KWP, reads supported PID bitmaps, sensor data, codes and has code-clear UI.
- PID formula functions cover common generic parameters (RPM, speed, load, timing, coolant/IAT, MAF, O2, trim, fuel pressure, etc.). These formulas correspond to generic OBD response data formats, not arbitrary manufacturer-specific Honda K-Line frames.
- Legacy C serial code has boundedness/error-handling concerns that merit a dedicated audit before reuse: e.g. command formatting into fixed buffer and reading queued serial bytes into caller-provided buffers. This review did not trace every call-site buffer size or prove an exploitable defect; recommendation is not to transplant it directly.
- README describes car-oriented PC/DOS-era application with serial interface; no modern tests/build run here.

### `Autodetect OBD2.xml`

- Has metadata for CAN ISO 15765 (11/29-bit IDs) and K-Line (ISO9141/ISO14230/KW1281/Honda options), timing, address, verification rules and many generic/extended RxParams.
- Config’s existence of a `Honda` protocol option does not identify a Honda model or validate every command/formula. It includes broad emissions and heavy-duty fields (O2 banks, EGR, NOx, DPF-style data) beyond a small motorcycle ECU.
- XML entries include equations, enum labels, byte offsets, response types and dashboard groups. It is potentially useful to create an **offline metadata parser/test fixture**, but must retain exact source/version, command/response semantics and vehicle applicability.
- It is not an XDF and carries no BIN offsets or calibration tables. No XDF decode can be inferred from it.

### OBDGraph / recorded-data viewer

- Source describes opening OBD data from `.pdb`/`.dat`, charts, rename, export CSV/bitmap, and opening Palm/Pocket PC data. It visualizes logs; it is not a live ECU communication or map-definition engine.
- Build instructions require VS .NET 2003 and commercial Chart FX Lite dependency, unsuitable as a current production dependency without replacement/compatibility work.

## Clarification: “MAP” vs calibration map

ในไฟล์ `Autodetect OBD2.xml` ชื่อ `MAP` ใช้หมายถึง **Manifold Absolute Pressure** (เซนเซอร์แรงดันไอดี) มีสูตรแปลงค่าตอบกลับและหน่วย kPa; ไม่ใช่ fuel/ignition calibration map. ตัวแปร `mActivePidMap` ใน OBDGraph เป็น bitset บอกว่า PID ใดเปิดใช้งาน ไม่ใช่แผนที่จูน ECU. OBDGraph ทำกราฟ/แสดง log ที่มีอยู่ ไม่ได้สร้างตาราง fuel/ignition หรือส่ง calibration กลับ ECU. ดังนั้นใน `obd2-code/` ไม่พบ “map generator” สำหรับสร้าง calibration map รถยนต์หรือมอเตอร์ไซค์.

## Main gaps for this repository’s motorcycle/Map objectives

1. **No XDF/BIN map reader**: no TunerPro XDF parser, protected-XDF support, map-address catalog, BIN pairing, map axes/scales, or map-value extraction. OBD PID formula tables do not fill this gap.
2. **No ECU-specific motorcycle profile validation**: protocol family labels and generic PID data do not validate ECU part number, HW/SW/calibration IDs, ROM geometry, memory offsets or model/year fitment.
3. **No Honda K-Line table decoding evidence**: the Honda K-Line label in config is a selectable protocol/init option; this folder does not establish Honda-specific request tables, response mapping or motorcycle sensor formulas.
4. **No checksum/remap integrity workflow**: no verified Honda motorcycle checksum algorithm/vector, base-address/segment mapping, stock-vs-mod comparison or safe BIN write gate found in relevant source.
5. **Weak provenance/versioning**: config/DTC tables need source/version/standard edition, license, date, supported ECU families and confidence fields before being reused.
6. **No modern reproducible tests**: source is scattered across C/VB.NET/C#, toolchains are obsolete, and there are no current CI/test fixtures in the folder to establish parity.
7. **No explicit read-only policy**: legacy tools include service 04 DTC clear and UI actions that issue requests. The J2534 package can install drivers; not suitable for this repository’s sandbox-first/no-write workflow.
8. **Binary supply-chain risk**: several files are opaque executable/installers without source/hash manifests or signatures. `Keygen.exe` is an explicit high-risk artifact name. Keep them quarantined; never run just to identify behavior.
9. **Third-party licensing/redistribution**: GPL source, proprietary EasyObd terms, vendor-driver licensing and undocumented APK/EXE provenance are mixed; don’t vendor or redistribute binaries/source until individually cleared.

## Reuse recommendations

- **Safe/useful as references:** generic SAE PID byte formulas after independent standards verification; general ELM text framing; supported-PID bitmap polling pattern; DTC parser fixtures if code lists are standardized and provenance preserved; XML parsing test case for HUD ECU Hacker configuration.
- **Do not reuse as-is:** legacy serial code, DTC clear or other write-like command paths, J2534/driver installers, undocumented binaries, or generic car thresholds presented as Honda motorcycle specs.
- **For modern MotorBoy integration:** implement a separate read-only parser for OBD XML/config and a generic Mode 01 PID module only where the actual ECU confirms OBD service support; keep Honda K-Line vendor tables a different protocol/profile source. Record raw response bytes, request/service/PID, ECU identity and source formula with every decoded value.
- **For Map viewing:** continue through verified XDF XML + paired BIN workflow. This directory provides no missing XDF binary converter; pair metadata must come from XDF definition, not OBD PID tables.

## Verification performed / not performed

- Parsed both OBD config XML copies successfully; verified they have identical SHA-256.
- Counted file totals, DTC text rows, XML commands/RxParams and inspected selected source/readme/license sections.
- Calculated SHA-256 for three EXE samples only; this does not imply the binaries are safe or authentic.
- Did not run any EXE/APK/keygen, install J2534 driver, build legacy projects, invoke serial ports, or test a vehicle/ECU.
