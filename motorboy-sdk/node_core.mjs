// Independent Node.js implementation of the read-only generic OBD-II decode core.
// This decodes already-received SAE response bytes; it does not open hardware.

export const PID_META = Object.freeze({
  0x05: { name: 'coolant_temperature', unit: 'degC', formula: 'A - 40', width: 1 },
  0x0b: { name: 'manifold_absolute_pressure', unit: 'kPa', formula: 'A', width: 1 },
  0x0c: { name: 'engine_speed', unit: 'rpm', formula: '(256*A + B) / 4', width: 2 },
  0x11: { name: 'throttle_position', unit: 'percent', formula: '100*A / 255', width: 1 },
  0x42: { name: 'control_module_voltage', unit: 'V', formula: '(256*A + B) / 1000', width: 2 },
});

export class OBDDecodeError extends Error {
  constructor(message, code = 'invalid_or_unsupported_obd_response') {
    super(message);
    this.name = 'OBDDecodeError';
    this.code = code;
  }
}

function decodeHex(response) {
  if (typeof response !== 'string' && !(response instanceof Uint8Array)) {
    throw new OBDDecodeError('response_must_be_string_or_bytes');
  }
  const text = typeof response === 'string'
    ? response
    : new TextDecoder('ascii', { fatal: true }).decode(response);
  const normalized = text.replace(/SEARCHING\.\.\./ig, ' ').replace(/[>\r\n]/g, ' ');
  const tokens = normalized.trim().split(/\s+/).filter(Boolean);
  if (!tokens.length) throw new OBDDecodeError('empty_response');
  if (tokens.some(t => ['NO', 'DATA', 'UNABLE', 'ERROR', 'STOPPED'].includes(t.toUpperCase()))) {
    throw new OBDDecodeError('adapter_reported_error');
  }
  const compact = tokens.join('');
  if (!/^[0-9a-f]+$/i.test(compact) || compact.length % 2 !== 0) {
    throw new OBDDecodeError('malformed_hex_or_unhandled_headers');
  }
  return Buffer.from(compact, 'hex');
}

function payloadFor(response, service) {
  const data = decodeHex(response);
  if (data[0] === 0x7f) {
    if (data.length !== 3) throw new OBDDecodeError('malformed_negative_response');
    throw new OBDDecodeError(`negative_response_service_${data[1].toString(16).toUpperCase().padStart(2, '0')}_nrc_${data[2].toString(16).toUpperCase().padStart(2, '0')}`);
  }
  if (data[0] !== service) {
    throw new OBDDecodeError(`wrong_response_service_expected_${service.toString(16).toUpperCase().padStart(2, '0')}_got_${data[0].toString(16).toUpperCase().padStart(2, '0')}`);
  }
  return data.subarray(1);
}

function recordBase(operation, service, rawBytes) {
  return {
    ok: true,
    operation,
    read_only: true,
    hardware_access: false,
    standard_scope: 'generic_SAE_OBDII_reference',
    vehicle_applicability: 'not_established',
    service: { mode: service.mode, response_hex: service.hex },
    raw_bytes: [...rawBytes],
  };
}

export function decodePidRecord(response, pid) {
  if (!Number.isInteger(pid) || pid < 0 || pid > 255) {
    throw new OBDDecodeError('pid_must_be_integer_0_to_255');
  }
  const meta = PID_META[pid];
  if (!meta) throw new OBDDecodeError(`Mode 01 PID 0x${pid.toString(16).toUpperCase().padStart(2, '0')} is not implemented`);
  const payload = payloadFor(response, 0x41);
  if (payload.length !== meta.width + 1 || payload[0] !== pid) {
    throw new OBDDecodeError(`expected_41_${pid.toString(16).toUpperCase().padStart(2, '0')}_plus_${meta.width}_data_bytes`);
  }
  const a = payload[1];
  const value = meta.width === 1
    ? (pid === 0x05 ? a - 40 : pid === 0x0b ? a : 100 * a / 255)
    : (256 * a + payload[2]) / (pid === 0x0c ? 4 : 1000);
  return {
    ...recordBase('obd2.decode_pid', { mode: 1, hex: '41' }, payload.subarray(1)),
    pid: { decimal: pid, hex: pid.toString(16).toUpperCase().padStart(2, '0'), name: meta.name, unit: meta.unit, formula: meta.formula },
    value,
  };
}

function dtcFromPair(a, b) {
  const prefixes = 'PCBU';
  const system = prefixes[(a >> 6) & 3];
  const digit = (a >> 4) & 3;
  return `${system}${digit}${(a & 0x0f).toString(16).toUpperCase()}${(b >> 4).toString(16).toUpperCase()}${(b & 0x0f).toString(16).toUpperCase()}`;
}

export function decodeDtcRecord(response) {
  const payload = payloadFor(response, 0x43);
  if (payload.length % 2) throw new OBDDecodeError('Mode 03 response has an incomplete DTC pair');
  const dtcs = [];
  for (let i = 0; i < payload.length; i += 2) {
    if (payload[i] !== 0 || payload[i + 1] !== 0) dtcs.push(dtcFromPair(payload[i], payload[i + 1]));
  }
  return { ...recordBase('obd2.decode_dtc', { mode: 3, hex: '43' }, payload), dtcs };
}
