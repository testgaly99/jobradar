import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ohneVolltext, zaehleAbgleich } from '../lib/ohne-volltext.ts';

test('Microsoft-Stellenhost und Unterdomains: kein Volltext', () => {
  assert.equal(ohneVolltext('https://apply.careers.microsoft.com/careers/job/123'), true);
  assert.equal(ohneVolltext('https://careers.microsoft.com/x'), true);
  assert.equal(ohneVolltext('https://CAREERS.Microsoft.com./x'), true);
});
test('andere Hosts, Fremd-Domain mit Microsoft-Namen und ungültige Adressen: Volltext erlaubt', () => {
  assert.equal(ohneVolltext('https://careers.microsoft.com.beispiel.example/job'), false);
  assert.equal(ohneVolltext('https://evilcareers.microsoft.com.example/'), false);
  assert.equal(ohneVolltext('https://notcareers.microsoft.com/'), false);
  assert.equal(ohneVolltext('https://jobs.firma.example/1'), false);
  assert.equal(ohneVolltext('kein url'), false);
  assert.equal(ohneVolltext(''), false);
  assert.equal(ohneVolltext(null), false);
  assert.equal(ohneVolltext(undefined), false);
});

const m = (farbe: string) => ({ farbe, label: '', beleg: null, begruendung: '', cvName: 'CV' });
test('Zählung je Lebenslauf: nur Zahlen, grau zählt als gelb, nichts anderes im Ergebnis', () => {
  const z = zaehleAbgleich({ zustand: 'fertig', spalten: [{ cv: { id: 'a', name: 'CV A', standard: true, hash: 'h' },
    markierungen: { 'Satz eins': m('gruen'), 'Satz zwei': m('gelb'), 'Satz drei': m('rot'), 'Satz vier': m('grau'), 'Satz fünf': m('gruen') } }] } as never);
  assert.deepEqual(z, [{ name: 'CV A', gruen: 2, gelb: 2, rot: 1 }]);
  assert.ok(!JSON.stringify(z).includes('Satz'));
});
test('Zählung ohne fertigen Abgleich: leer', () => {
  assert.deepEqual(zaehleAbgleich(null), []);
  assert.deepEqual(zaehleAbgleich({ zustand: 'offen' }), []);
});
