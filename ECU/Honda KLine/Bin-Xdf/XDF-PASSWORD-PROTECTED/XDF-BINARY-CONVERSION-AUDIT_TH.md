# ผลตรวจไฟล์ XDF binary และความพร้อมแปลงเป็น XML

ตรวจแบบอ่านอย่างเดียว ณ 2026-12-20 จาก `ECU/Honda KLine/Bin-Xdf/` และ source/docs ของ XDFKIT-TH

## ผลตรวจรูปแบบ

- ตรวจไฟล์นามสกุล `.xdf` ทั้งหมด 213 ไฟล์: XML ที่ parse ได้ 24 ไฟล์; non-XML/opaque binary 189 ไฟล์
- โฟลเดอร์ `XDF-PASSWORD-PROTECTED/` มีสำเนา 94 ไฟล์และ catalog 94 แถว ทั้ง 94 สำเนาเป็น non-XML
- header ของตัวอย่าง binary ขึ้นต้น `05 22 97 00 ...`; ตรวจ zlib/gzip/lzma signature/decompression แบบมาตรฐานไม่ผ่าน จึงยังระบุไม่ได้ว่าเป็น container, compression, encryption, หรือ proprietary encoding รูปแบบใด
- เอกสารเดิมบันทึกว่า TunerPro RT v5 แสดง password prompt ตอน `Save XDF As...` ของ 94 ไฟล์ แต่ไม่มีการทดลองรหัสกับไฟล์ใด สถานะใน CSV คือ prompt observed เท่านั้น ไม่ใช่ password accepted, ไม่ระบุชนิด open/edit protection และไม่ยืนยันว่าไฟล์ถูกเข้ารหัสทั้งก้อน
- `PASSWORD-0-94.txt` มี candidate mapping ครอบคลุมเลขไฟล์ 1–49 เท่านั้น (รวมช่วงที่เขียนเป็น range); รายการ 50–94 ยังไม่มี mapping ในไฟล์นี้ ค่ารหัสไม่ถูกคัดลอกเข้ารายงานนี้
- ตรวจ hash จาก catalog เทียบ source และสำเนา: สำเนา 94/94 ตรง hash ที่ catalog ระบุ; source ตรง 93/94. รายการหมายเลข 8 มี source ขนาด 25,593 bytes / SHA-256 `2f35bad3f47955b73ab2f82a3722e0997dd3aed1a7223eef20a18e8452b6c26a` แต่ catalog และสำเนาอ้าง hash `08fcb1ed29e983e164d012859e05eff1b686dcd3498e3cbab0b21b7071d21da3` และสำเนามีขนาด 26,427 bytes. ยังไม่ทราบว่า source ถูกแก้ภายหลังหรือ catalog บันทึกคนละ revision; ไม่แก้/แทนที่ไฟล์

## ความสามารถของเครื่องมือที่มี

XDFKIT-TH ระบุเองว่าอ่าน `.xdf` ที่ไม่ใช่ TunerPro XML ไม่ได้ และใน environment นี้ไม่มี Go compiler/build ของ XDFKIT ให้ทดสอบกับ binary เหล่านี้ ดังนั้น MotorBoy bridge ที่ทำไว้จะไม่แปลง 189 ไฟล์กลุ่มนี้ได้ การใช้ `strings` หรือแปลง bytes แบบเดาไม่สามารถสร้าง table definitions ที่ถูกต้องได้

## ข้อสรุปและขั้นตอนที่ปลอดภัย

- ยังไม่มีไฟล์ใดถูกแปลงหรือเขียนทับ และไม่มีรหัสถูกใช้/ทดสอบ
- ไม่ทำ brute-force, bypass password, หรือเขียนตัวถอด protection จากรูปแบบที่เดา
- หากมีสิทธิ์ใช้งานไฟล์ ให้เปิด/ส่งออกผ่าน TunerPro RT รุ่นที่รองรับ โดยใช้ credential ที่เจ้าของไฟล์ให้มา และ export ไปโฟลเดอร์ใหม่เป็น XML; เก็บ original ไว้เป็น read-only
- หลังได้ XML แล้ว ตรวจ XML parse, จำนวน map, source filename, SHA-256, metadata และ compare กับ paired BIN แบบ offline; XDFKIT-TH ใช้ตรวจ XML ที่อ่านได้ภายหลังได้
- ผลการ parse/export ไม่ยืนยันว่า XDF จับคู่ BIN/ECU ได้จริง และไม่ทำให้ไฟล์เหล่านี้กลายเป็นโปรไฟล์ PCX160/K1ZG
