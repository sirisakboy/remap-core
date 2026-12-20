# ส่งต่องาน: สิ่งที่ยังทำไม่ได้ใน Sandbox

**สถานะล่าสุด:** 20 ธ.ค. 2026 (UTC)  
**Branch:** `arena/50a3d2c5-remap-core`  
**ฐาน:** `c687393ca43c6306dc9bba6f2a13c636da4c5ca3` (`main`)  
**ขอบเขต:** บันทึกสิ่งที่ตรวจแล้ว ข้อจำกัด และขั้นตอนที่ผู้ดูแล/ผู้มีสิทธิ์ต้องทำต่อ ไม่ถือเป็นการยืนยันว่ารายการทั้งหมดเสร็จสิ้น

## 1. Dependabot alerts — ต้องให้สิทธิ์ GitHub เพิ่ม

ก่อนหน้านี้ GitHub แจ้งว่ามีช่องโหว่บน default branch 3 รายการ (ปานกลาง 2, ต่ำ 1) แต่ sandbox ไม่สามารถอ่านรายละเอียด alert ได้:

- `gh api repos/sirisakboy/remap-core/dependabot/alerts?state=open` ตอบ `403 Resource not accessible by integration` โดย API ระบุว่าต้องมีสิทธิ์อ่าน `vulnerability_alerts`.
- จึงยังไม่ทราบแพ็กเกจ/รุ่น/manifest ที่ได้รับผลกระทบ และ **ไม่ได้เปลี่ยนรุ่น dependency แบบคาดเดา**.
- ตรวจ dependency ที่เข้าถึงได้บางส่วนแล้ว: `npm audit` ใน `map-bin-xdf-code/XDFKIT-TH/app/frontend` รายงาน 0 ช่องโหว่จาก dependency tree 125 รายการ; `pip-audit` กับ constraints ใน `ecu_tuner_core_pack/dependencies/ble-serial-3.0.0/requirements.txt` ไม่พบช่องโหว่ที่รู้จัก ณ เวลาที่สแกน ข้อสรุปเหล่านี้ไม่ครอบคลุม Go/Rust และ requirement ดังกล่าวไม่ได้ล็อกเวอร์ชันตายตัว.
- สภาพแวดล้อมไม่มี Go/Rust compiler, `govulncheck`, `cargo-audit` หรือ scanner เทียบเท่า จึงยังตรวจ `go.mod/go.sum` และ `Cargo.lock` ด้วยเครื่องมือ ecosystem ไม่ได้.

**ขั้นตอนส่งต่อ:** ผู้ดูแล repository ให้เชื่อมต่อ GitHub ใน Arena ใหม่/อนุญาต integration ให้อ่าน Dependabot security alerts (`vulnerability_alerts:read`) แล้วตรวจ alert ทั้ง 3 รายการ ระบุ package, manifest, vulnerable range, patched version, reachability และผลกระทบก่อนแก้ไข จากนั้นรันทดสอบ build/test ของแต่ละ ecosystem และตรวจ alerts ซ้ำจนปิดได้ ห้ามยกระดับรุ่นทั้งชุดโดยไม่ตรวจ compatibility.

## 2. ตรวจ PDF ใน Google Drive — ยังไม่ยืนยันครบ 50 ไฟล์

- การค้นหาและอ่าน PDF เคยได้ผลไม่ครบ/ถูกตัดทอน และมีเอกสารบางรายการเกินขีดจำกัด extraction 25 MB; รายการภาพสแกนไม่มีข้อความให้สกัด.
- ผลล่าสุดที่เพิ่มเข้ารายงานเป็นการอ่านเพิ่ม 7 ไฟล์แบบไม่ซ้ำ แต่บางไฟล์อ่านได้เพียงบางส่วน/ไม่มี text layer จึง **ไม่ได้ยืนยันว่าอ่านครบ 50 ไฟล์หรือครบทุกหน้า**.
- การทำ OCR หรือการตรวจภาพหน้าจริงจากไฟล์ Drive ทำต่อไม่ได้ด้วยเครื่องมือที่มีในรอบนั้น. ห้ามเติมสรุปจากชื่อไฟล์หรือข้อความที่ขาดหาย.
- ดู `docs/drive-pdf-research-update.md` สำหรับหลักฐาน ข้อจำกัด และรายการที่ต้องตรวจต้นฉบับ.

**ขั้นตอนส่งต่อ:** ใช้ Drive export/download หรือ OCR ที่องค์กรอนุมัติ แบ่งไฟล์เป็นหน้า/ชุดเล็ก ตรวจตัวตนไฟล์ด้วย ID และนับเฉพาะไฟล์ไม่ซ้ำ บันทึกสถานะรายไฟล์: อ่านครบ, partial/truncated, OCR needed, หรือ unreadable พร้อมจำนวนหน้าที่ตรวจได้ หลีกเลี่ยงการส่งออก/บันทึกค่าลับลงรายงาน.

