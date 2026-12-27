# Remap SDK CLI — เริ่มทดสอบแบบ offline

สำหรับ ECU profile schema additions, Honda candidate และคำสั่ง validator offline ดู [`../README_ADDITIONS.md`](../README_ADDITIONS.md). ตัวอย่างนี้เป็น `candidate` จาก filename label เท่านั้น; validation ไม่ใช่การยืนยัน fitment หรือ hardware support.

ทุกคำสั่งด้านล่างทำงานกับไฟล์/ข้อความที่ผู้ใช้ป้อนเท่านั้น **ไม่เชื่อมต่อรถหรืออะแดปเตอร์**.

รันจาก repository root ได้เลยโดยไม่ต้องติดตั้งแพ็กเกจ:

```sh
python -m remap_sdk --help
```

## 1. ตรวจ/สร้าง map-definition package

รองรับเฉพาะ definitions: `.xdf`, `.a2l`, `.dam`, `.kp`, `.json`, `.yaml`, `.yml`; ปฏิเสธ BIN/ROM/firmware/executable.

```sh
python -m remap_sdk package create \
  --id sample-definition-v1 \
  --source "local authorized example" \
  --license "license label to review" \
  --output /tmp/sample.remappack \
  path/to/definition.xdf

python -m remap_sdk package verify /tmp/sample.remappack
```

แพ็คมีสถานะ `candidate`; verifier ตรวจ archive paths, sizes และ SHA-256 โดยไม่ extract. Hash ไม่ใช่ signature และไม่ยืนยันสิทธิ์หรือความเข้ากันได้กับรถ.

## 2. ตรวจและจับคู่ profile metadata

```sh
python -m remap_sdk profile validate path/to/profile.json
python -m remap_sdk profile list path/to/profiles/
python -m remap_sdk profile resolve path/to/profiles/ --identity identity.json
```

`identity.json` เป็น JSON object ที่มี fields ตาม profile เช่น `make`, `model`, `module`, `year`, `ecu_part_number`, `hardware_id`, `software_id`, `calibration_id`. Exit code สำหรับ resolve: `0=exact metadata match`, `2=unknown/incomplete`, `3=ambiguous`; `exact` ไม่ได้แปลว่า ECU support verified. Registry v1 ปฏิเสธ `read_only_verified` และ `write_verified`.

## 3. Decode generic OBD response ตัวอย่าง

```sh
python -m remap_sdk obd supported --response "41 00 10 10 00 00"
python -m remap_sdk obd pid --pid 0x0C --response "41 0C 1A F8"
python -m remap_sdk obd dtc --response "43 01 33 00 00"
```

ใช้ ELM headerless hex ที่จำลอง/บันทึกมาเท่านั้น; ไม่เปิด serial/CAN connection และไม่ส่ง Mode 04 clear-DTC.

## Tests

```sh
python -m unittest discover -s tools -p 'test_*.py' -v
python -m unittest remap_sdk.obd2.test_decoder -v
python -m unittest remap_sdk.profiles.test_registry -v
python -m unittest remap_sdk.map_package.test_package -v
python -m unittest remap_sdk.test_cli -v
```

CAN/IP sidecar tests แยกใน `ecu_tuner_core_pack/` และต้องติดตั้ง `pytest` กับ dependency ตามคู่มือใน `SANDBOX_IMPLEMENTATION_PLAN_TH.md`.
