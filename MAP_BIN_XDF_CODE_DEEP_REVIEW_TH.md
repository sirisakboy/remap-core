# วิเคราะห์เชิงลึก `map-bin-xdf-code`

วันที่ตรวจ: 2026-12-20
ขอบเขต: อ่าน source, docs, tests และ manifest ใน `map-bin-xdf-code/`; ไม่รันโปรแกรมที่เชื่อม ECU, ไม่ build/execute binaries และไม่แก้ source ในโฟลเดอร์นี้

## บทสรุปสำหรับงาน XDF + BIN

1. ในโฟลเดอร์นี้มีเครื่องมือคนละบทบาทหลายชุด ไม่ใช่ระบบเดียวกัน: **XDFKIT-TH** แปลงนิยามแผนที่, **TunerPro-ALS** สำรวจ/แก้ค่า BIN และ XDF ใน GUI, ส่วน **TunerPro-HondaECU** เป็นปลั๊กอินสื่อสาร/อ่าน/เขียน ECU ซึ่งมีขอบเขตความเสี่ยงสูงกว่าและไม่จำเป็นต่อการอ่าน map offline.
2. ทั้ง XDFKIT-TH และ ALS ระบุใน source ว่าอ่าน XDF ที่ไม่ใช่ plain-text/XML ไม่ได้. ALS มี test ที่ส่ง header `05 22 97 00` เข้า reader แล้วคาดหวัง error ระบุว่า protected/ไม่ใช่ XDF text. จึง **ไม่มี decoder ของ binary XDF/password-protected อยู่ใน source ที่ตรวจ**.
3. XDFKIT-TH มี XDF reader/writer ค่อนข้างลึกสำหรับ **TunerPro XDF XML 1.80** และเชื่อม BIN เพื่ออ่านค่า map ได้; มันไม่ได้อ่าน XDF binary ที่พบในคลังนี้. README ยังระบุข้อจำกัดของ conversion, รวมถึง format `.xdf` ที่ไม่ใช่ XML อ่านไม่ได้.
4. ALS ถูกออกแบบตรงกับ use case “เปิด BIN + XDF ใน TunerPro แล้วดู map” มากกว่า XDFKIT: plugin รับไฟล์ที่เปิดอยู่ใน TunerPro, อ่าน definition, overlay map บน BIN, view ตัวเลข/2D/3D และส่ง XDF ใหม่กลับให้ TunerPro. แต่ตัวอ่าน XDF ของ ALS ก็เป็น XML reader และระบุว่า XDF เข้ารหัสอ่านไม่ได้.
5. การจับคู่ XDF กับ BIN ช่วย decode cell values ได้ **หลังจากมี map definition ที่อ่านได้แล้ว**; BIN ไม่สามารถสร้างชื่อ map, address, dimensions, endian, signedness หรือ conversion formula ของ definition ที่ขาดหายไปได้อย่างเชื่อถือได้.
6. ไม่มี compiler/toolchain Go, Rust, .NET/Visual Studio ใน environment ที่ตรวจ จึงไม่ได้รัน test suites ของโปรเจกต์เหล่านี้. ผลที่อ้างด้านล่างเป็น source/docs/test inspection ไม่ใช่ผล build/test รอบนี้.

## แผนที่โครงการ

