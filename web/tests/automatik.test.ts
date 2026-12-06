import test from 'node:test';
import assert from 'node:assert/strict';
import { kannRueckgaengig, normalisiereDomains, gmailLink } from '../lib/automatik.ts';
test('Rückgängig nur bei vollständig unverändertem automatischen Wert',()=>{
  const z={rueckgaengig_am:null,nachher:{status:'angebot',ergebnis:null}};
  assert.equal(kannRueckgaengig(z,{ergebnis:null,status:'angebot'}),true);
  assert.equal(kannRueckgaengig(z,{ergebnis:'zusage',status:'angebot'}),false);
  assert.equal(kannRueckgaengig({...z,rueckgaengig_am:'2026-12-01'},z.nachher),false);
});
test('Firmen-Domains werden vereinheitlicht und private Anbieter ausgeschlossen',()=>{
  assert.deepEqual(normalisiereDomains(' Firma.Example, firma.example, jobs.example '),['firma.example','jobs.example']);
  for(const d of ['gmail.com','https://firma.example','person@firma.example','a..example','-a.example'])assert.throws(()=>normalisiereDomains(d));
});
test('Gmail-Link akzeptiert nur geprüfte Nachrichtenkennungen',()=>{
  assert.equal(gmailLink('abc123'),'https://mail.google.com/mail/u/0/#all/abc123');
  assert.equal(gmailLink('javascript:alert(1)'),null);assert.equal(gmailLink(null),null);
});
