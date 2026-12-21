import test from 'node:test';
import assert from 'node:assert/strict';
import { decodeDtcRecord, decodePidRecord } from './node_core.mjs';
import { run } from './node_cli.mjs';
import { decodeHondaDtcPayload } from './honda_dtc_core.mjs';
import { readFileSync } from 'node:fs';

const lockedVersion = readFileSync(new URL('../VERSION', import.meta.url), 'utf8').trim();
const lockedEdition = readFileSync(new URL('../EDITION', import.meta.url), 'utf8').trim();

test('Node CLI reports the locked repository version from VERSION', () => {
  const result = run(['version']);
  assert.equal(result.exitCode, 0);
  assert.equal(result.payload.version, lockedVersion);
  assert.equal(result.payload.edition, lockedEdition);
  assert.equal(result.payload.display_version, `remap-core v${lockedVersion} (edition ${lockedEdition})`);
});

test('Node decoder matches generic SAE PID formula vectors', () => {
  const cases = [
    [0x05, '41 05 7B', 83, 'degC'],
    [0x0b, '41 0B 64', 100, 'kPa'],
    [0x0c, '41 0C 1A F8', 1726, 'rpm'],
    [0x11, '41 11 80', 12800 / 255, 'percent'],
    [0x42, '41 42 32 1E', 12.83, 'V'],
  ];
  for (const [pid, response, value, unit] of cases) {
    const result = decodePidRecord(response, pid);
    assert.ok(Math.abs(result.value - value) < 1e-10);
    assert.equal(result.pid.unit, unit);
    assert.equal(result.read_only, true);
    assert.equal(result.hardware_access, false);
    assert.equal(result.vehicle_applicability, 'not_established');
  }
});

test('generic SAE DTC decoding is isolated from Honda K-Line codes', () => {
  assert.deepEqual(decodeDtcRecord('43 01 33 00 00').dtcs, ['P0133']);
  assert.deepEqual(decodeDtcRecord('43 00 00').dtcs, []);
});

test('Honda motorcycle K-Line DTC uses numeric code-subcode pairs', () => {
  const result = decodeHondaDtcPayload('00 00 00 13 01 00 00 00 00', 'current');
  assert.deepEqual(result.dtcs, ['19-01']);
  assert.equal(result.code_system, 'Honda_KLine_numeric_code_subcode');
  assert.equal(result.terminator_seen, true);
  assert.equal(result.hardware_access, false);
  assert.equal(result.profile_applicability, 'not_established');
});

test('CLI emits JSON-shaped success/error payloads with fail-closed errors', () => {
  const good = run(['obd2', 'decode-pid', '--pid', '0C', '--response', '41 0C 1A F8']);
  assert.equal(good.exitCode, 0);
  assert.equal(good.payload.value, 1726);
  const bad = run(['obd2', 'decode-pid', '--pid', '0C', '--response', '41 0D 1A F8']);
  assert.equal(bad.exitCode, 3);
  assert.equal(bad.payload.ok, false);
  assert.equal(bad.payload.hardware_access, false);
  assert.equal(run(['write']).exitCode, 2);
  assert.equal(run(['flash']).exitCode, 2);
  assert.equal(run(['clear']).exitCode, 2);
});
