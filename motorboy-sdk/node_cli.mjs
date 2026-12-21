#!/usr/bin/env node
import { decodeDtcRecord, decodePidRecord, OBDDecodeError } from './node_core.mjs';
import { decodeHondaDtcPayload, HondaDtcPayloadError } from './honda_dtc_core.mjs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { readFileSync } from 'node:fs';

const VERSION = readFileSync(new URL('../VERSION', import.meta.url), 'utf8').trim();
const EDITION = readFileSync(new URL('../EDITION', import.meta.url), 'utf8').trim();
const help = 'Usage: node motorboy-sdk/node_cli.mjs version\n       node motorboy-sdk/node_cli.mjs obd2 decode-pid --pid HEX --response "41 PID DATA..."\n       node motorboy-sdk/node_cli.mjs obd2 decode-dtc --response "43 DTC..."\n       node motorboy-sdk/node_cli.mjs honda-kline decode-dtc --status current|past --payload HEX';

function parseFlags(args, allowed) {
  const out = {};
  for (let i = 0; i < args.length; i += 1) {
    const key = args[i];
    if (!allowed.includes(key) || i + 1 >= args.length || args[i + 1].startsWith('--')) {
      throw new OBDDecodeError(`invalid_argument_${key}`);
    }
    if (Object.hasOwn(out, key)) throw new OBDDecodeError(`duplicate_argument_${key}`);
    out[key] = args[++i];
  }
  return out;
}

export function run(argv) {
  try {
    if (argv.length === 1 && (argv[0] === '--help' || argv[0] === '-h')) {
      return { payload: { ok: true, help }, exitCode: 0 };
    }
    if (argv.length === 1 && (argv[0] === 'version' || argv[0] === '--version')) {
      return { payload: { ok: true, product: 'remap-core', version: VERSION, edition: EDITION,
        display_version: `remap-core v${VERSION} (edition ${EDITION})` }, exitCode: 0 };
    }
    if (argv[0] === 'honda-kline' && argv[1] === 'decode-dtc') {
      const flags = parseFlags(argv.slice(2), ['--status', '--payload']);
      if (!flags['--status'] || !flags['--payload']) throw new HondaDtcPayloadError('status_and_payload_required');
      const payload = decodeHondaDtcPayload(flags['--payload'], flags['--status']);
      return { payload, exitCode: 0 };
    }
    if (argv[0] !== 'obd2' || !['decode-pid', 'decode-dtc'].includes(argv[1])) {
      return { payload: { ok: false, error_code: 'invalid_command', error: help }, exitCode: 2 };
    }
    const command = argv[1];
    const flags = parseFlags(argv.slice(2), ['--pid', '--response']);
    if (!flags['--response']) throw new OBDDecodeError('missing_argument_--response');
    let payload;
    if (command === 'decode-pid') {
      if (!flags['--pid']) throw new OBDDecodeError('missing_argument_--pid');
      const token = flags['--pid'].replace(/^0x/i, '');
      if (!/^[0-9a-f]{1,2}$/i.test(token)) throw new OBDDecodeError('pid_must_be_1_or_2_hex_digits');
      payload = decodePidRecord(flags['--response'], Number.parseInt(token, 16));
    } else {
      if (flags['--pid']) throw new OBDDecodeError('--pid_not_valid_for_decode_dtc');
      payload = decodeDtcRecord(flags['--response']);
    }
    return { payload, exitCode: 0 };
  } catch (error) {
    const message = error instanceof Error ? error.message : 'unexpected_error';
    const hondaError = error instanceof HondaDtcPayloadError;
    const code = error instanceof OBDDecodeError ? error.code : hondaError ? 'invalid_honda_kline_dtc_payload' : 'internal_error';
    return {
      payload: { ok: false, operation: hondaError ? 'honda_kline.decode_dtc_payload' : 'obd2.decode', read_only: true, hardware_access: false, error_code: code, error: message },
      exitCode: 3,
    };
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const result = run(process.argv.slice(2));
  process.stdout.write(`${JSON.stringify(result.payload)}\n`);
  process.exitCode = result.exitCode;
}
