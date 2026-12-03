import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { wichtigTreffer, wichtigeAnzahl } from "../lib/wichtig-bedeutung.ts";

test("Teamarbeit trifft nach Bedeutung, Wortanfänge werden nicht doppelt markiert", () => {
  assert.deepEqual(wichtigTreffer([[0.875679, 0.99]], ["Teamarbeit"], ["Zusammenarbeit im Team", "Teamarbeit mit Kunden"], 0.835),
    [{ punkt: "Zusammenarbeit im Team", begriff: "Teamarbeit" }]);
  assert.deepEqual(wichtigTreffer([], [], ["Teamarbeit"], 0.835), []);
  assert.deepEqual(wichtigTreffer([[NaN]], ["Teamarbeit"], ["Buchhaltung"], 0.835), []);
});
test("Zähler zählt Begriffe nur einmal über wörtliche und ähnliche Treffer", () => {
  const text = "Teamarbeit und Kommunikation";
  assert.equal(wichtigeAnzahl(text, ["Teamarbeit", "Kommunikation", "Projektleitung"], [
    { punkt: "Zusammenarbeit im Team", begriff: "Teamarbeit" },
    { punkt: "Projekte koordinieren", begriff: "Projektleitung" },
    { punkt: "Projekte leiten", begriff: "Projektleitung" },
  ]), 3);
});
test("kalibrierte Schwelle trennt zehn künstliche Paare im vorhandenen reduzierten Modell", () => {
  const paare = JSON.parse(readFileSync(new URL("../../tests/fixtures/cv-wichtig-paare.json", import.meta.url), "utf8")) as
    { begriff: string; punkt: string; passend: boolean; wert: number }[];
  assert.equal(paare.filter((p) => p.passend).length, 5);
  assert.equal(paare.filter((p) => !p.passend).length, 5);
  for (const p of paare) assert.equal(wichtigTreffer([[p.wert]], [p.begriff], [p.punkt], 0.835).length > 0, p.passend, p.begriff + " / " + p.punkt);
});
