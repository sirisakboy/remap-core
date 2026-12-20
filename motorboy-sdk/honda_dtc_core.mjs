// Honda motorcycle K-Line DTC payload decoder from raw eculib Honda get_faults layout.
// Input is response-data bytes after the transport has removed response framing/checksum.

export class HondaDtcPayloadError extends Error {
  constructor(message) {
    super(message);
    this.name = 'HondaDtcPayloadError';
  }
}

function bytesFrom(payload) {
  if (typeof payload !== 'string') throw new HondaDtcPayloadError('payload_must_be_hex_string');
  const compact = payload.replace(/\s+/g, '');
  if (!/^(?:[0-9a-f]{2})*$/i.test(compact)) throw new HondaDtcPayloadError('payload_must_be_even_length_hex');
  return Buffer.from(compact, 'hex');
}

export function decodeHondaDtcPayload(payloadInput, status) {
  if (status !== 'current' && status !== 'past') {
    throw new HondaDtcPayloadError('status_must_be_current_or_past');
  }
  const payload = bytesFrom(payloadInput);
  if (payload.length < 9) throw new HondaDtcPayloadError('honda_dtc_payload_requires_at_least_9_data_bytes');
  const dtcs = [];
  for (const offset of [3, 5, 7]) {
    const code = payload[offset];
    const subcode = payload[offset + 1];
    if (code !== 0) dtcs.push(`${String(code).padStart(2, '0')}-${String(subcode).padStart(2, '0')}`);
  }
  return {
    ok: true,
    operation: 'honda_kline.decode_dtc_payload',
    read_only: true,
    hardware_access: false,
    code_system: 'Honda_KLine_numeric_code_subcode',
    source_layout: 'eculib_honda_get_faults_response_data',
    profile_applicability: 'not_established',
    status,
    terminator_seen: payload[2] === 0,
    raw_payload: [...payload],
    dtcs,
  };
}
