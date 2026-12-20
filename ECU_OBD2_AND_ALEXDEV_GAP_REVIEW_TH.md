# ผลค้นหา gap: `ecu-obd2` และโปรเจกต์ AlexDev-TH ที่เกี่ยวข้อง

ตรวจวันที่ 2026-12-20 จาก GitHub API และ source/docs ที่เปิดอ่านได้ โดยไม่ checkout/switch branch และไม่แก้ remote repo

## หมายเหตุเรื่องลิงก์

ลิงก์ทั้งสองที่ส่งมา—ข้อความ `https://github.com/sirisakboy/` และ `https://github.com/alexdev-th`—มีปลายทางจริงเหมือนกันคือ `https://github.com/sirisakboy/ecu-obd2.git`. เพื่อไม่ให้ตกหล่น จึงตรวจทั้ง repo นั้นและ repo ที่เกี่ยวข้องภายใต้ owner `AlexDev-TH` ได้แก่ XDFKIT-TH, TunerPro-ALS, TunerPro-HondaECU, ECU-ArchID, AX-Clarity, Ghidra-RH850, AutoConnect_RT และ r8c-id-check-clear.

## เวอร์ชันที่ตรวจ

- `sirisakboy/ecu-obd2`: branch `main` ที่ commit `7e4eb2092cd53f8ae7159684ef23e942ed1f3a04` เป็นเวอร์ชันใหม่กว่า branch `arena/01a041ff-ecu-obd2` 7 commits
- หน้า repo/API ยังระบุ branch arena เป็น default branch ใน snapshot; จึงตรวจ diff เพิ่มและอ่าน `main` โดยตรงด้วย ไม่ใช้ snapshot arena เป็นตัวแทนของ main
- CI runs ที่มองเห็นใน GitHub API: APK build บน main commit `30abe94...` สำเร็จ 2026-08-27; run ก่อนหน้าล้มเหลว. ไม่พบหลักฐาน run CI ที่ใหม่กว่านั้นจาก endpoint ที่ตรวจ ณ เวลานี้
- โปรเจกต์ AlexDev-TH ที่มี source ใน workspace เป็น snapshot; GitHub API ระบุ `XDFKIT-TH` LGPL-3.0, `TunerPro-ALS` MIT, `TunerPro-HondaECU` GPL-3.0 (license/revision ต้องตรวจตอนนำมาใช้จริง)

## สิ่งที่ `ecu-obd2` มีแล้ว

- OBD-II ผ่าน ELM327 BLE/USB Serial และ Honda K-Line ผ่าน Web Serial, มี simulator และ web/native Android implementations
- DTC/live data/table probe; branch arena เดิมมี ROM read/write/erase operations และ simulator tests (เอกสารเองระบุบางคำสั่ง read เป็น convention ต้อง verify กับ hardware)
- `main` เพิ่ม diagnostics ที่ปลอดภัยกว่าในบางด้าน: exact ECU-ID metadata lookup, metadata-only capability, DTC-clear gate ที่ fail-closed เมื่อไม่มีขั้นตอนเฉพาะ ECU ที่ยืนยัน, Honda diagnostic SDK, sensor-health UI/engine, bilingual DTC/sensor content, repair-order/shop workflow, และปิด/ย้าย legacy flash controls ออกจากหน้าหลัก
- README ของ main ระบุว่า profile catalog เป็น metadata ไม่ใช่ vehicle-fitment validation; DTC clear ยังถูกปิดหากไม่มี procedure ที่ verified.

## ช่องว่างสำคัญเทียบกับงาน XDF + BIN Map

