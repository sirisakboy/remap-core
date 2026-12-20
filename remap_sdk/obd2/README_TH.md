# Generic OBD-II decoder — read-only foundation

โมดูลนี้เป็นการสกัดออกจากแนวคิดใน `motorboy-sdk` แล้วเขียนเป็น pure Python decoder ที่ไม่ผูกกับ serial, ELM327, รถ หรือ adapter ใด ๆ. ยังไม่ใช่ transport หรือ SDK ที่เชื่อมรถจริง.

## รองรับในรุ่นเริ่มต้น

- parse ELM headerless hex response (มี/ไม่มีช่องว่าง, prompt `>`, และ `SEARCHING...`)
- supported PID bitmap ของ Mode 01 (`00`, `20`, `40`, `60`, `80`, `A0`, `C0`)
- Mode 01 PID `05` coolant temperature, `0B` MAP, `0C` RPM, `11` throttle position และ `42` control-module voltage
- Mode 03 generic DTC decode และ padding `00 00`
- typed `DecodeError` เมื่อ response ไม่ครบ, negative, service/PID ไม่ตรง หรือยังไม่รองรับ

## ข้อจำกัดชัดเจน

- ไม่ทำ serial/Bluetooth/CAN I/O, ISO-TP, CAN header stripping, multi-ECU arbitration, OEM PIDs, KWP/UDS, Mode 04 clear-DTC, programming หรือ flashing.
- Response ต้องเป็น ELM hex แบบ headerless; response มี CAN headers/ISO-TP ต้องจัด framing ใน transport/protocol layer ก่อน และห้ามเดา trim จาก byte pattern.
- รองรับเฉพาะ PID ที่ระบุในตาราง; PID อื่นคืน error ไม่คืนค่า raw ปลอมเป็น measurement.
- DTC แสดงรหัสมาตรฐานเท่านั้น; การแปลความหมาย/แนวทางซ่อมต้องมาจาก profile/เอกสารที่ตรงรถและไม่อยู่ในโมดูล decoder นี้.
- ไม่มีการตรวจว่า ECU คันจริงรองรับ PID; client ต้องอ่าน supported bitmap ก่อน request PID.

## ตัวอย่าง (ข้อมูลจำลอง)

```python
from remap_sdk.obd2 import decode_pid_response, decode_dtc_response

rpm = decode_pid_response("41 0C 1A F8", pid=0x0C)
print(rpm.value, rpm.unit)  # 1726.0 rpm
print(decode_dtc_response("43 01 33 00 00"))  # ('P0133',)
```

รันทดสอบจาก root:

```sh
python -m unittest remap_sdk.obd2.test_decoder -v
```

ใช้ synthetic protocol responses เท่านั้น; ไม่มี hardware test.
