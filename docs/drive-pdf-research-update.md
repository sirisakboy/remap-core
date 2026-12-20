# Drive PDF Research — Update

**Status:** Interim findings from the selected ECU/remap PDFs. Drive search previously returned 50 PDFs; this update does not claim all 50 or every page have been reviewed. Some long PDFs were truncated during text extraction.

## Technical findings

- **Honda K-Line:** The expanded extraction of `perintah-kline-honda_compress.pdf` shows example request/response byte strings for wake-up (`FE 04 72 8C`), VIN, live data (table 17), DTC read, and DTC clear, after TX LOW 70 ms, TX HIGH 120 ms, and baud 10,400. The document does not clearly identify the exact ECU/model/firmware or explain how to validate the final response bytes/checksum. Treat the bytes and timings as a single document-specific example only; do not replay or write to an ECU without model-specific validation and a safe test setup.
- **Honda DLC fault codes:** `honda-dlc-codes-2_compress.pdf` lists numeric blink/MIL codes and likely fault areas: 1/2 MAP, 7 ECT, 8 TP, 9 IAT, 11 speed sensor, 12–15 injector cylinders, 18/19 pulse-generator/ignition-pulse circuits, 21/23 O2/heater (marked California-only), and 33 ECM E2-PROM. The PDF also lists MIL/no-light conditions. Text extraction has some apparent label typos (e.g. “FCT” and duplicated fragments), so check the source page. These are numeric codes, not P-codes, and should not be assumed across all Honda models.
- **Honda model/ECU table:** `data-sepeda-honda_compress.pdf` contains model/year, part/calibration/ECM identifiers and memory-related fields. Extraction may distort table alignment; blanks and `Unknown`/`999999` values occur. Verify against the original PDF and authoritative model-specific sources.
- **Mismatched filename/content:** `ecu-suzuki_compress.pdf` appears, in extracted text, mainly to contain promotional Honda remap/software coverage claims rather than Suzuki-specific documentation. Treat coverage claims as unverified and inspect the original before categorizing conclusively.
- **HUD ECU Hacker:** The manual describes scan capabilities and adapter/protocol limitations, including Honda K-Line as proprietary. Separate scanning, flashing, and ECU-specific capability claims; the extracted text is incomplete and vendor-authored.
- **Pinout/ECU references:** `pin-remap-esp-series-7_compress.pdf` contains ECU identifiers and pin/MCU information in extracted text. This is high-risk information: do not wire or modify hardware from extraction alone; confirm exact ECU/board revision with a reliable wiring diagram and qualified technician.
- **OBD-II vs motorcycle protocols:** Keep generic OBD-II material separate from Honda motorcycle K-Line material. Do not infer that car OBD-II services or DTC conventions apply to a particular motorcycle ECU.
- **Tuning tools:** Speeduino and TunerPro manuals describe tools/workflows, not verified compatibility with any target Honda ECU, binary definition, or checksum algorithm. Speeduino manual text identifies a 2017 edition; full content has not been reviewed.

## Additional documents reviewed in this pass