| Gap | หลักฐาน/ความหมาย | ผลต่องาน |
|---|---|---|
| ไม่มี XDF reader/map-definition engine | Tree ของ `ecu-obd2` เป็น diagnostic app (protocol, telemetry, simulator, UI); ไม่พบ XDF XML parser, XDF binary decoder, map catalog, XDF↔BIN resolver | ไม่สามารถเปิด XDF คู่ BIN แล้วแสดง map address/shape/axis/scale จาก repo นี้ได้ |
| ไม่มี decoder ของ protected/binary XDF | ไม่มี XDF parser/decoder ใน repo; แค่มี raw ROM read/write protocol ไม่ได้ทำให้มี map metadata | ยังต้องใช้ XDFKIT/ALS กับ XML export ที่อ่านได้ หรือ official TunerPro export |
| ECU ID catalog ไม่ใช่ map compatibility evidence | docs `UPSTREAM_RESEARCH.md` ระบุ lookup exact-ID สำหรับ discovery/metadata เท่านั้น ไม่ยืนยัน ROM geometry, checksum, fitment | ห้ามเลือก XDF หรือแสดงค่าของ map ให้ ECU ด้วยการ match ID อย่างเดียว |
| Android sensor-health thresholds เป็น heuristics ไม่ใช่ ECU calibration | `SensorHealthEngine.kt` กำหนด threshold ใน code (เช่น RPM idle, TPS voltage, MAP/temp/charging conditions) โดย snapshot/profile ไม่ได้อิง XDF table หรือ exact ECU calibration ในหลักฐานที่ตรวจ | ต้องติดป้าย “generic heuristic” และทำ validation ต่อรุ่น/เซ็นเซอร์/ปี ก่อนแนะนำซ่อม; มีความเสี่ยง false fault |
| Extended telemetry ไม่เท่ากับ Honda K-Line sensor protocol | `EbikeSerialParser` parse ASCII key-value จาก controller UART/SPP; Moto telemetry parser ใช้ fields ที่ส่งเข้ามา | ต้องตรวจ protocol/คำสั่งและหลักฐานของ ECU แต่ละตระกูลก่อนใช้กับ Honda K-Line |
| ไม่มี evidence package สำหรับ BIN/XDF semantics | ไม่มีคู่ BIN/XDF ที่รับรอง offsets, sizes, endian, scale, checksum ใน `ecu-obd2` | แสดง map values ต้องเพิ่ม source-provenance, pairing hash, bounds checks และ fixture tests |
| Hardware/flash safety ต้องตรวจจาก main ไม่ใช่ README เก่าหรือ branch เดิม | branch arena เดิมมี erase/write code/test กับ simulator; main มี commit ที่ harden flash workflows และซ่อน legacy controls แต่ต้องอ่าน path/build ของ main ที่ใช้จริงก่อนเชื่อว่าทุกทางเรียกถูกปิด | การเปลี่ยน branch/version อาจเปลี่ยน write capability; ห้ามใช้ profile UI เป็น authorization สำหรับ hardware operations |
| Data persistence เป็น local-first | main PR description ระบุ repair orders persist ในเครื่องและไม่ใช่ multi-user shop system | ขาด sync/backup/role/audit trail หากต้องใช้งานหลายช่าง/หลายเครื่อง |
| Android/Web parity และ hardware test evidence | มี implementations หลายชุด; automated tests ส่วนใหญ่ใช้ simulators. main PR summary ยืนยัน no physical ECU/adapter test; Android Gradle tests ไม่ได้รันใน sandbox ตาม upstream summary | ต้องมี test matrix แยก simulator, Android, adapter, exact ECU identity; software tests ไม่ใช่ hardware verification |

## โปรเจกต์ AlexDev-TH ที่เติมส่วนใดได้

### XDFKIT-TH

มี engine ที่เกี่ยวตรงที่สุด: อ่าน/เขียน TunerPro **XML XDF**, model conversions, KP/A2L/DAMOS, map listing และอ่านค่า map จาก BIN. มี handling ของ dimensions, axes, data width/endian/conversion และ warning/loss reporting. แต่ docs/source ระบุ XDF ที่ไม่ใช่ XML อ่านไม่ได้; ไม่พบ binary/password decoder.

**ใช้เติมได้:** offline map parsing/inspection เมื่อมี XML XDF ที่อ่านได้และ paired BIN.
**ยังขาด:** parser สำหรับ protected binary, integration ที่เลือก/verify paired ROM และ coverage กับ Honda K-Line definitions โดยเฉพาะ.

### TunerPro-ALS

Workflow GUI ใกล้เคียงความต้องการที่สุด: เปิด BIN + XDF ใน TunerPro แล้ว ALS แสดง map data, 2D/3D, edits และ export. แต่ source ระบุชัดว่า XDF encrypted/binary ที่อ่านไม่ได้จะปฏิเสธ; test ใช้ signature `05 22 97 00` แล้วคาดหวัง protected/non-text error.

