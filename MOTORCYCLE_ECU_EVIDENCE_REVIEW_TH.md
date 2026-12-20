# บันทึกตรวจหลักฐานไฟล์ ECU มอเตอร์ไซค์ — repository `sirisakboy/file`

**ตรวจเมื่อ:** 2026-12-20 (UTC)
**ขอบเขต:** ตรวจแบบอ่านอย่างเดียวจาก working tree ของ repository ที่ผู้ใช้ให้มา และเทียบกับไฟล์ที่มีอยู่ใน workspace นี้ ไม่ได้ทดสอบรถ/ECU/อุปกรณ์แฟลช และไม่ได้แก้ไข BIN/XDF ใด ๆ
**แหล่ง:** `https://github.com/sirisakboy/file.git`, HEAD ที่ดึงมาตรวจ `4f10d301a6d4f2d15a34340fc1d8b0a8c3ca72f5` (shallow clone; จึงไม่ใช่ประวัติ commit เต็ม)

## สรุป

ลิงก์นี้มีหลักฐานระดับ repository ว่าคลังมีไฟล์และข้อมูลประกอบสำหรับงาน ECU มอเตอร์ไซค์จริง ไม่ใช่แค่ generic OBD-II: มี BIN/XDF ของ Honda หลายรหัส, BIN และ definitions ของ Delphi MT05, tuning patch/calibration และ log XML ที่ระบุรุ่นรถ/สถานการณ์ใช้งาน ผู้ใช้แจ้งว่าใช้งานในอู่ตั้งแต่ปี 2023; บันทึกนี้คงสถานะดังกล่าวเป็น **คำยืนยันจากผู้ใช้** ไม่ใช่สิ่งที่ git snapshot หรือการทดสอบนี้พิสูจน์วันที่เริ่มใช้งานได้

หลักฐานเหล่านี้เพิ่มน้ำหนักและขอบเขตการศึกษาอย่างมีนัยสำคัญ แต่การมีไฟล์ที่ตั้งชื่อคู่กัน หรือ log ที่ชื่อรุ่นรถ ไม่ได้พิสูจน์ด้วยตัวมันเองว่า BIN เป็นไฟล์เดิมจากรถนั้น, XDF ใช้กับ BIN นั้นได้, map/scale/address semantics ถูกต้อง, checksum ถูกต้อง หรือการเขียนกลับปลอดภัย

## ตรวจพบใน repository ที่ให้มา

- สำเนา shallow ที่ตรวจมีประมาณ 94 MiB และ 692 ไฟล์ใน working tree; `CATALOG.csv` มี 408 แถว (เป็น catalog ที่ไม่ครอบคลุมทั้งหมดของ working tree ตาม scan ด้านล่าง)
- พบ 233 ระเบียน `.bin` และ 116 ระเบียน `.xdf` ใน catalog; `find` ตรวจไฟล์ `.xdf` ตามนามสกุลได้ 213 รายการใน working tree. ความต่างนี้หมายถึง catalog ยังไม่ใช่ inventory ครบถ้วนของไฟล์ XDF ใน snapshot ที่ตรวจ
- มีไฟล์ตัวอย่างคู่ใน `2021 S6/` เช่น `38770-K0F-T01` (Monkey), `38770-K2E-T02` (CT125), `38770-K2J-T01` (110i) ที่มี BIN/XDF ตามชื่อและบางชุดมี log ด้วย
- มีไฟล์ MT05 เช่น `ECU/MT05/FlashMemory/*.bin`, `Firmware_*.definitions`, tuning patches และ `ECU/MT05/LogFiles/*.xml`; `ECU/MT05/Tuning/Patch_3F47DCDB_Kovi 300i compared with Zongshen RX4.xml` parse เป็น XML ได้ และมี driving log ที่ parse เป็น XML ได้เช่นกัน การ parse สำเร็จยืนยันเพียงโครงสร้าง XML ไม่ได้ยืนยันความหมาย/ความถูกต้องของค่าหรือการทดสอบจริง
- ไฟล์ BIN/XDF ใน `2021 S6` ที่สุ่มตรวจมีข้อมูลไบนารี ไม่ใช่ XML ที่อ่านด้วย XML parser ได้ ตัวอย่าง XDF เริ่มด้วยไบต์ `05 22 97...`; จึงไม่ควรนำ XML assumptions จาก XDF อื่นมาใช้กับชุดนี้โดยไม่ระบุโปรแกรม/format version ที่สร้างไฟล์
- ยืนยัน SHA-256 ของไฟล์ MT05 เก่าที่อยู่ทั้งใน repository นี้และ workspace ปัจจุบันตรงกันทุกไบต์ ได้แก่ BIN 5 ไฟล์ และ `.definitions` 3 ไฟล์; `D001703 HT250-2E (for Firmware Benelli TRK251).cal` ก็ตรงกัน การตรงกันเป็นหลักฐาน file identity ระหว่างสองสำเนาเท่านั้น ไม่ใช่การยืนยันแหล่งรถหรือ checksum ECU

## ผลตรวจซ้ำของ workflow ใน repository

เรียก synthetic tests และ read-only scanner ที่มากับ repository (ไม่รันไฟล์ executable จากคลัง):

