# Profile registry v1 (metadata-only)

Registry นี้รับ profile JSON, ตรวจโครงสร้าง/field bounds, ป้องกัน ID ซ้ำ และเปรียบเทียบ identity แบบ exact normalized string matching เท่านั้น. ไม่เชื่อม hardware, ไม่ตรวจรถจริง, ไม่ parse XDF, ไม่คำนวณ checksum และไม่เปิด write/flash.

## กติกา identity

- ต้องมี make/model/module และ exact ECU part number ใน profile; อาจเพิ่ม HW/SW/calibration ID, year และ region.
- Resolver คืน `exact`, `ambiguous` หรือ `unknown` พร้อม evidence และ missing fields. ค่า `exact` หมายถึง metadata ทุก field ของ profile ตรงกันเท่านั้น—not vehicle support validation.
- ถ้าข้อมูลที่ profile ต้องใช้ยังขาด จะคืน unknown และระบุ fields ที่ขาด. ไม่มี fuzzy match, wildcard หรือ fallback.
- Exact match กับ status `candidate` ยังคงเป็น candidate; `Resolution.profile.status` แยกจาก `Resolution.status`.

## สถานะ/operations ที่รับใน v1

- `reference_only` และ `candidate`: อนุญาต metadata operation `identify` เท่านั้น.
- `offline_format_verified`: อนุญาต `identify` และ `edit_offline` เป็น metadata ที่ downstream ต้อง gate เอง.
- `read_only_verified` และ `write_verified` ถูกปฏิเสธใน v1 เพราะยังไม่มี signed reviewer-evidence workflow.
- `read_live_data`, `read_dtc`, `read_calibration`, `verify_checksum`, `write`, `erase`, `flash`, security/bypass operations ยังไม่ถูก profile registry นี้เปิดใช้งาน.

`provenance.content_sha256` ถูกตรวจเฉพาะรูปแบบ 64 lowercase hex; v1 **ยังไม่ตรวจ digest กับ map file/package** และไม่มี signature verification. Source/license เป็น self-declared metadata, ไม่ใช่ license audit. Profiles ใน registry อยู่นอก trust boundary จนกว่าจะเพิ่ม manifest/signature, reviewer attestations และ content-addressed package verification.

## ตัวอย่างเรียก

```python
from remap_sdk.profiles import ProfileRegistry

registry = ProfileRegistry.from_directory("profiles")
result = registry.resolve({
    "make": "Honda", "model": "Example", "module": "engine_ecu",
    "ecu_part_number": "12345-ABC-000", "hardware_id": "HW-01",
})
print(result.status, result.candidates, result.missing_fields)
```

รัน tests: `python -m unittest remap_sdk.profiles.test_registry -v`. Tests ใช้ synthetic metadata เท่านั้น.