**ใช้เติมได้:** map viewer/editor บน Windows เมื่อ definition เปิดได้.
**ยังขาด:** locked XDF decoding; ต้องเปิดผ่าน TunerPro/official workflow ก่อน.

### ECU-ArchID + Ghidra-RH850 + AX-Clarity

ช่วยหาสถาปัตยกรรม CPU และทำ disassembly/decompile ให้สะดวก; เหมาะกับ firmware research เพื่อช่วยระบุ candidate calibration/data regions. ไม่ใช่ XDF parser และชื่อ `cal_`/candidate address ไม่ใช่ verified map definition.

**ใช้เติมได้:** reverse engineering ที่แยกจาก vehicle profile/operational use.
**ยังขาด:** automated, validated link จาก instruction/data-flow ไปสู่ map semantics, address translation, checksum, axes/scaling และ exact ECU applicability.

### TunerPro-HondaECU / AutoConnect_RT / r8c-id-check-clear

เป็น hardware/protocol tools ไม่ใช่ map parser. HondaECU มี ROM/EEPROM write/format และ DTC clear capabilities; AutoConnect_RT เปิด serial port 10400 และส่ง bytes; R8C utility เป็น use case เฉพาะ. ไม่ควรนำเข้าใน offline map viewer หรือเรียกใช้ระหว่างตรวจ XDF/BIN.

## ช่องว่างของ repository/workflow ที่ควรทำก่อน integration

1. **Define read-only map-view contract**: input = XDF XML + BIN; output = JSON map catalog + values; ไม่มี serial, flash, write, DTC clear.
2. **Pairing/provenance**: เก็บ paths, file size, SHA-256 ของ XDF/BIN, ECU part/HW/SW identity เมื่อมีหลักฐาน, source/license, conversion warnings.
3. **Strict bounds/semantics validation**: ตรวจ address + count×width/stride เทียบ BIN size; endian/signed/float/row-vs-column; formula parser แบบ allowlist; reject unknown formula, invalid stride, linked axis missing, BASEOFFSET ambiguity.
4. **Exact profile status model**: แยกสถานะข้อมูลที่ตรวจยืนยันแล้วออกจาก reference-only และ unknown โดยผูกกับหลักฐาน/แหล่งที่มาของแต่ละ profile.
5. **Fixtures & tests**: XML XDF + paired BIN known-good ที่อนุญาตใช้; golden map values/address; malformed/binary inputs rejected; no writes; hashes unchanged; false-match tests.
6. **Separate diagnosis heuristics from facts**: Sensor-health thresholds ต้องผูกกับ model/year/ECU evidence; แสดง confidence + source + caveat; no unsupported recommendation as factory spec.
7. **No hardware capability imported**: keep `ecu-obd2`/HondaECU plugin separate; do not use its ROM read/write/erase implementation to satisfy XDF viewing.
8. **Pin upstream revisions & licenses**: vendored source and binaries ต้องมี commit hash, license inventory, NOTICE, update policy, reproducible test/build.
9. **Current source reality**: compare branch arena vs main before any change; main มี 7 commits เพิ่มจาก arena snapshot, รวม diagnostic updates, but also contains committed `.gradle/` build-cache artifacts in compare output (should not be copied into remap-core).

## ข้อแนะนำสรุป

สำหรับเป้าหมาย “อ่าน Map เมื่อเปิดคู่กับ BIN” ให้นำ **XDFKIT-TH reader หรือ ALS map viewer** มาใช้เฉพาะกรณี XDF ที่อ่านได้เป็น XML และคง interface แบบ offline/read-only. สำหรับ protected binary XDF ยังไม่พบ implementation ที่ปลอดภัย/ยืนยันได้ใน repo `ecu-obd2` หรือ AlexDev-TH sources ที่ตรวจ. `ecu-obd2` ช่วยด้าน UI/diagnostic simulator/ECU metadata และ safety gates ได้ แต่ไม่เติม XDF map parsing.

ไม่มีการเปลี่ยน code หรืออัปโหลดข้อมูลใด ๆ ระหว่างการค้นหา; ไม่มีการเชื่อมต่อรถ/ECU.