- **Honda diagnostic tool user manual (`User Manual Honda Diagnostic Tool.pdf`):** Describes an IQUTECH/H-Diag interface, old Windows 7/8 driver/software setup, vehicle-type selection, live sensor/actuator parameters, DTC display, and a Clear DTC button. It explicitly says to repair first, then clear codes. It does not document ECU flashing or map editing; its model list and tool/version are limited and vendor-specific.
- **Honda Zoomer-X K20M owner's manual (`OM-ZOOMER-X-K20M.pdf`):** Extracted text identifies it as an owner/rider manual for a Honda A.T. scooter and includes maintenance/safety material. Extraction is truncated and encoding-corrupted in places. It is useful as a vehicle-specific operating/maintenance reference, not as ECU flashing documentation. Some extracted numeric items may be OCR/text-layer artifacts and should be checked visually.
- **KTM motorcycle DTC list (`ktm-motorcycle-fault-codes-dtc_compress.pdf`):** The extracted table associates several P-codes and blink codes with named components (including injectors, coils, lambda heater/probe, TPS, MAP, air/coolant temperature, fuel-pump relay, secondary-air valve, throttle actuator, roll-angle sensor, voltage supply, side stand and EEPROM). It is a KTM-specific secondary list, not a Honda mapping. Several extracted characters are corrupted/missing (e.g. a few P-code prefixes), and the document does not establish year/model coverage; verify against the exact KTM service manual before diagnosis.
- **GPX Demon 150GN part catalogue:** Text extraction identifies a 44-page illustrated parts catalogue. It lists assemblies including a CDI unit, wire harness, carburetor, ignition coil, stator and generator. This is parts identification, not an ECU calibration or wiring pinout; the catalogue itself has occasional inconsistent descriptions/part numbering, so confirm from page illustrations and the exact model year.
- **Honda ECU database (`data-base-ecu-honda_compress.pdf` and two `Data Base Ecu Honda.pdf` copies):** The extracted text from the two identically named copies was the same. The table contains many model/year and ECU part-number/calibration entries (e.g., Wave, Scoopy, CBR, CRF and X-ADV families) plus MCU/memory/offset fields. Its columns are poorly aligned and include placeholder/unknown values (such as `999999`, `?????`) and suspiciously formatted entries. The repeated copies do not independently corroborate the data. Do not use it as a validated checksum, memory map, or support matrix without checking the PDF layout and independent primary evidence.
- **Other model manuals not readable in this pass:** `06nsr150rr.pdf` text extraction is badly corrupted despite returning text; `Mate111.pdf` yielded no text (possibly image-only). `Akira RU110.pdf`, `HONDA-Beat.pdf`, `KAWASAKI-GTO.pdf`, `KAWASAKI_TUXEDO.pdf`, `LS125.pdf`, `Nova-S-RS.pdf`, and `NSR150RR.pdf` exceed the connector's 25 MB extraction cap. Their contents are therefore not reviewed; filenames alone do not establish their contents or ECU relevance.

## Full-text reread of previously truncated manuals

- **Speeduino manual (53-page text content, source compilation dated 12 Nov 2017):** The expanded extraction now returns the manual through its final section rather than the earlier short preview. It covers Speeduino setup, firmware/TunerStudio, hardware and sensors/outputs, trigger-decoder families, configuration, injector characteristics, ignition/dwell, cranking, warmup and idle control. The manual explicitly says it is not an advanced tuning guide, that incorrect configuration can damage hardware, and that pictured values are examples—not tuning recommendations. It is documentation for Speeduino, not proof of compatibility with Honda production ECUs.
- **TunerPro RT Thai guide:** Full extracted text describes editing ECU binary/calibration data with definitions such as maps and tables, but includes unsubstantiated general claims (for example, large fuel-economy/performance gains) and sample ignition timing figures. Those figures must not be reused as calibration advice; the text extraction is imperfect, and a TunerPro definition/XDF must match the exact ECU binary. No validated checksum method or Honda-specific test evidence was established from this guide.
- **HUD ECU Hacker manual (51-page text content):** Expanded extraction exposes the model-by-model table. The document claims Honda K-Line support at 10,400 baud with 77 scan parameters, while its table shows flashing as “In future” and tuning “NO” for Honda K-Line; it distinguishes these from Delphi MT05/MT05.2, for which it claims flashing/tuning. Thus the manual itself does not support a claim that the software can flash Honda K-Line ECUs. Its broad statements and adapter recommendations remain vendor-author claims, not independent validation; use exact hardware/model constraints and do not send manual/injected commands to a live ECU as a test.
- **OBD-II Thai reference:** The expanded text describes generic DTC, real-time data and freeze-frame concepts, then lists generic P-codes. This is a secondary reference with imperfect text extraction and should not be treated as a Honda motorcycle-specific diagnostic implementation. Decode with the exact vehicle/ECU's service information.

## Google Drive filing update

The technical-reference PDFs previously at the root of `remap-v7/uploads` were organized into subfolders by purpose; the three reference photos were separated. No access permissions were changed.

## Exact duplicate cleanup

Drive MD5 checksums confirmed two pairs of byte-identical PDFs:

- Two copies of `Data Base Ecu Honda.pdf` (both 312,104 bytes, MD5 `bcce48016c0acd37c13472260b5748d2`). Kept the copy in the folder dated 1 Jan 2026 and moved the older copy in the folder dated 20 Jun 2024 to Drive trash.
- Two copies of `MOTORBOY-Mascot-UI-Rust-X-Modern-Complete.pdf` (both 5,805,074 bytes, MD5 `f9aa838f70697348dcc8f1a1a26218a8`). Kept the copy in `MotorBoy_AI_TH_Mascot_FullPackage` and moved the duplicate in `Settings MotorBoy Bands™` to Drive trash.