| ส่วน | หน้าที่ตาม source/docs | เกี่ยวกับ XDF/BIN อย่างไร | ข้อสังเกต |
|---|---|---|---|
| `XDFKIT-TH/` | Go engine + Wails/React desktop app; KP, TunerPro XDF XML, A2L, DAMOS, model JSON/YAML; ดู map values จาก image | เหมาะสำหรับอ่าน/แปลง **XML XDF** และใช้ BIN เป็น image data | LGPL-3.0-or-later; ระบุ Go 1.26.4+, Node 20.19+, Wails 2 |
| `TunerPro-ALS/` | Rust/egui app + plugin ที่เปิดจาก TunerPro; hexdump, map views, edits, import/export XDF | ใกล้ที่สุดกับ workflow เปิด BIN+XDF แล้วดู map; XDF ต้องอ่านได้เป็น text | MIT; README ระบุ Windows/TunerPro 5/6; ไม่ได้รวม TunerPro |
| `TunerPro-HondaECU/` | C++ TunerPro plugin สำหรับ Honda K-Line ROM/EEPROM/DTC/live data | ไม่ใช่ XDF decoder หรือ map viewer; มี write/clear ECU operations | GPLv3; แตะ hardware ได้ จึงอยู่นอก workflow read-only นี้ |
| `ECU-ArchID/` | .NET/GUI/CLI จำแนก CPU architecture จาก firmware | ช่วยเลือก disassembler/processor หลังได้ BIN แต่ไม่แยก map definitions | ไม่ยืนยัน ECU model/map/checksum; confidence อิง corpus ตาม docs |
| `AX-Clarity/` | Ghidra extension ช่วยจัดประเภท RAM/calibration/I/O และทำ decompile อ่านง่าย | reverse-engineering firmware เพื่อหา candidate calibration; ไม่ใช่ XDF decoder | MIT; เตรียม Ghidra project, ไม่เขียนไฟล์ BIN ตาม docs |
| `Ghidra-RH850/` | Ghidra language extension สำหรับ RH850 | ใช้ disassemble firmware RH850; ไม่สร้าง XDF definitions โดยอัตโนมัติ | ต้อง build/install กับ Ghidra รุ่นที่ตรงกัน |
| `r8c-id-check-clear/` | utility สำหรับตรวจ ID/clear count ของ R8C | งานเฉพาะ protocol/device; ไม่เกี่ยว XDF map parsing | ต้องอ่าน docs/source เพิ่มก่อน hardware use; ไม่ควรผูกเข้ากับ XDF workflow |
| `AutoConnect_RT/` | Windows Forms utility ตรวจ FTDI, ส่ง serial bytes ที่ 10400 baud แล้วสั่ง TunerPro ปิดหน้าต่าง | ไม่ได้แปลง XDF; เป็น hardware/automation utility | อ่าน source พบ auto-open COM และส่ง frame; ไม่ควรรันโดยไม่รู้หน้าที่/ECU ที่ต่ออยู่ |
| `tunerpro-thai/`, `README_TRANSLATORS.txt`, `*.txt` | localization/resource/documentation | ไม่ใช่ parser หรือ converter | ไฟล์ภาษา/metadata ไม่ยืนยัน XDF format support |

## วิเคราะห์ XDFKIT-TH

### Architecture และ data flow

- Core Go packages ทำงานกับ byte slices; `api/` เป็น façade; CLI เป็น client ของ API; GUI ใช้ Wails/React.
- `xdf/read.go` decode เอกสาร XML เป็นโครงอ่านเฉพาะ `XDFFORMAT`, `XDFHEADER`, `XDFTABLE`/`XDFCONSTANT`, `EMBEDDEDDATA`, axes, categories, `MATH` และ properties ที่ model รองรับ.
- Reader จัดการ linked axes, numeric unique IDs, flags, precision และเตือน `BASEOFFSET` ที่ไม่ถูก apply ตามที่คาด. XML elements ที่ไม่เข้า model อาจถูก ignore หรือระบุ loss.
- XDF writer สร้าง TunerPro XML 1.80; BIN ที่ส่งให้ converter ใช้เป็น image เพื่อเติม region/axis values ไม่ใช่ source ของ map definitions.
- XDF output อาจ lossy หากไม่มี `.meta.json`; metadata file เก็บส่วนที่ XDF/model ไม่แทนได้ครบและช่วยตรวจ edits. ห้ามถือว่า XML output เทียบเท่าต้นทางทุก field หาก metadata/loss report ไม่ถูกดู.
- Format matrix ระบุ XDF support บางส่วน/สูญเสียข้อมูลใน categories, project metadata, gaps/alignment, bit mask, strings และ features อื่น. README เพิ่มข้อจำกัด 1-bit/mid-byte, arbitrary equations เมื่อ convert ไป KP, patches/flags/functions/checksums.

### ขอบเขตสำคัญ

