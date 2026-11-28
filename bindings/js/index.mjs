import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { homedir } from 'node:os';
import { join } from 'node:path';
const run = promisify(execFile);
export const MAX_SNAPSHOT_BYTES = 4 * 1024 * 1024;
export function decode(raw) {
  if (Buffer.byteLength(raw) > MAX_SNAPSHOT_BYTES) throw new Error('snapshot too large');
  const s = JSON.parse(raw);
  if (s?.schema_version !== 1 || typeof s.palette !== 'string' ||
      typeof s.icon_pack !== 'string' || !s.colors || !s.filetypes)
    throw new Error('unsupported or incomplete snapshot');
  return s;
}
export async function resolve(appId = '', { timeout = 10000, signal } = {}) {
  const args = ['config', 'resolve', '--json'];
  if (appId) args.push('--app', appId);
  const options = { timeout, signal, maxBuffer: MAX_SNAPSHOT_BYTES, encoding: 'utf8' };
  let output;
  try { output = await run('termux-gui-config', args, options); }
  catch (err) {
    if (err.code !== 'ENOENT') throw err;
    output = await run(join(homedir(), '.local', 'bin', 'termux-gui-config'), args, options);
  }
  return decode(output.stdout);
}
export function matchesType(s, filename, category) {
  const name = filename.toLowerCase(), kind = category.toLowerCase();
  if (kind === 'media') return ['image','video','audio'].some(k => matchesType(s, name, k));
  if (kind === 'unknown') return !Object.keys(s.filetypes).some(k => k !== 'unknown' && k !== 'media' && matchesType(s,name,k));
  const suffixes = Object.hasOwn(s.filetypes,kind) ? s.filetypes[kind] : [];
  return suffixes.some(ext => name.endsWith('.' + ext.toLowerCase().replace(/^\./,'')));
}