Both removals used Drive's recoverable trash, not permanent deletion. Other same-name Canva files were not treated as duplicates: they have different MIME types and/or different MD5 checksums. The full Drive search was paginated/visible scope only; this cleanup only claims the two checksum-confirmed pairs found, not that every possible duplicate in all Drive locations has been identified.

- `uploads/diagnostics-protocols/`: Honda DLC codes, KTM motorcycle DTC reference, generic OBD-II reference, and Honda K-Line command reference.
- `uploads/ecu-databases-pinouts/`: Honda ECU database, Honda model/ECU list, mismatched `ecu-suzuki` file (kept under its observed content category with a caveat), and pin-remap reference.
- `uploads/tuning-tool-manuals/`: HUD ECU Hacker, Speeduino manual, TunerPro RT guide.
- `uploads/review-needed/`: `-_compress.pdf`, due to ambiguous name and poor extraction.
- `uploads/reference-images/`: three JPG reference images.

Existing project source-tree folders and items such as `.git`, `node_modules`, source, and build/config files were left in place. This was a targeted organization of the uploaded reference material, not a complete reorganization of all project/version folders.

## Additional PDF review — next batch (partial coverage)

This batch adds seven distinct files to the review count (IDs were supplied by Drive search; one large response was truncated at the connector layer, so its extraction cannot be independently assessed in full here):

- **Trading-account email PDF (`Gmail - Trading account MT4.DirectFX`):** This is a personal account-opening notice, not remap/ECU documentation. Its extracted text included a plaintext trading-account password and account identifier. Sensitive values are deliberately not reproduced in this report. Treat the credentials as exposed: change the password immediately through the broker's official channel, revoke sessions if available, and avoid storing or sharing this PDF in general project folders. Drive metadata showed the file as private and owned by the user's account, but that does not negate the exposure in its extracted content. Do not move, trash, or alter it without explicit confirmation.
- **Two same-named Canva design PDFs:** Both `ดูดีไซน์ Canva ของฉันสิ!` items extracted only a short Thai note and a numeric string, not enough to identify design content. They were separate Drive files (one was much larger); no duplicate conclusion can be drawn without checksums or visual inspection.
- **`วิธีคำนวณดอกเบี้ย.pdf`:** Explains simple daily interest as principal × annual rate × days/365, gives a sample, and summarizes average-balance/annual dividend calculations. The extraction contains apparent arithmetic/formatting errors (including a likely malformed monthly dividend line); do not use as a financial calculation authority without checking the original pages and recalculating.
- **`เศรษฐศาสตร์เบื้องต้น By. ม.นครปฐม.pdf`:** Extracted text begins with introductory macroeconomics: circular flow, leakages/injections, GDP/GNP and national-account concepts. The connector's returned payload was truncated in the middle despite the source reporting extraction success, so this is a partial review, not a complete chapter-level summary.
- **Three scan PDFs (`Scan 28…`, two `Scan 29…`):** Extraction yielded no text. They may be image-only or empty; contents are unknown, and OCR/visual review is needed. No conclusions are inferred from filenames.

The reviewed total has increased by seven distinct files in this pass, but this does not establish completion of the 50-PDF set. Search results and partial connector responses are not a completeness proof. Sensitive contents must stay out of further reports and chat.

## Evidence gaps / next checks

1. Review the remaining PDFs and the truncated manuals; distinguish fully reviewed documents from partial extraction.
2. Verify each model/ECU claim against primary manufacturer documentation and exact ECU identifiers.
3. For protocol work, obtain known-good captures/test vectors tied to a specific ECU, validate framing/checksums, and test read-only before any write operation.
4. For pinouts and calibration data, compare against original PDF pages because extracted tables can be misaligned.
5. Do not treat marketing claims, generic manuals, or filenames as proof of tested support.

## Safety note

Incorrect ECU communication, pin connections, or calibration writes can damage the ECU or engine and create road-safety risks. This note is a research summary, not an instruction to flash, modify wiring, or operate a vehicle. Use a bench setup, backups, verified model-specific documentation, and qualified supervision for any further validation.