- XDFKIT อ่าน TunerPro **XML**; format ที่ไม่ใช่ XML ไม่รองรับตาม README และ format docs.
- XDFKIT-TH มีการแก้ parser สำหรับ TunerPro XML semantics แต่ไม่ได้หมายความว่ารองรับ binary XDF/password container.
- `api` ตรวจไฟล์จาก content; กำหนด input XDF ได้เมื่อ XML decoder อ่านได้. ไม่มี code path ถอด password จาก binary XDF ที่พบ.
- README กล่าวถึงการตรวจ/แก้ KP และ checksum lint ในกลุ่ม Bosch ME7/Motronic M3/M5 เท่านั้น; อย่าอนุมานว่าใช้กับ Honda K-Line/PCX160 ได้.

### Tests/verification ที่มีใน repository

เอกสารระบุ round-trip XDF↔metadata, เทียบ map fields ทีละตาราง, และ KP address calculations กับ TunerPro/WinOLS. Tests อยู่ใน Go packages รวมถึง XDF reader/writer; แต่ test coverage ที่เอกสารอ้างไม่ใช่การทดสอบกับ binary XDF protected ที่อยู่ในคลังปัจจุบัน.

## วิเคราะห์ TunerPro-ALS

- `formats.rs` dispatch `.xdf` ไป `xdf::read_xdf` แล้วได้ map pack. `read_xdf` แปลง XML tables/constants ให้เป็น map definitions; parser อ่าน values จาก BIN ที่เลือกใน app.
- test `protected_and_broken_files_say_so` ใช้ bytes `05 22 97 00 00` และคาดหวังข้อความ protected/not XDF text. เป็นหลักฐานตรงจาก code ว่า ALS ตั้งใจ refuse header แบบนี้ ไม่ได้มี implementation เปิดไฟล์ดังกล่าว.
- Readme ระบุ workflow: เปิด BIN และ XDF ที่ TunerPro, save, เปิด ALS จาก plugin, ดู map; import/export XDF ทำเป็น file ใหม่. ALS ไม่ใช่ conversion engine สำหรับ XDF binary.
- มีความสามารถแก้ map values และ export data/XDF; แม้การแก้จะอยู่ใน project ตาม docs แต่ต้องแยกการใช้ viewer/read-only กับ editing operations ให้ชัด.
- Dependencies/build เป็น Rust/C++ plugin บน Windows; source ไม่มี TunerPro plugin SDK proprietary components. ต้องติดตั้งบนเครื่อง Windows/TunerPro ก่อนใช้งาน.

## เครื่องมือวิเคราะห์ firmware: สิ่งที่ทำได้และไม่ได้

### ECU-ArchID

- วิเคราะห์ instruction signatures, call targets, vector/header structures และ strings; ให้ CPU/endianness/base candidates พร้อม confidence.
- เป็น CPU-family classifier ไม่ใช่ map detector. ผล CPU architecture อย่างเดียวไม่ยืนยัน part number, ECU family, offset mapping, bank layout หรือ checksum.
- README ระบุผลชุดทดสอบ/ไฟล์จริงของผู้พัฒนา แต่ยังต้องตรวจ confidence, corpus applicability และข้อจำกัดของไฟล์ calibration-only.

### AX-Clarity + Ghidra-RH850

- Ghidra จำเป็นสำหรับ disassembly/reverse engineering code; AX-Clarity ช่วยทำ RAM/calibration/I/O references ให้ดูง่ายขึ้นและ export C.
- `cal_` labels เป็น heuristic จาก address usage ตาม AX-Clarity docs; ไม่เท่ากับ verified tunable map. ต้องมี analysis ของ CPU, memory mapping, cross references, region/segment, checksum และ validation ภายนอก.
- ไม่ควรคัดลอกค่าจากหนึ่งรุ่น/CPU ไปอีก ECU โดยไม่ยืนยัน identity และ offsets.

## ความเสี่ยง/ข้อสังเกตใน codebase

