# remap-core SDK additions — วิธีติดตั้งและทดสอบ

เอกสารนี้อธิบาย additions ที่วางลงใน working tree นี้โดยตรง ไม่ได้อาศัย ZIP ภายนอกหรือเพิ่ม dependency ภายนอก

## ไฟล์ที่เพิ่ม

```text
remap_sdk/
├── schemas/ecu_profile.schema.json
├── profiles/honda_keihin_64k_candidate.json
├── profile_validator.py
└── test_profile_validator.py
motorboy-sdk/
├── fixtures/raw_frames/honda_kline_vectors.json
├── transport/transport_contract.json
├── transport/interface.py
└── tests/test_vectors_and_transport.py
```

## ทดสอบ

ใช้ Python 3.10+ จาก repository root; ไม่ต้องต่อ ECU และไม่ต้องติดตั้ง package เพิ่ม:

```sh
python3 -m remap_sdk.profile_validator \
  remap_sdk/profiles/honda_keihin_64k_candidate.json

python3 -m unittest remap_sdk.test_profile_validator -v
PYTHONPATH=motorboy-sdk python3 -m unittest discover \
  -s motorboy-sdk/tests -p 'test_*.py' -v
```

`profile_validator.py` ตรวจ JSON/field types/enums/hex formats, ROM bounds และ checksum range overlap แบบ offline. SHA-256 ถูกตรวจรูปแบบเท่านั้น ไม่ได้ดึง source มา verify; validation ไม่ยืนยันว่ารถ/ECU/ไฟล์เข้ากันได้ และไม่สร้าง hardware capability.

## สถานะ Honda candidate

`honda_keihin_64k_candidate.json` ใช้ `38770-K26-B02` ตามชื่อ XDF ในคลัง, ขนาด 65,536 bytes ตาม BIN ที่อยู่ในโฟลเดอร์ candidate. `part_number_evidence` ถูกตั้งเป็น `filename_only`; ECU manufacturer/family, ECU IDs, ปี/ตลาดที่แน่นอน, protocol, baud/wakeup, live table decoder และ checksum blocks ยังไม่มีหลักฐานพอ จึงคงเป็น `candidate` และ arrays ว่าง. ชื่อ “Keihin” เป็น label ที่ยังไม่ยืนยัน ไม่ใช่ข้อสรุปผู้ผลิตกล่อง.

## Raw frame vectors

`honda_kline_vectors.json` มี table IDs 0x11/0x17, payload layout DTC, generic SAE Mode 03 และ checksum arithmetic ที่ติดป้าย `synthetic_only`. Bytes เหล่านี้สร้างขึ้นเพื่อทดสอบ parsing/checksum shape ไม่ใช่ capture จริงและห้ามส่งให้ ECU. ไม่มี clear-DTC command bytes เพราะยังไม่มี target-specific คำสั่งที่ยืนยัน; fixture ระบุ operation ดังกล่าวเป็น unsupported แทนการแต่ง frame ขึ้นเอง.

## ข้อจำกัด

- `ECUTransport` เป็น Python Protocol/fake-tested interface ไม่มี implementation สำหรับ ESP8266/ESP32/FTDI/serial/BLE/Wi-Fi/J2534.
- `transport_contract.json` และ profile schema เป็น contract shape; transport/profile runtime integration ยังเป็นงานต่อไป.
- Pure byte functions เป็น decoder reference ใน Python; ยังไม่มี generated C++/Go/JavaScript binding หรือ cross-language conformance suite.
- Synthetic vectors ทดสอบรูปแบบข้อมูล ไม่ได้ทดสอบ ECU จริง, adapter, checksum firmware, clear/read command semantics หรือการกู้คืนหลังเขียนล้มเหลว.
- ห้ามนำสถานะ `candidate` ไปใช้ auto-select profile, checksum repair, clear, write หรือ flash.
