# remap-core

คลังซอร์ส โค้ดทดลอง เอกสาร และข้อมูลอ้างอิงด้าน ECU/OBD สำหรับงานวิเคราะห์และพัฒนาต่อ ไม่ใช่โปรแกรมเดียวที่รองรับรถทุกรุ่น และเนื้อหาแต่ละโฟลเดอร์มีระดับความพร้อมต่างกัน ตั้งแต่ตัวอย่าง/legacy ไปจนถึงเครื่องมือที่มีชุดทดสอบจำลอง

> **สำคัญ:** การมีไฟล์ BIN/XDF, protocol code หรือเครื่องมือเขียนใน repository ไม่ได้แปลว่ารองรับ ECU ของคุณอย่างปลอดภัย การตรวจ checksum ไม่ได้ยืนยันความถูกต้องของ firmware และชื่อรุ่นรถ/ขนาดไฟล์อย่างเดียวใช้ยืนยัน ECU หรือ calibration ไม่ได้ ตรวจหมายเลข ECU/MCU/ซอฟต์แวร์และเอกสารให้ตรงก่อนใช้งานกับฮาร์ดแวร์จริง

## เริ่มตรงนี้

| ต้องการ | เริ่มอ่าน/เปิด |
|---|---|
| ดูภาพรวม repository และตำแหน่งไฟล์ | README นี้ |
| ดูแผนภาพรวม การประเมินโค้ด และข้อจำกัด | [`FULL_CODE_REVIEW_AND_ROADMAP_TH.md`](FULL_CODE_REVIEW_AND_ROADMAP_TH.md) |
| ประเมินความพร้อมซอฟต์แวร์และช่องว่างแยกตามค่าย/ตระกูล ECU | [`docs/vendor-readiness-th.md`](docs/vendor-readiness-th.md) |
| เลือกสิ่งที่ควรต่อยอดใน ECU Tuner pack | [`ecu_tuner_core_pack/START_HERE_TH.md`](ecu_tuner_core_pack/START_HERE_TH.md) |
| ใช้ MotorBoy CLI แบบ sandbox/fake | [`motorboy-sdk/README.md`](motorboy-sdk/README.md) |
| ดู Core SDK contracts, profile schema, byte codecs และ test vectors | [`motorboy-sdk/CORE_CONTRACTS_TH.md`](motorboy-sdk/CORE_CONTRACTS_TH.md) |
| ติดตั้ง/ทดสอบ SDK additions | [`README_ADDITIONS.md`](README_ADDITIONS.md) |
| ใช้ Remap SDK แบบ offline | [`remap_sdk/README_TH.md`](remap_sdk/README_TH.md) |
| เข้าใจ release/version/edition | [`docs/remap-core-v4.5.md`](docs/remap-core-v4.5.md) |
| ตรวจ checksum offline ด้วย definitions ที่กำหนดเอง | [`tools/honda_checksum.py`](tools/honda_checksum.py), [`docs/honda-checksum-protocol-th.md`](docs/honda-checksum-protocol-th.md) |
| ตรวจหลาย block ผ่านหน้า review ใน XDFKIT-TH | [`map-bin-xdf-code/XDFKIT-TH/app/frontend/flash.html`](map-bin-xdf-code/XDFKIT-TH/app/frontend/flash.html) |
| ดูบัญชีไฟล์ที่สร้างไว้ | [`FILE_CATALOG.csv`](FILE_CATALOG.csv), [`FILE_CATALOG.json`](FILE_CATALOG.json) |

## โครงสร้างหลัก: มีอะไรและอยู่ path ไหน

### เครื่องมือและไลบรารีที่พัฒนาใน repository

| Path | มีอะไร | ขอบเขต/สถานะ |
|---|---|---|
| [`motorboy-sdk/`](motorboy-sdk/README.md) | Python และ Node.js CLI/core สำหรับ decode generic SAE OBD-II response, Honda K-Line DTC payload บางส่วน, profile metadata, fake transport และ XDFKIT bridge | Prototype แบบ read-oriented/offline เป็นหลัก; ไม่ใช่ ECU flasher ทั่วไป และไม่มี vehicle support ที่ยืนยันครอบคลุม |
| [`remap_sdk/`](remap_sdk/README_TH.md) | Python CLI สำหรับ validate profile metadata, สร้าง/ตรวจ map-definition package และ decode ข้อมูล OBD แบบ offline | ไม่เชื่อมต่อ ECU, ไม่เขียน ROM และการ match profile ไม่ใช่การรับรองความเข้ากันได้ |
| [`tools/`](tools/) | repository utility เช่น catalog, version validator และ checksum utility | `honda_checksum.py` ต้องระบุ range/offset/algorithm/endian เอง; ไม่ตรวจจับรุ่น/ตำแหน่ง checksum อัตโนมัติ และไม่สั่งแฟลช |
| [`ecu_tuner_core_pack/`](ecu_tuner_core_pack/README_TH.md) | curated source, sidecar contracts, transport references, vehicle-profile candidates, dependency snapshots และ review เอกสาร | ชุดคัดเพื่อศึกษา/ต่อยอด ไม่ใช่ SDK สำเร็จรูป; hardware adapter ส่วนใหญ่ยังไม่ได้ทดสอบกับ ECU จริง |
| [`eculib/`](eculib/) | legacy Python Honda/K-Line และเครื่องมือ/ไฟล์สำหรับ reverse engineering R8C | โค้ดเก่าและมี hardware coupling; ห้ามเหมารวมว่าใช้กับ ECU Honda ทุกรุ่น |