1. **หลายโปรเจกต์ปะปนกัน**: README ที่ระดับ `map-bin-xdf-code/` ไม่ได้ทำหน้าที่เป็น manifest เดียว; dependencies, licensing, execution models และ hardware risk แตกต่างกัน. ควรระบุ subproject ชัดก่อน build/run.
2. **Command/toolchain absent**: environment ปัจจุบันไม่มี `go`, `cargo`, `rustc`, `dotnet`, `msbuild`, `wine` หรือ TunerPro executable ที่พบ; ทำ integration test จริงไม่ได้.
3. **Hardware-capable sources**: HondaECU มี ROM write/EEPROM write/format/DTC clear functions; AutoConnect_RT ส่ง serial commands 10400 baud และสั่งปิด TunerPro. ห้ามใช้เป็นส่วนหนึ่งของ map analysis offline.
4. **License compatibility**: XDFKIT-TH LGPL-3.0-or-later; ALS MIT; HondaECU GPLv3; ECU-ArchID/AX-Clarity MIT ตามไฟล์โครงการ. รวมโค้ด/แจก binary ต้องรักษา license และ attribution ของแต่ละ component.
5. **Docs vs verified state**: claims ใน README ว่า tested/round-trip/accuracy เป็นข้อกล่าวอ้างใน repo; รอบนี้ไม่ได้ทำซ้ำ. ต้องแยกเอกสารผู้พัฒนาออกจากผลทดสอบที่ทำใน sandbox.
6. **Safety boundary**: map viewer สามารถแสดงตัวเลขได้ แต่การตีความ physical meaning, axis scaling, ECU application, checksum และ hardware compatibility เป็นอีกชั้นหนึ่ง.

## ข้อเสนอ workflow สำหรับอ่าน Map จาก BIN อย่างมีหลักฐาน

1. ระบุไฟล์ `.xdf` และ `.bin` คู่กันจาก mapping/catalog; ยืนยัน file size, SHA-256, part number/ROM identity ก่อนใช้. ถ้ามีหลาย BIN candidate ให้แยกทดลองและห้ามเลือกจากชื่ออย่างเดียว.
2. หาก XDF เป็น XML ที่ parse ได้: ใช้ XDFKIT-TH หรือ ALS แบบ **offline/read-only** เพื่อแสดงชื่อ, address, shape, storage width/endian/signed, conversion, axes และค่าดิบ/แปลงจาก BIN.
3. เปรียบเทียบ address ranges กับ BIN size, map cell counts, axes, decode bounds และ warnings; report address-out-of-range/overlap/unknown formula/BASEOFFSET/loss.
4. ตรวจไฟล์ output/report เป็น copy ใหม่; ห้ามเขียน XDF/BIN เดิม. Hash input ก่อน/หลังต้องเหมือนเดิม.
5. หาก XDF binary/password-protected: ใช้ TunerPro RT official workflow/credential ที่ได้รับอนุญาตเพื่อเปิด/export definition บน Windows ที่ติดตั้งโปรแกรม; บันทึก exported XDF เป็นไฟล์ใหม่. จากนั้นให้ parser อ่าน XML export และ BIN เพื่อแสดง map. ไม่แนะนำให้สร้าง reverse-engineered decoder จาก header อย่างเดียว.
6. Validate export โดยเปิดคู่กับ BIN ที่ผู้ใช้ยืนยันใน TunerPro, ตรวจจำนวน/ชื่อ map และค่า sample ณ offsets หลายตำแหน่งด้วยมือ. Parser success เพียงอย่างเดียวไม่ยืนยันความถูกต้องของ ECU mapping.

## ผลการตรวจ/ทดสอบรอบนี้

- อ่าน source/docs/tests ที่กล่าวถึงด้านบน; ไม่แก้ไฟล์ใน `map-bin-xdf-code/`.
- ยืนยันจาก source/tests ว่า ALS XDF reader ปฏิเสธ header `05 22 97 00` ด้วย error ว่า protected/non-text.
- ไม่มี toolchain สำหรับ build/test โปรเจกต์ Go/Rust/.NET ใน sandbox; ไม่ได้อ้างว่า tests ของ subproject ผ่านในรอบนี้.
- ไม่มี hardware connected/tested และไม่มีการส่งคำสั่ง ECU.
