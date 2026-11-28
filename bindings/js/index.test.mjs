import test from 'node:test';
import assert from 'node:assert/strict';
import { decode, resolve, matchesType } from './index.mjs';
test('version and suffixes', () => {
  const s = decode(JSON.stringify({schema_version:1,palette:'oled-blue',icon_pack:'material-design',colors:{},filetypes:{video:['mp4','ts'],code:['ts'],archive:['tar.gz']}}));
  assert(matchesType(s,'A.MP4','media'));
  assert(matchesType(s,'a.ts','code'));
  assert(matchesType(s,'a.tar.gz','archive'));
  assert(matchesType(s,'plain','unknown'));
  assert.throws(()=>decode('{"schema_version":2}'));
});
test('installed CLI', {skip:process.env.TGC_INTEGRATION !== '1'}, async () => {
  const s = await resolve('js-consumer');
  assert(matchesType(s,'clip.mp4','media'));
  assert(s.colors.background);
});
