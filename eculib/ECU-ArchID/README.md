# ECU ArchID

**ตรวจว่าไฟล์เฟิร์มแวร์กล่อง ECU ใช้ CPU ตระกูลไหน ลากไฟล์มาวางแล้วรู้ผลทันที พร้อมเปอร์เซ็นต์ความมั่นใจ**

ใช้แนวคิดเดียวกับ Detect It Easy คือดูจากรูปแบบไบต์ของคำสั่งเครื่อง (instruction pattern) แต่ทำมาเพื่อไฟล์ .bin / .ori / .hex / .s19 / .elf
ที่อ่านจากกล่อง ECU รถยนต์และมอเตอร์ไซค์โดยเฉพาะ เช่น V850, RH850, SuperH, M16C, R8C, PowerPC, TriCore, HCS12, H8, RL78

![หน้าต่างหลัก](docs/images/main-m16c.png)

| | |
|:-:|:-:|
| ![SuperH](docs/images/main-sh2a.png) | ![V850](docs/images/main-v850.png) |

## จุดเด่น

- **ใช้ง่าย** หน้าต่างเล็ก ๆ แบบ Windows คลาสสิก ลากไฟล์มาวางหรือกดปุ่ม `...` ได้ผลในเสี้ยววินาที (ไฟล์ 2 MB ใช้ราว 0.1 ถึง 0.3 วินาที)
- **รู้จัก 34 ตระกูล CPU** ครอบคลุม CPU ที่ใช้ในกล่อง ECU แทบทั้งหมด (ตารางด้านล่าง)
- **บอกรุ่นย่อย** เช่น SH-2A หรือ SH-2E, V850E1 หรือ RH850, M16C หรือ R8C
- **เปอร์เซ็นต์ความมั่นใจที่วัดจริง** ทดสอบแล้วทุกช่วงความมั่นใจที่โปรแกรมบอกออกมาถูก 100% บนชุดทดสอบ (ดูหัวข้อผลทดสอบ)
- **ไม่เดา** ถ้าหลักฐานไม่พอหรือเป็นไฟล์ calibration ล้วน จะตอบว่า "ไม่ทราบ" พร้อมบอกเหตุผล
- **อธิบายได้ทุกคำตอบ** ปุ่ม "รายละเอียด..." แสดงว่าเจอคำสั่งอะไรกี่ครั้ง และถ้าไม่ใช่ CPU นี้ควรเจอกี่ครั้ง
- **เปิดใน Ghidra ได้ทันที** ด้วยภาษา (processor) และ base address ที่ตรวจได้ ไม่ต้องเลือกเอง
- **ตรวจซ้ำด้วย Ghidra ในตัว** ให้ Ghidra ถอดไฟล์เทียบหลายภาษาแล้วบอกว่าเห็นด้วยหรือไม่
- **ตรวจหลายไฟล์พร้อมกัน** ลากหลายไฟล์หรือทั้งโฟลเดอร์ หรือใช้ตัว command line ส่งออก CSV / JSON
- **อ่านได้หลายรูปแบบ** raw binary, Intel HEX, Motorola S-Record, ELF, ไฟล์ WinOLS (.kp บอกว่าเป็น map pack)
- **ปลอดภัยกับไฟล์ต้นฉบับ** โปรแกรมอ่านอย่างเดียว ไม่แก้ไฟล์ ไม่ส่งไฟล์ออกอินเทอร์เน็ต ทำงานออฟไลน์ทั้งหมด
- **ฐานข้อมูลเปิดดูได้** รูปแบบคำสั่งทั้ง 237 รายการอยู่ใน `signatures.json` และทุกรายการผ่านการถอดด้วย Ghidra หรือ IDA มาแล้ว

> **ต้องการความแม่นยำ 100%:** ให้เปิดดู PCB (ผ่าหรือถอดกรอบกล่อง ECU ถ้าเป็นรถยนต์) แล้วอ่านรหัสบนตัวชิป CPU
> โปรแกรมนี้ตรวจจากข้อมูลในไฟล์ จึงใช้แทนการดูรหัสบนชิปจริงไม่ได้ในทุกกรณี

## ติดตั้ง

