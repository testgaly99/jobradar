import test from 'node:test';
import assert from 'node:assert/strict';
import { pendelText, passtPendelFilter } from '../lib/pendeln.ts';

const pendeln = { minuten: 35, umstiege: 1, ungefaehr: false, stadt: null };

test('Pendeltext: bekannte Zeit, Umstiege und passende Stadt', () => {
  assert.equal(pendelText(pendeln, false), '🚆 35 Min. · 1 Umstieg');
  assert.equal(pendelText({ ...pendeln, umstiege: 2 }, false), '🚆 35 Min. · 2 Umstiege');
  assert.equal(pendelText({ ...pendeln, umstiege: 0 }, false), '🚆 35 Min. · 0 Umstiege');
  assert.equal(pendelText({ ...pendeln, umstiege: null }, false), '🚆 35 Min.');
  assert.equal(pendelText({ ...pendeln, stadt: 'Beispielstadt' }, false), '🚆 35 Min. · 1 Umstieg nach Beispielstadt');
  assert.equal(pendelText({ ...pendeln, ungefaehr: true }, false), 'ca. 35 Min.');
  assert.equal(pendelText({ ...pendeln, ungefaehr: true, stadt: 'Beispielstadt' }, false), 'ca. 35 Min. nach Beispielstadt');
});

test('Remote hat keinen Pendeltext, fehlende oder ungültige Zeiten bleiben unbekannt', () => {
  assert.equal(pendelText(pendeln, true), null);
  assert.equal(pendelText(null, true), null);
  assert.equal(pendelText(null, false), 'Pendelzeit unbekannt');
  for (const minuten of [null, -1, 181, NaN, Infinity]) {
    assert.equal(pendelText({ ...pendeln, minuten }, false), 'Pendelzeit unbekannt');
  }
  assert.equal(pendelText({ ...pendeln, minuten: 0, umstiege: 0 }, false), '🚆 0 Min. · 0 Umstiege');
});

test('Pendelzeitfilter: Grenze einschließlich, Unbekanntes nach Häkchen', () => {
  assert.equal(passtPendelFilter(null, 30, true, true), true);
  assert.equal(passtPendelFilter(null, 30, true, false), false);
  assert.equal(passtPendelFilter(pendeln, 30, false), false);
  assert.equal(passtPendelFilter(pendeln, 35, false), true);
  assert.equal(passtPendelFilter(pendeln, null, true), true);
  assert.equal(passtPendelFilter({ ...pendeln, minuten: 50 }, 45, false), false);
  for (const p of [null, { ...pendeln, minuten: null }, { ...pendeln, minuten: -1 }, { ...pendeln, minuten: Infinity }]) {
    assert.equal(passtPendelFilter(p, 45, false), true);
    assert.equal(passtPendelFilter(p, null, true), false);
  }
});
