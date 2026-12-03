import { test } from "node:test";
import assert from "node:assert/strict";
import { pruefeBriefkopf, pruefeVorlage } from "../lib/unterlagen.ts";

const form = (o: Record<string, string>) => { const f = new FormData(); for (const [k, v] of Object.entries(o)) f.set(k, v); return f; };

test("Briefkopf: Name Pflicht, E-Mail-Format, alles getrimmt", () => {
  assert.ok("fehler" in pruefeBriefkopf(form({ name: "  " })));
  assert.ok("fehler" in pruefeBriefkopf(form({ name: "Max", email: "x" })));
  assert.deepEqual(pruefeBriefkopf(form({ name: " Max Beispiel ", strasse: " Musterweg 1 ", plz_ort: "80331 München ", email: " max@example.com ", telefon: "", linkedin: "" })), {
    daten: { name: "Max Beispiel", strasse: "Musterweg 1", plz_ort: "80331 München", telefon: null, email: "max@example.com", linkedin: null },
  });
});

test("Vorlage: Name und Text Pflicht, höchstens 20 000 Zeichen, leerer Betreff → Standard", () => {
  assert.deepEqual(pruefeVorlage("A", "B", "x".repeat(20001)), { fehler: "Vorlage ist zu lang (höchstens 20 000 Zeichen)." });
  assert.ok("fehler" in pruefeVorlage("A", "B", "  "));
  assert.ok("fehler" in pruefeVorlage(" ", "B", "Text"));
  assert.deepEqual(pruefeVorlage(" Standard ", "", "Text\n"), { daten: { name: "Standard", betreff: "Bewerbung als {{stelle}}", text: "Text" } });
  assert.ok("daten" in pruefeVorlage("A", "B", "x".repeat(20000)));
});

test('Profilwerte: deutsches Jahresgehalt und vollständige Fristen, ungültige Werte bleiben draußen',()=>{
  const r=pruefeBriefkopf(form({name:'Beispiel',gehalt_wunsch:'85.000',kuendigung_menge:'3',kuendigung_einheit:'monate',kuendigung_termin:'monatsende'}));
  assert.ok('daten' in r);assert.equal(r.daten.gehalt_wunsch,85000);assert.equal(r.daten.kuendigung_menge,3);
  for(const a of [{gehalt_wunsch:'-1'},{gehalt_wunsch:'85.5'},{kuendigung_menge:'25',kuendigung_einheit:'monate',kuendigung_termin:'beliebig'},
    {kuendigung_menge:'3',kuendigung_einheit:'monate',kuendigung_termin:'irgendwann'},{kuendigung_menge:'3'}] as Record<string,string>[])
    assert.ok('fehler' in pruefeBriefkopf(form({name:'Beispiel',...a})));
  const leer=pruefeBriefkopf(form({name:'Beispiel',gehalt_wunsch:'',kuendigung_menge:'',kuendigung_einheit:'',kuendigung_termin:''}));
  assert.ok('daten'in leer);assert.equal(leer.daten.gehalt_wunsch,null);assert.equal(leer.daten.kuendigung_termin,null);
});