## 3. ความลับใน PDF บัญชีเทรด

PDF แจ้งเปิดบัญชีที่ถูกอ่านพบมีข้อมูลรับรองเป็นข้อความธรรมดาและถูกย้ายไป Google Drive โฟลเดอร์ `.` ตามคำสั่งผู้ใช้แล้ว ตรวจสิทธิ์ตรงของโฟลเดอร์พบเพียงเจ้าของในขณะตรวจ แต่การย้ายไม่ได้ลบค่าลับจาก PDF หรือสำเนาอื่น และยังไม่มีหลักฐานว่าผู้ใช้เปลี่ยนรหัสผ่านแล้ว.

**ขั้นตอนส่งต่อเร่งด่วน:** เจ้าของบัญชีเปลี่ยนรหัสผ่านผ่านเว็บไซต์/แอปทางการของโบรกเกอร์ ตรวจหรือยกเลิก sessions/tokens ถ้าทำได้ และตรวจประวัติการเข้าสู่ระบบ ห้ามคัดลอกรหัสผ่านหรือเลขบัญชีลงเอกสารส่งต่องาน/issue/แชต. Agent ไม่สามารถเปลี่ยนรหัสผ่านโบรกเกอร์แทนเจ้าของบัญชี.

## 4. Hardware / protocol validation

- ไม่มีรถจริง, ECU, adapter หรือ bench rig ให้ทดสอบใน sandbox; ผลการทดสอบ ELM327/K-Line เป็น fixture/fake เท่านั้น.
- PCX160 K1ZG ยังเป็น `UNKNOWN`; ไม่มีการอนุมานจาก PCX125. การค้นหา DTC จากเอกสารรองไม่ได้พิสูจน์ว่าใช้กับรถรุ่น/ปี/ECU ใด.
- XDFKIT bridge ทำงานผ่าน subprocess และไม่ใช่ OS sandbox; ต้องใช้ executable ที่เชื่อถือได้. การ parse XDF ไม่ยืนยัน compatibility, checksum หรือความปลอดภัยของ calibration.
- ไม่มีการให้สิทธิ์/ทดสอบ ECU writes หรือ flashing และไม่ควรทดสอบคำสั่งเขียนบนรถ.

**ขั้นตอนส่งต่อ:** ผู้เชี่ยวชาญที่ได้รับอนุญาตทดสอบใน bench ที่จำกัดกระแสและใช้ ECU/model/year/part number ตรงกัน เก็บ known-good captures พร้อม provenance ตรวจ framing/checksum และเริ่มจาก read-only; ทำการทดสอบกับรถเมื่อมีคู่มือ OEM และแผน rollback/ความปลอดภัยครบถ้วนเท่านั้น.

## 5. Repository และความปลอดภัยก่อนเผยแพร่

- Repository เป็น public. มีไฟล์ใน repository ที่ชื่อเกี่ยวกับ XDF/password-protected อยู่แล้ว; รายงานฉบับก่อนระบุว่ามี catalog/password-related metadata. ยังไม่ได้ตรวจความเหมาะสมด้านสิทธิ์การเผยแพร่/ลิขสิทธิ์/ประวัติ Git อย่างครบถ้วน.
- การสแกนรูปแบบ key/password ทั่วไปไม่พบ match ในไฟล์ที่เพิ่มรอบก่อน แต่การสแกนดังกล่าวไม่รับประกันว่าไม่มี secret หรือข้อมูล proprietary. การลบไฟล์จาก working tree ไม่ได้ลบประวัติ Git.

**ขั้นตอนส่งต่อ:** ผู้ดูแล repository ตรวจสิทธิ์เผยแพร่ XDF/BIN, catalog และ password-related material รวมถึง Git history และเปิดเผยเฉพาะไฟล์ที่ได้รับอนุญาต หากพบ secret จริงให้ revoke/rotate ก่อน แล้วใช้ขั้นตอน purge history ที่ GitHub อนุมัติ (การ rewrite history กระทบ collaborator จึงไม่ทำเองในงานนี้).

## เอกสารอ้างอิงใน workspace

- `docs/drive-pdf-research-update.md` — สรุปผลศึกษา PDF และข้อจำกัดการสกัด.
- `docs/full-test-code-review.md` — ผล test/code review และความเสี่ยงคงเหลือของ SDK/CLI.
- `motorboy-sdk/PCX160_K1ZG-N21_PILOT_TEST.md` — สถานะการทดสอบ pilot ที่ยังไม่ผ่านการยืนยันกับฮาร์ดแวร์.
