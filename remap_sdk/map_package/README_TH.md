# Offline map-definition package v1

สร้างแพ็ค deterministic สำหรับ **ไฟล์นิยาม/เอกสาร map เท่านั้น** เช่น `.xdf`, `.a2l`, `.dam`, `.kp`, `.json`, `.yaml`, `.yml`; ไม่รับ `.bin`, `.rom`, `.hex`, executable, driver หรือ firmware. Output เป็น ZIP (`.remappack`) ที่มี `manifest.json` และไฟล์ definitions ที่อ้างใน manifest.

## ตัวอย่าง

```python
from remap_sdk.map_package import build_package, verify_package

package = build_package(
    ["my-map.xdf"], "out/my-profile.remappack",
    package_id="my-ecu-map-v1",
    source="authorized source reference",
    license_id="GPL-3.0-or-later",
)
manifest = verify_package(package)
print(manifest["package_status"])  # candidate
```

- Output เป็นไฟล์ใหม่; ถ้ามีอยู่แล้วจะไม่ overwrite.
- ชื่อไฟล์ใน package เป็น basename; ชื่อซ้ำให้ error แทนการเขียนทับ.
- Manifest เก็บ SHA-256/size ของ definitions, source และ license label; ZIP metadata ถูกตรึงเพื่อสร้าง bytes ซ้ำได้.
- Verifier ตรวจ path traversal, duplicate entries/JSON keys, symlink/special files, unsupported extension, size bounds และ SHA-256 โดยไม่ extract ไฟล์.
- ทุก package ถูกระบุ `candidate`; ไม่มี API สำหรับแก้ bytes, checksum correction, write หรือ flash.

**ข้อจำกัด:** hash ยืนยันเพียงความสอดคล้องของข้อมูลในแพ็ค ไม่ได้ยืนยันผู้สร้าง/ลายเซ็น, สิทธิ์แจกจ่าย, ความถูกต้องของ map, ECU exact-match หรือ checksum. Source/license เป็นข้อความที่ผู้เรียกใส่; ต้องทำ legal/provenance review แยก. การสร้าง package ไม่ได้ parse หรือ validate XDF/A2L semantics; เชื่อม XDFKIT parser หลัง Go toolchain/CI พร้อม.

ทดสอบด้วย synthetic definitions เท่านั้น:

```sh
python -m unittest remap_sdk.map_package.test_package -v
```
