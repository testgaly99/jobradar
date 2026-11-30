import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { basename } from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const script = fileURLToPath(new URL('./modern_web_guidance.mjs', import.meta.url));
const keineKinder = 'data:text/javascript,' + encodeURIComponent(`
  import cp from 'node:child_process';
  import { syncBuiltinESMExports } from 'node:module';
  cp.spawn = () => { throw new Error('Unerwarteter Hintergrundprozess/Telemetrie'); };
  syncBuiltinESMExports();
`);
const run = (...args) => {
  const env = { ...process.env, DISABLE_TELEMETRY: '0' };
  delete env.NODE_TEST_CONTEXT; // Sonst schaltet das CLI schon wegen node:test Telemetrie ab.
  return spawnSync(process.execPath, ['--import', keineKinder, script, ...args], {
    encoding: 'utf8', env, timeout: 30000,
  });
};

test('findet die Dialog-Anleitung auch bei zuvor eingeschalteter Telemetrie', () => {
  const result = run('search', 'accessible modal dialog');
  assert.equal(result.status, 0, result.stderr);
  assert.ok(JSON.parse(result.stdout).some(item => item.id === 'dialog'));
});

test('liefert die gespeicherte Anleitung ohne Netz', () => {
  const result = run('retrieve', 'dialog');
  assert.equal(result.status, 0, result.stderr);
  const file = result.stdout.match(/saved to (.+?) to prevent/)?.[1];
  if (file) assert.match(basename(file), /^mwg-guide-\d+-\d+\.md$/);
  assert.match(file ? readFileSync(file, 'utf8') : result.stdout, /showModal\(\)/);
});

test('erlaubt weder Projektscans noch Installationsbefehle', () => {
  for (const command of ['legacy-scan', 'install']) {
    const result = run(command, '.');
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Nur search, retrieve und list/);
  }
});

test('listet den lokalen Katalog', () => {
  const result = run('list');
  assert.equal(result.status, 0, result.stderr);
  assert.ok(JSON.parse(result.stdout).some(item => item.id === 'dialog'));
});
