import { test } from "node:test";
import assert from "node:assert/strict";
import { ergebnisFelder, sichtbareKaesten, stelleAlsText } from "../lib/kaesten.ts";

const leer = { kontakte: 0, interviews: 0, anlagen: 0 };

test("gemerkt zeigt nur die Grundkästen", () => {
  assert.deepEqual(sichtbareKaesten("gemerkt", null, {}, false, leer),
    ["kopf", "ablauf", "vorbereiten", "einschaetzung", "kontakte", "verlauf"]);
});

test("Kästen folgen dem Status", () => {
  const b = sichtbareKaesten("beworben", null, {}, false, leer);
  assert.ok(b.includes("bewerbung") && !b.includes("vorbereiten") && !b.includes("interviews"));
  const g = sichtbareKaesten("im_gespraech", null, {}, false, leer);
  assert.ok(g.includes("interviews") && !g.includes("angebot"));
  assert.ok(sichtbareKaesten("angebot", null, {}, false, leer).includes("angebot"));
  assert.ok(sichtbareKaesten("abgeschlossen", null, {}, false, leer).includes("ergebnis"));
});

test("gefüllte Felder und Einträge halten einen Kasten sichtbar", () => {
  assert.ok(sichtbareKaesten("gemerkt", null, { angebot_fix: "80000" }, false, leer).includes("angebot"));
  assert.ok(sichtbareKaesten("beworben", null, { angebot_fix: "80000" }, false, leer).includes("angebot")); // Status zurück
  assert.ok(sichtbareKaesten("gemerkt", null, {}, false, { ...leer, interviews: 1 }).includes("interviews"));
  assert.ok(sichtbareKaesten("gemerkt", null, {}, false, { ...leer, anlagen: 1 }).includes("bewerbung"));
  assert.ok(!sichtbareKaesten("gemerkt", null, { angebot_fix: "" }, false, leer).includes("angebot"));
});

test("Sprung von gemerkt auf abgeschlossen: Ergebnis sichtbar, Bewerbung nur wenn gefüllt", () => {
  const k = sichtbareKaesten("abgeschlossen", "absage", {}, false, leer);
  assert.ok(k.includes("ergebnis") && !k.includes("bewerbung"));
  assert.ok(sichtbareKaesten("abgeschlossen", "absage", { beworben_am: "2026-11-01" }, false, leer).includes("bewerbung"));
});

test("Alle Felder zeigen: alle zehn Kästen in fester Reihenfolge", () => {
  assert.deepEqual(sichtbareKaesten("gemerkt", null, {}, true, leer), [
    "kopf", "ablauf", "vorbereiten", "einschaetzung", "kontakte", "bewerbung", "interviews", "angebot", "ergebnis", "verlauf",
  ]);
});

test("ergebnisFelder je Ergebnis", () => {
  assert.deepEqual(ergebnisFelder("absage"), ["ergebnis", "absagegrund", "feedback"]);
  assert.deepEqual(ergebnisFelder("zurueckgezogen"), ["ergebnis", "rueckzug_grund"]);
  assert.deepEqual(ergebnisFelder("zusage"), ["ergebnis", "feedback"]);
  assert.deepEqual(ergebnisFelder(null), ["ergebnis", "feedback"]);
});

test("stelleAlsText: nur mit verknüpfter Stelle", () => {
  assert.equal(stelleAlsText({ job_id: "abc" }), true);
  assert.equal(stelleAlsText({ job_id: null }), false);
  assert.equal(stelleAlsText({ job_id: "" }), false);
});

test("ergebnisFelder: gefüllte Felder bleiben sichtbar, damit Speichern sie nicht leert", () => {
  assert.deepEqual(ergebnisFelder("zurueckgezogen", { absagegrund: "Stelle besetzt", feedback: "" }), ["ergebnis", "absagegrund", "rueckzug_grund"]);
  assert.deepEqual(ergebnisFelder(null, { rueckzug_grund: "anderes Angebot" }), ["ergebnis", "feedback", "rueckzug_grund"]);
});
