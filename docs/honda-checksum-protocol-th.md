# โปรโตคอลตรวจ/ซ่อม checksum ไฟล์ ECU Honda (โหมดออฟไลน์)

> **ข้อจำกัดความปลอดภัย:** รุ่นรถ/ขนาด ROM ไม่เพียงพอที่จะระบุ MCU, boot block, checksum algorithm, endian หรือ checksum offset อย่างเชื่อถือได้ ตารางด้านล่างเป็นเพียงข้อมูลที่ผู้ร้องขอเสนอและยังไม่ผ่านการยืนยันจากคู่มือ/ไฟล์อ้างอิง OEM ห้ามใช้เป็น preset สำหรับแฟลชจริงโดยไม่มีหลักฐานตรงรุ่น/เลข calibration และการตรวจยืนยันจากผู้เชี่ยวชาญ เครื่องมือนี้ไม่เชื่อมต่อ ECU ไม่ค้นหาตำแหน่งอัตโนมัติ และไม่สั่งแฟลช

## ตารางขนาดไฟล์ที่พบตามข้อมูลตั้งต้น (ยังไม่ยืนยันความเข้ากันได้)

| ขนาด | Bytes | ตัวอย่างที่เสนอ |
|---:|---:|---|
| 32 KB | 32,768 | Wave 110i / Dream Super Cub รุ่นเก่า |
| 48 KB | 49,152 | Wave 110i / MSX125 / Zoomer-X / Scoopy-i |
| 56 KB | 57,344 | Click 125i / PCX 125-150 รุ่นแรก |
| 64 KB | 65,536 | Wave 125i / MSX SF / CBR150R / Sonic / CRF250 |
| 96 KB | 98,304 | PCX 150 / Click 150i / Forza 300 รุ่นเก่า |
| 128 KB | 131,072 | Wave 110i LED / Click 160 / PCX 160 / ADV 150-160 |
| 256 KB | 262,144 | CBR250RR / CBR300R / Rebel 300 / CB300R / Forza 350 |
| 384 KB | 393,216 | กลุ่ม 500-650 cc |
| 512 KB / 1 MB | 524,288 / 1,048,576 | กล่องรุ่นใหม่ K-Line/CAN ตามข้อมูลตั้งต้น |

## ตารางตำแหน่ง/อัลกอริทึมที่เสนอ (อย่าใช้เป็นข้อเท็จจริงที่ยืนยันแล้ว)

| ขนาดที่เสนอ | MCU/ตระกูลที่เสนอ | ช่วงคำนวณ | ตำแหน่ง checksum ที่เสนอ | อัลกอริทึมที่เสนอ |
|---|---|---|---|---|
| 32/48 KB | R8C/H8 Keihin/Shindengen | `0x0000..0x7FFD` หรือ `0xBFFD` | `End-2`, `0x7FFE` หรือ `0xBFFE` | 16-bit sum / complement, endian ไม่ระบุ |
| 56 KB | Honda ACG | `0x0000..0xDFFB` | `0xDFFC` หรือก่อน boot table | 32-bit sum ให้ผลรวม `0`/`FFFFFFFF` (ไม่สอดคล้องกัน ต้องยืนยัน) |
| 64 KB | Keihin | `0x0000..0xFFFD` | `0xFFFE` หรือ `0xFFF8` | 16-bit complement sum |
| 96/128 KB | SH705x/M32R | `0x0000..0x1FFFB` | `0x1FFFC` หรือ `0x7FFC` | 32-bit complement sum |
| 256/384 KB | M32R/SH2A | multi-block ตามข้อมูลรุ่น | ท้ายแต่ละ block | 32-bit sum ต่อ block |

ช่วง address บางรายการไม่ตรงกับขนาดที่ระบุ (เช่น `0x1FFFC` เกินขนาด 96 KB) และ byte order/วิธีรวมผลยังคลุมเครือ จึงจงใจ **ไม่** สร้าง automatic size-to-profile map. ก่อนใช้จริง ให้ยืนยันว่าช่วงคำนวณเป็น half-open `[start,end)`, checksum word ถูกตัดออกจากช่วง, word order, carry/wrap, seed/final XOR และทุก block ตามเอกสารหรือการวัดกับไฟล์ stock ที่ตรง calibration.

## เครื่องมือ

`map-bin-xdf-code/XDFKIT-TH/app/frontend/flash.html` เป็นหน้าทบทวน offline สำหรับใส่ definitions หลาย block, ดู stored/calculated checksum และ offset ทุก block ก่อนดาวน์โหลดสำเนาที่คำนวณใหม่ได้ มี checkbox ยืนยันการทบทวนก่อนเปิดปุ่มดาวน์โหลด แต่ไม่ได้เชื่อมกับคำสั่ง flash และไม่ได้ตรวจยืนยันว่าคำจำกัดความถูกต้อง หน้าเว็บไม่มี preset อัตโนมัติ; ตัวอย่าง JSON เป็น placeholder เท่านั้น

`tools/honda_checksum.py` คำนวณหรือสร้างไฟล์สำเนาแบบออฟไลน์เท่านั้น ต้องระบุ start/end (end ไม่รวม), checksum offset, width, algorithm และ endian อย่างชัดเจน ไม่มีการเดาจากความจุไฟล์:

```sh
python3 tools/honda_checksum.py stock-or-edited.bin \
  --range-start 0x0000 --range-end 0x7ffe --checksum-offset 0x7ffe \
  --width 2 --algorithm sum-complement --endian little
```

ไม่มี output path หมายถึง verify-only: exit 0 เมื่อถูกต้อง และ exit 1 เมื่อไม่ตรง. สำหรับสร้างสำเนาที่ซ่อมแล้ว ให้ระบุ output path; ไฟล์ต้นฉบับไม่ถูกแก้ และ output ที่มีอยู่จะไม่ถูกเขียนทับ เว้นแต่ใช้ `--force`. รองรับ `sum-complement` (word sum modulo width, checksum เป็น two's-complement) และ `byte-sum-complement`; ไม่รองรับ CRC, seed, multi-block, excluded bytes แบบซับซ้อน หรือ algorithm เฉพาะผู้ผลิต

**ก่อนแฟลช:** ตรวจ binary กับ definition ที่ตรง ECU/calibration โดยอิสระ, เก็บ original และ checksum report, ตรวจขนาด/ช่วง/offset กับเอกสาร และใช้ขั้นตอน programmer ที่มี read-back/verify ตามคู่มือผู้ผลิตเท่านั้น. การทำให้ checksum ผ่านไม่ได้พิสูจน์ว่าไฟล์ปลอดภัยหรือเหมาะกับเครื่องยนต์ และไม่รับประกันว่าจะสตาร์ทได้.
