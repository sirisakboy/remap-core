# PCX 160 K1ZG-N21 pilot test — evidence record

**Status: NOT RUN on a real vehicle.** No vehicle, ECU, K-Line interface, or hardware capture is attached to this workspace. Fake-transport unit tests are not evidence of vehicle compatibility.

## Scope implemented

`protocol/iso9141.py` currently provides:

- separate adapter commands `ATSP3`, `ATAT1`, and `ATST32`;
- a transport contract for the Honda wake-up sequence and single raw K-Line frame exchange;
- frame construction for one table request at a time: `72 05 71 <table> <checksum>`;
- modulo-256 additive checksum validation and response length/service/table checks;
- a minimum 180 ms gap between individual requests;
- typed timeout and malformed-frame errors.

It does **not** decode returned table payloads, read/clear DTCs, write calibration, or implement an ELM327 raw-frame bridge. Existing `CheapELM327.request_obd()` is intentionally not used: ELM ISO9141 mode may add/remove framing, and that behavior has not been proven compatible with the Honda Keihin frame stream.

## Source and compatibility limit

The public reference `AutotronicCommunity/Honda_Keihin_KLine_Protocol` documents a 10,400-baud Honda Keihin example (ECM identifier `K25 901`), wake-up and initialization frames, single table reads, and an 8-bit additive complement checksum. This is the source of the protocol constants/vectors used by the fake tests. It does **not** establish that the ECU fitted to the user's PCX 160 K1ZG-N21 uses the same ECU firmware, frame exchange behavior, or table definitions. Exact ECU hardware/software identity must be captured before treating this pilot as compatible.

The adapter must implement the raw transport hooks documented in `iso9141.py`, including the Honda wake pulse; merely accepting the three AT commands is not sufficient. Do not connect the current generic OBD facade or send arbitrary table IDs as a substitute.

## Vehicle test gate / record to complete

Do not perform an ECU write or calibration change. Use only an authorized, correctly fused and electrically verified diagnostic interface. Keep the engine stopped for the initial connection and capture. If K-Line voltage/pinout, adapter behavior, or vehicle state is uncertain, stop and obtain the exact wiring/ECU service information first.

| Evidence | Value |
|---|---|
| Test date / technician | Not recorded |
| Vehicle identity (market/year/VIN redacted as appropriate) | PCX 160 K1ZG-N21 — user-designated pilot; not independently verified |
| ECU label / part number / HW ID / SW or calibration ID | Not captured |
| Adapter model, firmware, wiring and raw-frame capability | Not captured; required before test |
| Wake pulse capture and ECU wake reply | Not captured |
| Link-init request/reply bytes | Not captured |
| Single table ID and raw request/reply (one at a time) | Not captured |
| Inter-request timestamps (verify >= 180 ms) | Fake test only; no vehicle trace |
| Checksum/length validation outcome | Fake vectors only; no vehicle trace |
| Repeatability / timeout / key-cycle result | Not tested |
| Read-back comparison / independent reference | Not tested |

Only after this record contains raw captures for the exact ECU, independent confirmation of framing and identity, and repeatable read-only results should the profile status be reconsidered. A successful diagnostic read does not validate map definitions, offsets, checksum algorithms for firmware writes, or safe flashing.