### โครงการภายใต้ `map-bin-xdf-code/`

| Path | ขอบเขต |
|---|---|
| [`map-bin-xdf-code/XDFKIT-TH/`](map-bin-xdf-code/XDFKIT-TH/README.md) | แอป Go/Wails + React สำหรับแปลง/ตรวจสอบ definition formats และสำรวจ maps แบบ offline; `app/frontend/flash.html` เป็น checksum review page แยกสำหรับหลาย block |
| [`map-bin-xdf-code/TunerPro-HondaECU/`](map-bin-xdf-code/TunerPro-HondaECU/README.md) | TunerPro plug-in/เครื่องมือ Honda K-Line รุ่นเป้าหมาย มีสถานะ recover และ workflow อ่าน/เขียนเฉพาะกลุ่มที่เอกสารระบุ; ไม่ใช่ universal recovery |
| [`map-bin-xdf-code/r8c-id-check-clear/`](map-bin-xdf-code/r8c-id-check-clear/README.md) | Windows C++ utility ขอ Renesas R8C Forced Erase เฉพาะ MCU profiles ที่ระบุ; ลบ Program ROM และ Data Flash และไม่ข้าม protection |
| [`map-bin-xdf-code/TunerPro-ALS/`](map-bin-xdf-code/TunerPro-ALS/README.md) | แอป/เครื่องมือ TunerPro-ALS ที่มีเอกสารแยก; ตรวจ README ของโครงการก่อน build/ใช้งาน |
| [`map-bin-xdf-code/AX-Clarity/`](map-bin-xdf-code/AX-Clarity/README.md) | โครงการแยกสำหรับ AX Clarity |
| [`map-bin-xdf-code/AutoConnect_RT/`](map-bin-xdf-code/AutoConnect_RT/README.md) | โครงการแยก AutoConnect RT |
| [`map-bin-xdf-code/ECU-ArchID/`](map-bin-xdf-code/ECU-ArchID/README.md) | เครื่องมือ/บันทึกการระบุสถาปัตยกรรม ECU |
| [`map-bin-xdf-code/Ghidra-RH850/`](map-bin-xdf-code/Ghidra-RH850/README.md) | ส่วนขยาย/เอกสาร Ghidra สำหรับ RH850 |
| [`map-bin-xdf-code/tunerpro-thai/`](map-bin-xdf-code/tunerpro-thai/README.md) | ไฟล์ภาษาไทยสำหรับ TunerPro |

โครงการเหล่านี้มี build system, dependency, license, hardware target และความพร้อมไม่เหมือนกัน อ่าน README ของโฟลเดอร์นั้นก่อนเสมอ

### คลังข้อมูลและไฟล์อ้างอิง/legacy

| Path | มีอะไร |
|---|---|
| [`ECU/`](ECU/) | โฟลเดอร์ข้อมูล/ไฟล์แยกตามยี่ห้อและตระกูล ECU เช่น Bosch, Honda KLine, MT05 และ OBD2; ไม่ใช่ registry ที่ผ่านการ verify สำหรับการเขียน |
| [`Macros/`](Macros/) | macro/plugin source และไฟล์ตั้งค่าสำหรับเครื่องมือหลายตระกูล เช่น Honda Sniff, Deni E1700 และ MT05 Sniff |
| [`obd2-code/`](obd2-code/) | โปรแกรมและเอกสาร OBD-II รุ่นเก่า รวมไฟล์สำหรับ desktop/mobile/อุปกรณ์รุ่นก่อน; ตรวจแหล่งที่มาและ license ก่อนเรียกใช้ |
| [`driver/`](driver/) | ไดรเวอร์/เอกสาร FTDI หลายระบบปฏิบัติการและหลายยุค; ไม่จำเป็นต้องติดตั้งสำหรับการทดสอบ offline |
| [`FILE_CATALOG.csv`](FILE_CATALOG.csv) / [`FILE_CATALOG.json`](FILE_CATALOG.json) | inventory ที่จัดทำไว้เพื่อค้นหาไฟล์ ไม่ใช่การตรวจความถูกต้องหรือความปลอดภัยของไฟล์ทุกชิ้น |

### เอกสารระดับ repository