1. ไปที่หน้า [Releases](https://github.com/AlexDev-TH/ECU-ArchID/releases) ดาวน์โหลด `ECU-ArchID-1.0.0-win-x64.zip`
2. แตกไฟล์ไว้ที่ไหนก็ได้
3. ดับเบิลคลิก `ECU-ArchID.exe`

ไม่ต้องติดตั้ง .NET เพิ่ม ใช้ได้บน Windows 10 / 11 แบบ 64 บิต

**ถ้าจะใช้ปุ่ม "เปิดใน Ghidra" และ "ตรวจซ้ำด้วย Ghidra"** ต้องมี Ghidra (ทดสอบกับ 12.1.2) และ Java ที่ Ghidra ใช้อยู่แล้ว
โปรแกรมหา Ghidra ให้เองจาก `GHIDRA_INSTALL_DIR`, Ghidra ที่เคยเปิดล่าสุด และโฟลเดอร์ที่นิยมติดตั้ง ถ้าไม่เจอจะถามโฟลเดอร์
ภาษา H8, RL78, RX, C166, M32R, FR, 68HC11 ไม่มีใน Ghidra รุ่นมาตรฐาน (ต้องลง extension เพิ่ม หรือใช้ IDA)

## วิธีใช้

1. เปิด `ECU-ArchID.exe`
2. ลากไฟล์มาวางในหน้าต่าง (หรือกด `...`)
3. อ่านผล: CPU, รุ่นย่อย, byte order, ภาษา Ghidra, ชื่อ processor ใน IDA, base address และความมั่นใจ

| ปุ่ม | ทำอะไร |
|:-|:-|
| ตรวจใหม่ | ตรวจไฟล์เดิมซ้ำ |
| รายละเอียด... | หลักฐานทุกข้อ, ข้อความในไฟล์ (เลขชิ้นส่วน, ผู้ผลิต), ตรวจซ้ำด้วย Ghidra, ฐานข้อมูล CPU |
| เปิดใน Ghidra | สร้างโปรเจกต์ Ghidra ด้วยภาษาและ base address ที่ตรวจได้ แล้วเปิด Ghidra ให้ |
| คัดลอกผล | คัดลอกผลเป็นข้อความ |
| หลายไฟล์... | ตรวจทีละหลายไฟล์ / ทั้งโฟลเดอร์ แล้วบันทึกเป็น CSV |

![หลักฐาน](docs/images/details.png)

### ตรวจซ้ำด้วย Ghidra

แท็บ "ตรวจซ้ำด้วย Ghidra" ให้ Ghidra ถอดไฟล์ด้วยภาษาของ CPU ที่ตรวจได้ CPU อันดับรอง และ CPU ยอดนิยมใน ECU
แล้วเทียบกับไฟล์เดียวกันที่สลับไบต์มั่ว ภาษาที่ถูกต้องต้องถอดไฟล์จริงได้สะอาดกว่าไบต์มั่วมาก (วิธีคิดคะแนนอยู่ใน [docs/real-files.md](docs/real-files.md))

![ตรวจซ้ำด้วย Ghidra](docs/images/ghidra-check.png)

### Command line

```
ecuarchid ไฟล์.bin                 ผลสั้น ๆ
ecuarchid -v ไฟล์.bin              แสดงหลักฐานทั้งหมด
ecuarchid -arch v850 ไฟล์.bin      แสดงหลักฐานของ CPU ที่ระบุ
ecuarchid -csv ผล.csv D:\ECU       ตรวจทั้งโฟลเดอร์แล้วบันทึก CSV
ecuarchid -json ไฟล์1 ไฟล์2        ผลแบบ JSON บรรทัดละไฟล์
ecuarchid -list รายชื่อ.txt         อ่านรายชื่อไฟล์จากไฟล์ข้อความ
```

ตัวอย่างผล

```
K04-701.bin
  128 KB  Raw binary (flash dump)  ว่าง 54 %  (61 ms)
  CPU: Renesas M16C/60, M16C/Tiny, R8C  [M16C]   100%
     Ghidra: M16C/60:LE:16:default   IDA: m16c60 / r8c   Base: 0xE0000
     vector table ท้ายไฟล์ใช้แอดเดรส 20-bit แบบ M16C
```

## หลักการทำงาน

ไม่มีการเดาแบบกล่องดำ ทุกคะแนนมาจากการนับที่ตรวจสอบย้อนได้

1. **รูปแบบคำสั่ง** แต่ละ CPU มีคำสั่งที่คอมไพเลอร์ใช้บ่อย เช่นหัวฟังก์ชัน ท้ายฟังก์ชัน return และ call
   (`sts.l pr,@-r15` ของ SH, `jmp [lp]` และ `prepare/dispose` ของ V850, `enter/exitd` ของ M16C, `mflr r0` ของ PowerPC)
   โปรแกรมนับว่าเจอกี่ครั้ง แล้วเทียบกับจำนวนที่ควรเจอถ้าไฟล์นี้ไม่ใช่ CPU นั้น โดยใช้ค่าที่มากที่สุดจาก 3 แบบ
   (สัดส่วนไบต์ของไฟล์เอง, ตำแหน่งที่ไม่ตรงแนวคำสั่ง, และอัตราที่วัดจริงในโค้ดของ CPU อื่น)
   แล้วคิดความน่าจะเป็นแบบ Poisson ว่าบังเอิญได้ยากแค่ไหน
2. **ปลายทางของคำสั่ง call** ถ้าเป็น CPU นี้จริง ปลายทางของ call ต้องตกที่จุดเริ่มฟังก์ชัน
   โปรแกรมถอดปลายทางทุกตัวแล้วเทียบกับตำแหน่งสุ่ม และหา base address ที่ทำให้ call ตกตรงมากที่สุด
3. **โครงสร้างไฟล์** เช่น vector table ของ SH / V850 / M16C / 68k / ARM Cortex-M, boot header RCHW ของ MPC55xx, BMHD ของ AURIX
4. **ต้องมีหลักฐานอิสระอย่างน้อย 2 แหล่ง** หลักฐานแหล่งเดียว (เช่นตารางข้อมูลที่มีค่าซ้ำ ๆ) ไม่พอให้ตอบ
5. **ความมั่นใจ** คิดจากสัดส่วนหลักฐานเทียบกับ CPU อื่น คูณด้วยปริมาณหลักฐาน แล้วปรับเทียบกับผลทดสอบจริง

## ผลทดสอบ (หลักฐานว่าใช้ได้จริง)

### 1. โค้ดอ้างอิงที่รู้คำตอบ

ใช้ชุดโค้ดอ้างอิงของโครงการ [cpu_rec](https://github.com/airbus-seclab/cpu_rec) โดยใช้ครึ่งแรกของแต่ละไฟล์ปรับเทียบ
และทดสอบกับ**ครึ่งหลังที่โปรแกรมไม่เคยเห็น** ตัดเป็นชิ้น 8 KB, 32 KB และ 128 KB แล้วตรวจทีละชิ้น

| ขนาดชิ้น | ตอบถูก |
|:-|:-|
| 8 KB | 89.8% (123/137) |
| 32 KB | 97.8% (88/90) |
| 128 KB | 100% (19/19) |
| CPU ที่ไม่มีในฐานข้อมูล (Xtensa, PIC18, TMS320, ข้อความ) | ตอบ "ไม่ทราบ" 23/23 |

| ความมั่นใจที่โปรแกรมบอก | จำนวนชิ้น | ถูกจริง |
|:-|:-|:-|
| 90 ถึง 100% | 187 | 100% |
| 75 ถึง 90% | 21 | 100% |
| 50 ถึง 75% | 16 | 100% |
| 25 ถึง 50% | 6 | 100% |

ชิ้นที่ตอบผิดทั้งหมดเป็นการตอบ "ไม่ทราบ" (หลักฐานในชิ้นเล็กไม่พอ) ไม่มีชิ้นไหนตอบเป็น CPU อื่นผิด
รายละเอียด: [docs/accuracy.md](docs/accuracy.md)

### 2. ไฟล์ ECU จริงที่ชื่อไฟล์มีรหัสชิป

เครื่องอ่านกล่องบางรุ่นตั้งชื่อไฟล์ตามรหัสชิป จึงเป็นเฉลยที่ไม่ต้องพึ่งโปรแกรมอื่น
TC1797 (Hino), R7F701216 (Toyota Revo), 76F0038 / 76F0039 (Toyota), SH7058 (Mitsubishi), RL78 (Yamaha)
**ถูก 8 จาก 8 ไฟล์** และบอกรุ่นย่อยตรงกับชิป (เช่น 76F0038 ได้ V850E1, SH7058 ได้ SH-2E, R7F701216 ได้ RH850)

### 3. ให้ Ghidra และ IDA ตัดสินแยกกัน กับไฟล์ ECU จริง 26 ไฟล์

Honda, Toyota, Isuzu, Mitsubishi, Yamaha ทั้งรถยนต์และมอเตอร์ไซค์ ขนาด 18 KB ถึง 2 MB
Ghidra หรือ IDA ตัดสินชัด 20 ไฟล์ **ตรงกับ ECU ArchID 18 ไฟล์** ส่วนอีก 2 ไฟล์มีคำอธิบายพร้อมหลักฐาน
และ 6 ไฟล์ที่ Ghidra ตัดสินไม่ได้ ได้ตรวจด้วยการถอดคำสั่งดูเองหรือเป็นไฟล์ที่ไม่มีโค้ด
ตารางเต็มพร้อมตัวอย่างโค้ดที่ถอดออกมา: [docs/real-files.md](docs/real-files.md)

### 4. ทุกรูปแบบคำสั่งในฐานข้อมูลเป็นคำสั่งจริง

ตัวอย่างไบต์ของทุกรูปแบบถูกส่งให้ตัวถอดคำสั่งของ Ghidra และ IDA ถอดออกมาแล้วต้องได้คำสั่งตามที่ระบุ

- Ghidra 12.1.2: **189 ผ่าน, 0 ไม่ผ่าน** ([docs/verify-ghidra.md](docs/verify-ghidra.md))
- IDA 9.3 (CPU ที่ Ghidra ไม่มี): **48 ผ่าน, 0 ไม่ผ่าน** ([docs/verify-ida.md](docs/verify-ida.md))

### 5. ไฟล์ที่ไม่ใช่ ECU

ไฟล์ .bin อื่น 87 ไฟล์ (เฟิร์มแวร์ ESP32, ไฟล์ cache ของคอมไพเลอร์, ไฟล์ข้อมูลของโปรแกรม) ตอบ "ไม่ทราบ" 83 ไฟล์
อีก 4 ไฟล์ตอบ x86 ซึ่งตรวจแล้วมีโปรแกรม Windows ฝังอยู่จริง

### 6. สแกนคลังไฟล์จริง 1,231 ไฟล์

| ผล | จำนวนไฟล์ |
|:-|:-|
| V850 / RH850 | 486 |
| SuperH | 252 |
| M16C / R8C | 105 |
| RL78 | 47 |
| HCS12 / HCS12X | 20 |
| PowerPC (classic และ VLE) | 19 |
| H8 | 6 |
| TriCore | 2 |
| ARM Thumb | 1 |
| ไม่ทราบ (211 ไฟล์เป็น map pack ของ WinOLS ที่ไม่มีโค้ด ที่เหลือเป็นไฟล์ calibration ล้วนหรือไฟล์ที่ถูกแปลงลำดับไบต์) | 293 |

## CPU ที่รองรับ

| CPU | พบในกล่อง | ภาษา Ghidra | IDA processor | ตรวจรูปแบบด้วย |
|:-|:-|:-|:-|:-|
| Renesas SuperH (SH-2 / SH-2A / SH-4) big endian | Denso SH7058/SH7059/SH72543 (Toyota, Subaru, Mitsubishi, Mazda, Isuzu), Keihin SH72531/SH7255x (Honda), Hitachi | SuperH:BE:32:SH-2A | sh3b | Ghidra |
| Renesas SuperH (SH-3 / SH-4) little endian | SH-4 based modules and Linux images (rare in engine ECUs) | SuperH4:LE:32:default | sh3 | Ghidra |
| Renesas V850 / RH850 | Denso 76F00xx (Toyota, Mazda, Subaru), Continental, Keihin RH850 (Honda motorcycles), Bosch MDG1 small ECUs, Renesas RH850/F1x body modules | V850:LE:32:default | nec850 / rh850 | Ghidra |
| PowerPC (Book E, classic) big endian | Freescale/NXP MPC5xx (Bosch EDC16, MED9, Siemens), MPC55xx/56xx non VLE (Bosch, Continental, Delphi, Denso PPC) | PowerPC:BE:32:default | ppc | Ghidra |
| PowerPC e200 VLE | NXP/ST MPC56xx/MPC57xx, SPC56/SPC58 in VLE mode (Bosch MED17/EDC17 PPC variants, Continental SIM2K/EMS3, Delphi MT80/MT92) | PowerPC:BE:64:VLE-32addr | ppc (enable VLE) | Ghidra |
| PowerPC little endian | Rare in ECUs | PowerPC:LE:32:default | ppcl | Ghidra |
| Infineon TriCore (TC1xxx, AURIX TC2xx/TC3xx) | Bosch EDC17/MED17/ME17/MD1/MG1, Continental SIMOS 10 to 18, Delphi DCM, Marelli MJD/8GMF | tricore:LE:32:tc29x | tricore | Ghidra |
| Infineon / Siemens C166, C167, ST10, XC16x | Bosch ME7.x / EDC15 / ME3.x / M5.x, Siemens SIMOS 2 to 7, gearbox and body ECUs | (extension) | c166 | IDA |
| Renesas M16C/60, M16C/Tiny, R8C | Keihin and Shindengen motorcycle ECUs (Honda, Yamaha, Kawasaki), body and dashboard modules | M16C/60:LE:16:default | m16c60 / r8c | Ghidra |
| Renesas M16C/80, M32C/80 | Older Renesas body/powertrain controllers | M16C/80:LE:16:default | m32c80 | Ghidra |
| ARM (A32) little endian | ARM7/ARM9/Cortex-R in gateways, infotainment, some TCUs | ARM:LE:32:v7 | arm | Ghidra |
| ARM (A32) big endian | TI TMS570 / Hercules safety controllers, some steering and brake ECUs | ARM:BE:32:v7 | armb | Ghidra |
| ARM Thumb / Thumb-2 (Cortex-M, Cortex-R) | STM32, NXP S32K, Infineon Traveo, Cypress, flashing tools, newer body/EV controllers | ARM:LE:32:Cortex | arm (Thumb) | Ghidra |
| ARM 64-bit (AArch64) | Infotainment, ADAS and gateway SoCs | AARCH64:LE:64:v8A | arm (64-bit) | Ghidra |
| Motorola 68000 / CPU32 / ColdFire | GM/Delphi 68332 PCMs, some Bosch Motronic, Siemens, Ford/Visteon older modules | 68000:BE:32:default | 68k (68330 for CPU32) | Ghidra |
| Freescale/NXP 68HC12, HCS12, HCS12X | Delphi/GM small engine ECUs, motorcycle ECUs (Yamaha FI), body modules, dashboards | HCS-12X:BE:24:default | hcs12 | Ghidra |
| Motorola 68HC11 | 1990s GM (P4/P66), Marelli, Delco, Ford/Mazda and motorcycle ECUs | (extension) | 6811 | IDA |
| Freescale/NXP 68HC08 / HCS08 | Small actuators, sensors, immobilizers and body nodes | HCS08:BE:16:default | 6808 | Ghidra |
| Intel 8051 / MCS-51 | Bosch Motronic M1.x / M3.x (80C535/80C537), immobilizers, older body modules | 8051:BE:16:default | 8051 | Ghidra |
| Intel MCS-96 (8096, 80196, Ford 8061/8065) | Ford EEC-IV / EEC-V, some Bosch and Delco ECUs | MCS96:LE:16:default | 80196 | Ghidra |
| Renesas (Hitachi) H8/300, H8/300H, H8S | Older Denso/Hitachi ECUs, H8S body and transmission modules, Honda motorcycle ECUs | (extension) | h8s300 | IDA |
| Renesas RX | Newer Renesas body/motor-control units, some motorcycle and small engine ECUs | (extension) | rx | IDA |
| Renesas RL78 / 78K0R | Small Renesas automotive nodes, Yamaha motorcycle ECUs | (extension) | rl78 | IDA |
| NEC/Renesas 78K0 | NEC 8-bit automotive controllers (dashboards, body) | (extension) | 78k0 | IDA |
| Renesas (Mitsubishi) M32R | Mitsubishi Electric engine ECUs (Mitsubishi, some Mazda/Nissan 2000s) | (extension) | m32r | IDA |
| Fujitsu / Cypress FR (FR30, FR60, FR80) | Fujitsu FR dashboards and some Japanese body modules | (extension) | fr | IDA |
| Microchip (Atmel) AVR | Aftermarket controllers, tools, sensors | avr8:LE:16:default | avr | Ghidra |
| TI MSP430 | Sensors, TPMS, low-power modules | TI_MSP430:LE:16:default | msp430 | Ghidra |
| MIPS big endian | Infotainment, networking | MIPS:BE:32:default | mipsb | Ghidra |
| MIPS little endian | Infotainment, networking | MIPS:LE:32:default | mipsl | Ghidra |
| RISC-V (RV32/RV64, compressed) | New-generation automotive MCUs | RISCV:LE:32:RV32GC | riscv | Ghidra |
| Intel x86 / x64 | ไม่ใช่ CPU ของ ECU: โปรแกรม PC, โปรแกรมจูน, DLL | x86:LE:32:default | metapc | Ghidra |
| Zilog Z80 / Z180 | Very old controllers and tools | z80:LE:16:default | z80 | Ghidra |
| 6502 family (6502, MELPS 740, MELPS 7700) | Older Mitsubishi M37xxx / M377xx based Japanese ECUs | 6502:LE:16:default | m740 / m7700 | Ghidra |

## ข้อจำกัดที่ควรรู้

- โปรแกรมดูจากข้อมูลในไฟล์ ไม่ได้ดูชิปจริง ต้องการผล 100% ให้อ่านรหัสบนตัวชิปที่ PCB
- ไฟล์ที่เข้ารหัส บีบอัด หรือถูกสลับลำดับไบต์ (เช่นสลับทีละ 16 บิต) จะได้ผล "ไม่ทราบ" เพราะไม่เหลือรูปแบบคำสั่งเดิม
- ไฟล์ที่มีแต่ calibration (เช่น map pack .kp หรือไฟล์ ZIN) ไม่มีโค้ดให้ตรวจ ผลจะเป็น "ไม่ทราบ" ซึ่งถูกต้อง
- ชิ้นไฟล์ที่เล็กมาก (ต่ำกว่า 8 KB) มีหลักฐานน้อย อาจได้ "ไม่ทราบ"
- รุ่นย่อยแยกได้เฉพาะ SuperH (SH-2A), V850 (V850E1 / V850E2M / RH850) และ M16C / R8C
- TriCore, C166, MCS-96 และ 68HC11 ยังทดสอบกับไฟล์จริงได้น้อย (ไม่มีหรือมีไฟล์ตัวอย่างไม่กี่ไฟล์) ผลของตระกูลเหล่านี้มาจากรูปแบบคำสั่งที่ผ่านการตรวจด้วย Ghidra/IDA
- ไม่ใช่โปรแกรมถอดโค้ดหรือหา map ใช้คู่กับ Ghidra / IDA / WinOLS

## สร้างจากซอร์สโค้ด

ต้องมี .NET 10 SDK

```
dotnet build ECU-ArchID.slnx
dotnet test ECU-ArchID.slnx
dotnet publish src/EcuArchId -c Release -r win-x64 -p:SelfContained=true -p:PublishSingleFile=true
dotnet publish src/EcuArchId.Cli -c Release -r win-x64 -p:SelfContained=true -p:PublishSingleFile=true
```

| โฟลเดอร์ | เนื้อหา |
|:-|:-|
| `src/EcuArchId.Core` | ตัวตรวจ (ไม่มี UI) และฐานข้อมูล `Signatures/signatures.json`, `calibration.json` |
| `src/EcuArchId` | โปรแกรมหน้าต่าง (WinForms) |
| `src/EcuArchId.Cli` | ตัว command line `ecuarchid` |
| `tests/EcuArchId.Tests` | unit test |
| `tools/EcuArchId.Tools` | `calibrate` และ `eval` กับชุดโค้ดอ้างอิง cpu_rec |
| `tools/ghidra` | `VerifySignatures.java`, `ArchCheck.java`, `ShowListing.java`, `run-crosscheck.ps1` |
| `tools/ida` | `verify-signatures.ps1`, `ida_archcheck.py`, `run-crosscheck.ps1` |

### ทำผลทดสอบซ้ำเอง

```
# 1. ชุดโค้ดอ้างอิง: ดาวน์โหลดโฟลเดอร์ cpu_rec_corpus จาก github.com/airbus-seclab/cpu_rec แล้วแตก .xz เป็น .bin
EcuArchId.Tools calibrate <corpus> tools/corpus-labels.json src/EcuArchId.Core/Signatures/calibration.json
EcuArchId.Tools eval <corpus> tools/corpus-labels.json src/EcuArchId.Core/Signatures/calibration.json docs/accuracy.md

# 2. ตรวจรูปแบบคำสั่งด้วย Ghidra (headless) และ IDA
analyzeHeadless <proj> verify -import dummy.bin -processor DATA:LE:64:default -noanalysis -scriptPath tools/ghidra -postScript VerifySignatures.java src/EcuArchId.Core/Signatures/signatures.json docs/verify-ghidra.md -deleteProject
powershell -File tools/ida/verify-signatures.ps1

# 3. ให้ Ghidra / IDA ตัดสินไฟล์ของคุณเอง (รายชื่อไฟล์บรรทัดละไฟล์)
powershell -File tools/ghidra/run-crosscheck.ps1 -GhidraDir <ghidra> -FileList files.txt -Out check.csv
powershell -File tools/ida/run-crosscheck.ps1 -FileList files.txt -Out ida-check.md
```

## License

MIT
