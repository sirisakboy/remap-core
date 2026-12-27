# Core SDK contracts (รุ่นร่าง v1)

เป้าหมายคือให้ภาษา/แอปอื่นต่อยอดได้โดยไม่ผูกกับ UI หรือ adapter รายตัว ข้อตกลงเหล่านี้เป็น **สัญญาข้อมูลและ code boundary** ไม่ใช่คำรับรองว่ามี hardware backend หรือ ECU profile พร้อมใช้

## 1. Hardware transport boundary

- Canonical Python interface: `transport/interface.py` (`ECUTransport` plus pure byte-codec exports)
- Canonical language-neutral JSON Schema: `transport/transport_contract.json`; older `transport_contract.schema.json` is a `$ref` alias
- operations: `open(config)`, `send_frame(bytes)`, `read_frame(timeout)`, `wake_kline(profile-defined config)`, `close()`
- transport จัดการ physical I/O/framing ที่สัญญาระบุ; ไม่ตีความ PID/DTC/map, ไม่เลือก ECU profile และไม่ retry command อันตรายเอง
- `wake_kline` รับ mode/baud/address ที่ระบุชัด; ไม่มี universal wake defaults. Backend ต้องแจ้ง unsupported เมื่อทำไม่ได้
- ตอนนี้เป็น interface และ fake test เท่านั้น ไม่มี USB FTDI, Wi-Fi, BLE หรือ J2534 implementation ใหม่ที่พิสูจน์การเชื่อมรถได้. TCP/serial/BLE/CAN adapters ที่มีอยู่แยกกันและแต่ละตัวมีข้อจำกัดตาม README เดิม

ทุก adapter ต้องมี identity/version/platform/capabilities, timeout/error behavior และ lifecycle test ของตัวเองก่อน integration. “เปิดพอร์ตได้” ไม่ได้แปลว่า protocol/ECU ใช้งานได้.

## 2. ECU Profile JSON

- Canonical schema: `../remap_sdk/schemas/ecu_profile.schema.json`
- Candidate: `../remap_sdk/profiles/honda_keihin_64k_candidate.json` (status candidate; ECU IDs/protocol/live tables/checksum blocks remain unknown)
- Offline validation: `../remap_sdk/profile_validator.py`
- Fields include exact vehicle/module identity, ECU part number/MCU/HW/SW/calibration IDs, source/license/hash, transport/interface/baud/wakeup metadata, live table requests and checksum block definitions with evidence status.
- ยังไม่มี profile ที่ยืนยันกับ ECU จริง; candidate Honda ระบุ part number จาก filename only และปล่อย ECU IDs/protocol/wakeup/tables/checksum เป็น unknown/ว่าง. `unassigned/legacy_motorboy_thresholds_unmapped.json` ยังคงเป็นข้อมูลที่ไม่จับคู่รุ่น.
- `remap_sdk/profiles/profile-v1.schema.json`/registry เดิมยังเป็น metadata-only contract อีกตัว; `profile_validator.py` ตรวจ schema additions แบบ offline แยกต่างหาก ยังไม่มี loader ที่นำ profile นี้ไปควบคุม transport.
- Validator มี semantic checks พื้นฐานสำหรับ bounds, overlap, alignment และ duplicate IDs; JSON Schema/profile hash ไม่ได้ยืนยัน source bytes หรือ ECU fitment.

## 3. Pure byte codecs

`core/bytes_codec.py` เป็น implementation หลักของฟังก์ชัน pure รับ `bytes`/คืนค่าพื้นฐาน ไม่มี print, UI, serial, wall-clock หรือ global state; `transport/interface.py` re-export API เดียวกัน: hex conversion, OBD Mode 01 request encoding, PID response decoding (ECT/MAP/RPM/TPS/battery), SAE Mode 03 DTC decoding และ Honda extracted K-Line DTC pair layout.

กรอบข้อมูลต้องชัดเจน: `decode_obd_pid_response` รับ service payload ที่ตัด adapter/CAN headers ออกแล้ว; Honda DTC decoder รับ extracted response-data ไม่ใช่ full K-Line frame และยังไม่ผูก code meanings กับรุ่นรถ. ไม่อ้างว่ารองรับ Honda live table 0x11 decoding—มีแต่ synthetic frame shape vector.

## 4. Raw-frame vectors

`fixtures/raw_frames/honda_kline_vectors.json` มี test vectors ที่ทำขึ้นสังเคราะห์เพื่อทดสอบสูตร/รูปร่างข้อมูล:

- Honda K-Line table IDs 0x11 และ 0x17 (frame shape/checksum arithmetic; ไม่ได้มาจาก ECU)
- generic SAE Mode 03 DTC กับ Honda numeric DTC extracted-payload layout (คนละ code system)
- input/output checksum arithmetic (ไม่ได้ยืนยัน profile ใด)
- clear-DTC ถูกระบุ `unsupported` และไม่มี request bytes เพราะไม่มีคำสั่งตรง target ที่ยืนยัน

ไฟล์ทุก vector ติดป้าย `synthetic_only`; **ไม่มี raw capture จากกล่องจริงในชุดนี้**. ห้ามนำ synthetic bytes ไปส่ง ECU หรือเรียกว่า golden vehicle vector. เมื่อมี raw capture ที่ได้รับอนุญาต ให้เก็บ provenance, ECU identity, adapter, capture direction, protocol framing และ redaction ก่อนแยก directory/status เป็น `captured_unverified`, แล้วให้ reviewer แยกจาก synthetic vectors.

## Test

```sh
python3 -m unittest discover -s motorboy-sdk -p 'test_core_contracts.py' -v
PYTHONPATH=motorboy-sdk python3 -m unittest discover -s motorboy-sdk/tests -p 'test_*.py' -v
python3 -m unittest remap_sdk.test_profile_validator -v
```

การทดสอบนี้ตรวจ codec/contract/schema JSON และ synthetic fixtures เท่านั้น ไม่ได้ทดสอบ adapter จริง, ECUจริง, checksum ของ firmware จริง หรือการทำงานข้าม C++/Go/JavaScript. ก่อนเรียก Core SDK ว่า “พร้อมใช้ 100%” ต้องมี implementation, integration tests, cross-language vectors, hardware evidence, versioning/compatibility policy และ target support matrix เพิ่มเติม.