- [`FULL_CODE_REVIEW_AND_ROADMAP_TH.md`](FULL_CODE_REVIEW_AND_ROADMAP_TH.md) — ภาพรวม code review และแผนพัฒนา
- [`SANDBOX_IMPLEMENTATION_PLAN_TH.md`](SANDBOX_IMPLEMENTATION_PLAN_TH.md) — ขอบเขต sandbox, test gates และข้อจำกัด hardware
- [`MOTORCYCLE_ECU_EVIDENCE_REVIEW_TH.md`](MOTORCYCLE_ECU_EVIDENCE_REVIEW_TH.md) — หลักฐาน/ข้อจำกัดของข้อมูล ECU มอเตอร์ไซค์
- [`MAP_BIN_XDF_CODE_DEEP_REVIEW_TH.md`](MAP_BIN_XDF_CODE_DEEP_REVIEW_TH.md) — review โฟลเดอร์ XDF/BIN/TunerPro
- [`OBD2_CODE_DEEP_REVIEW_TH.md`](OBD2_CODE_DEEP_REVIEW_TH.md) และ [`ECU_OBD2_AND_ALEXDEV_GAP_REVIEW_TH.md`](ECU_OBD2_AND_ALEXDEV_GAP_REVIEW_TH.md) — review OBD-II และช่องว่างของโครงการ
- [`ecu_tuner_prototype_repo_mapping_th.md`](ecu_tuner_prototype_repo_mapping_th.md) และ [`ecu_tuner_core_reuse_shortlist_th.md`](ecu_tuner_core_reuse_shortlist_th.md) — mapping/reuse notes
- [`docs/full-test-code-review.md`](docs/full-test-code-review.md) — บันทึกการตรวจและผลทดสอบที่ระบุไว้ในเอกสาร (อ่านวันที่/สถานะประกอบ)
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — แนวทางร่วมพัฒนา

## Checksum และ recovery: ขอบเขตที่ควรรู้

- `tools/honda_checksum.py` คำนวณ/ซ่อม **สำเนาไฟล์** ตามค่าที่ผู้ใช้ป้อนอย่างชัดเจน รองรับ checksum แบบ sum-complement ที่กำหนดไว้ ไม่ได้พิสูจน์ว่า algorithm นี้ตรงกับ ECU จริง
- `map-bin-xdf-code/XDFKIT-TH/app/frontend/flash.html` แสดงค่า offset, stored checksum และ calculated checksum แยกตาม block จาก JSON definitions ที่ผู้ใช้ป้อน มี checkbox ยืนยันก่อนดาวน์โหลดไฟล์สำเนาที่คำนวณใหม่ **แต่ไม่มีการสั่งแฟลช ECU**
- ตารางขนาดไฟล์/รุ่น/offset ใน [`docs/honda-checksum-protocol-th.md`](docs/honda-checksum-protocol-th.md) เป็นข้อมูลตั้งต้นที่ยังไม่ได้ยืนยันกับเอกสาร OEM ตรงหมายเลข ECU/calibration จึงไม่มี auto-profile จากขนาด ROM
- Recovery ของ `TunerPro-HondaECU` และ Forced Erase ของ R8C เป็นคนละกลไกและจำกัดคนละ target; อย่าใช้ชื่อ “Honda” เป็นเหตุผลว่าเข้ากันได้
- การเขียน/ลบ ECU มีความเสี่ยงทำให้กล่องใช้งานไม่ได้หรือข้อมูลสูญหาย ใช้เฉพาะอุปกรณ์ที่ได้รับอนุญาต พร้อมไฟล์สำรองและวิธี recovery เฉพาะรุ่นที่ตรวจสอบได้

## ทดสอบส่วนที่พัฒนาใน repo

จาก root ของ repository:

```sh
# Python suites
python3 -m unittest discover -s tools -p 'test*.py' -v
python3 -m unittest discover -s remap_sdk -p 'test*.py' -v
python3 -m unittest discover -s motorboy-sdk -p 'test*.py' -v

# Node CLI/core
node --test motorboy-sdk/test_node_core.mjs

# Check version/edition/manifests
python3 tools/versioning.py

# XDFKIT frontend (ทำจากโฟลเดอร์ frontend; ต้องติดตั้ง npm dependencies ก่อน)
cd map-bin-xdf-code/XDFKIT-TH/app/frontend
npm ci
npm run build
```

การทดสอบใช้ fixtures/fakes และ build UI ไม่ใช่การทดสอบกับ ECU, adapter หรือรถจริง ผลล่าสุดตาม [`docs/full-test-code-review.md`](docs/full-test-code-review.md); ตรวจผลใหม่ทุกครั้งหลังแก้โค้ด ไม่ถือว่าผลเก่าเป็นผลยืนยันสถานะปัจจุบัน

## Version และ Edition

`VERSION` ที่ root เป็น release lock ในรูป `4.5.NNN`; `EDITION` เป็น UTC `YYYY-MM` สำหรับเดือนที่อัปเดตและผ่าน test gates ตามนโยบาย [`docs/remap-core-v4.5.md`](docs/remap-core-v4.5.md). ตรวจ manifest ที่รองรับด้วย `python3 tools/versioning.py`. ค่าเหล่านี้ไม่ใช่ Git tag หรือการรับรอง ECU compatibility.