- `python -m unittest discover -s tests -p 'test_*.py' -v`: **10/10 ผ่าน** เป็น tests ของ scanner/report และ read-only skill contract ไม่ใช่การทดสอบ map decoder, checksum หรือ hardware
- `scripts/ecu_file_forensics.py --root ...`: สแกน 662 ไฟล์สำเร็จและสร้างรายงานชั่วคราวนอก repository
- `scripts/verify_forensics_report.py --report-dir ... --catalog CATALOG.csv`: **ไม่ผ่าน** ที่ `2021 S6/38770-K2E-T02 CT125/38770-K2E-T02.log` — ขนาดใน catalog 198 bytes แต่ working tree 195 bytes; SHA-256 ก็ไม่ตรง (catalog `98f4341e...`, working tree `1a236fc2...`). ยังไม่ทราบสาเหตุ จึงไม่แก้ catalog หรือ source file โดยคาดเดา
- verifier ตรวจว่าทุกแถวใน catalog มีอยู่ในรายงาน แต่ไม่ได้บังคับให้ทุกไฟล์ในรายงานมีแถวใน catalog ดังนั้น 662 ไฟล์ที่สแกนเทียบกับ catalog 408 แถวยังมี coverage gap อย่างน้อย 254 records; ต้องพิจารณาว่าไฟล์ที่เหลือถูกตั้งใจ exclude หรือ catalog ล้าสมัยก่อนเรียกว่า cross-check ครบชุด

**ข้อสรุปด้านหลักฐาน:** scanner และ synthetic tests เป็นประโยชน์ด้าน inventory/integrity แบบจำกัด แต่ผล verifier ที่ล้มเหลวและ coverage gap ทำให้ยังอ้างไม่ได้ว่า catalog ปัจจุบัน reconcile กับ snapshot ทั้งหมดแล้ว

## สิ่งที่ยังไม่ยืนยัน — ต้องแยกจากข้อเท็จจริงด้านบน

1. ความแท้/ที่มาทางกายภาพของ BIN แต่ละไฟล์ และว่า dump มาจาก ECU/รถ/รุ่น/ตลาดใด
2. XDF แต่ละไฟล์อ่านรูปแบบได้ด้วยโปรแกรม/รุ่นใด, XDF รุ่นนั้นจับคู่กับ BIN ใด, และความหมายของ address ที่เป็น file offset, ECU address, base offset, banked address หรือ logical region
3. ความยาว region, endian, bit layout, scaling, units, axis/data span และ map semantics ของแต่ละ definition
4. checksum algorithm, checksum storage address, coverage range, endian, seed/variant และ known-good test vectors สำหรับแต่ละ ECU family/firmware
5. ความสัมพันธ์ของ `.definitions`, `.cal`, patch XML และ BIN ตลอดจนผลว่าไฟล์ modified/stock หรือใช้งานร่วมกันได้
6. การ verify ด้วย ECU จริง, bench/vehicle test, read-back หลังเขียน หรือผลด้านความปลอดภัย

## ลำดับงานที่แนะนำ

1. รักษาไฟล์ต้นฉบับแบบ read-only; ทำ manifest ใหม่ด้วย path, bytes, SHA-256 และ snapshot commit ก่อนวิเคราะห์ต่อ
2. ซ่อม/อธิบาย catalog discrepancy จาก log โดยหา revision/source ที่ถูกต้อง และทำให้ verifier ตรวจ coverage ทั้งสองทิศทาง พร้อมระบุ exclusion อย่างชัดเจน
3. จัดกลุ่ม XDF ตาม format/version และหาเอกสารผู้ผลิตโปรแกรม/format ก่อน parse; แยก proprietary binary XDF ออกจาก XML XDF
4. ทำ cross-reference แบบ candidate-only ระหว่างชื่อ part number, BIN header/identifier ที่ตรวจได้, XDF metadata, `.definitions`, `.cal` และ log; ห้ามจับคู่ด้วยชื่อไฟล์อย่างเดียว
5. วิเคราะห์ offsets/ranges โดยมี test fixture สังเคราะห์และบันทึก address origin; ตรวจ bounds และป้องกัน overflow ก่อนคิดถึงการแก้ค่า
6. ตรวจ checksum แยกต่อ firmware ด้วย implementation ที่มี provenance และ known-good vectors หลายตัว; ห้ามเขียน checksum algorithm จากการเดาหรือชื่อใน metadata
7. ขอหลักฐานจากผู้ใช้/ผู้ดูแลคลังที่เชื่อมไฟล์กับอุปกรณ์จริง (เช่น provenance note/รุ่นโปรแกรม/วิธี dump/ECU ID) และแยก bench validation ออกจาก vehicle validation

**ขอบเขต SDK:** `motorboy-sdk` ที่มีใน workspace ปัจจุบันยังเป็นโค้ด diagnostic/OBD แบบทั่วไป และไม่ควรถูกเรียกว่า motorcycle ECU map/flash support เพียงเพราะ repository นี้มีไฟล์มอเตอร์ไซค์จริง การทำ profile หรือ editor ต้องรอการตรวจหลักฐานระดับรุ่น ECU/firmware ตามรายการข้างต้น
