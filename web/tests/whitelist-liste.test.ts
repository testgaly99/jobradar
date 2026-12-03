import test from "node:test";
import assert from "node:assert/strict";
import { passt, sortiereFirmen } from "../lib/whitelist-liste.ts";

test("passt: Teilstring, Groß/Klein egal, Umlaute", () => {
  assert.equal(passt("Müller & Söhne GmbH", "MÜLL"), true);
  assert.equal(passt("Müller & Söhne GmbH", "söhne"), true);
  assert.equal(passt("Bosch", "siemens"), false);
  assert.equal(passt("Bosch", "  "), true);
  assert.equal(passt("Bosch", ""), true);
});

test("sortiereFirmen: Angehakte zuerst, dann alphabetisch, Eingabe unverändert", () => {
  const ein = [{ name: "Zeiss", whitelist: null }, { name: "Äpfel AG", whitelist: false }, { name: "Bosch", whitelist: true }, { name: "Adidas", whitelist: true }];
  const aus = sortiereFirmen(ein);
  assert.deepEqual(aus.map((f) => f.name), ["Adidas", "Bosch", "Äpfel AG", "Zeiss"]);
  assert.equal(ein[0].name, "Zeiss");
});
