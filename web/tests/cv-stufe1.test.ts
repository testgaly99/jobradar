import assert from "node:assert/strict";
import { test } from "node:test";
import fall from "../../tests/fixtures/cv-aehnlichkeiten.json" with { type: "json" };
import { bewerte, fachbegriffe, waehle, type Bewertung } from "../lib/cv-stufe1.ts";

test("Stufe 1 liefert Bewertungen und Empfehlungen des Python-Abnahmefalls", () => {
  const bewertungen = Object.fromEntries(fall.cvs.map((cv) => [cv.id, bewerte(fall.anforderungen, cv.profil, cv.aehnlich)]));
  assert.deepEqual(bewertungen, fall.stufe1.bewertungen);
  assert.deepEqual(waehle(bewertungen, fall.anforderungen), fall.stufe1.empfohlen);
  assert.deepEqual(waehle(bewertungen, fall.anforderungen, "cv-projekte"), fall.stufe1.empfohlen_mit_standard);
});

test("Fachbegriffe folgen der Unicode-Wortgrenze aus Python", () => {
  assert.deepEqual(fachbegriffe("éSQL, SQL, C++, C#, S/4HANA und .NET – C1, SQL, .NETé"),
    ["SQL", "C++", "C#", "S/4HANA", ".NET", "C1", "NET"]);
  assert.deepEqual(fachbegriffe("𐐀C1, ein_SQL und .NET²"), ["NET"]);
});

test("Stufe 1 prüft das wörtliche Zitat und nur neu hinzugekommene Verneinungen", () => {
  const aus = (text: string, beleg: string) => bewerte([{ id: "a", text }], [{ aussage: "Test", beleg }], [[0.99]])[0].stufe;
  assert.equal(aus("Erfahrung mit SQL", "Erfahrung mit Abfragen"), "grenzfall");
  assert.equal(aus("Erfahrung mit SQL", "Erfahrung mit sql"), "sicher");
  assert.equal(aus("SQL vorhanden", "SQL NİCHT vorhanden"), "grenzfall");
  assert.equal(aus("SQL nicht nötig", "SQL NıCHT nötig"), "sicher");
  assert.equal(aus("Erfahrung mit SQL", "SQL mit ähnlichNICHT und NICHTΩ"), "sicher");
});

test("Schwellen verwenden den Rohwert und die Ausgabe rundet wie Python", () => {
  const anf = [{ id: "a", text: "Datenanalysen" }];
  const profil = ["Regelmäßige Datenanalysen durchgeführt", "Andere Datenanalysen durchgeführt"]
    .map((beleg) => ({ aussage: beleg, beleg }));
  assert.deepEqual(bewerte(anf, profil, [[0.879999, 0.879999]])[0],
    { id: "a", stufe: "grenzfall", beleg: profil[0].beleg, wert: 0.88 });
  assert.equal(bewerte(anf, profil, [[0.88, 0.879999]])[0].stufe, "sicher");
  assert.equal(bewerte(anf, profil, [[0.86, 0.859999]])[0].stufe, "grenzfall");
  assert.deepEqual(bewerte(anf, profil, [[0.859999, 0.859998]])[0],
    { id: "a", stufe: "nicht_belegt", beleg: null, wert: 0.86 });
  assert.equal(bewerte(anf, profil, [[0.90625, 0]])[0].wert, 0.9062);
  assert.equal(bewerte(anf, profil, [[0.84375, 0]])[0].wert, 0.8438);
  assert.equal(bewerte(anf, profil, [[-0.90625, -1]])[0].wert, -0.9062);
  assert.deepEqual(bewerte(anf, [], [[]]), [{ id: "a", stufe: "nicht_belegt", beleg: null, wert: 0 }]);
});

test("Auswahl bevorzugt sichere Muss-, dann Soll-Anforderungen und den Standard", () => {
  const anf = [{ id: "m1" }, { id: "m2", muss: true }, { id: "m3", muss: true }, { id: "s1", muss: false }];
  const sicher = (...ids: string[]): Bewertung[] => ids.map((id) => ({ id, stufe: "sicher", beleg: "Ein gültiger Beleg", wert: 1 }));
  assert.deepEqual(waehle({ a: sicher("m1"), b: sicher("m1") }, anf), ["a", "b"]);
  assert.deepEqual(waehle({ a: sicher("m1"), b: sicher("m1") }, anf, "b"), ["b", "a"]);
  assert.deepEqual(waehle({ a: sicher("m1", "s1"), b: sicher("m1", "m2") }, anf, "a"), ["b", "a"]);
  assert.deepEqual(waehle({ a: sicher("m1"), b: sicher("m1", "s1") }, anf, "a"), ["b", "a"]);
  assert.deepEqual(waehle({ a: sicher("m1"), b: sicher("m1", "m2", "m3") }, anf), ["b"]);
  assert.deepEqual(waehle({}, anf), []);
});
