import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { chromeStatus, chromeLaden, antwortPruefen, pruefeGrenzfaelle } from "../lib/cv-chrome.ts";
const ziel = [{ id: "a1", text: "Führerschein Klasse B", muss: true }];
const texte = { cv1: "Führerschein Klasse B nicht vorhanden.\nPRIVATE_NOT_FOR_PROMPT.", cv2: "Erfahrung in der Buchhaltung." };
const rot = { id: "a1", cv: "cv1", farbe: "rot", grund: "nicht_erfuellt", beleg: "Führerschein Klasse B nicht vorhanden.", begruendung: "Im CV ausdrücklich verneint." };
const belege = { cv1: [{ id: "a1", beleg: rot.beleg }] };
const global = globalThis as typeof globalThis & { LanguageModel?: unknown };
afterEach(() => { delete global.LanguageModel; });
test("ohne Chrome bleibt jede offene Bewertung gelb", async () => {
  assert.equal(await chromeStatus(), "nein");
  assert.equal(await chromeLaden(() => {}), false);
  const ergebnis = await pruefeGrenzfaelle(ziel, {}, texte);
  assert.equal(ergebnis.a1.cv1.farbe, "gelb");
  assert.equal(ergebnis.a1.cv1.grund, "nicht_automatisch");
});
test("Statusprüfung startet niemals den Download; erst explizites Laden erzeugt eine Sitzung", async () => {
  let creates = 0, destroys = 0;
  global.LanguageModel = { availability: async () => "downloadable", create: async (optionen: { monitor: (m: unknown) => void }) => {
    creates++;
    optionen.monitor({ addEventListener: (_n: string, cb: (e: unknown) => void) => cb({ loaded: 0.4 }) });
    return { destroy: () => { destroys++; } };
  } };
  assert.equal(await chromeStatus(), "ladbar"); assert.equal(creates, 0);
  const fortschritt: number[] = [];
  assert.equal(await chromeLaden((f) => fortschritt.push(f)), true);
  assert.ok(fortschritt.includes(0.4)); assert.equal(creates, 1); assert.equal(destroys, 1);
});
test("Belege müssen aus genau dieser CV-Version stammen; Rot braucht Beleg und Begründung", () => {
  assert.equal(antwortPruefen([rot], ziel, texte).a1.cv1.farbe, "rot");
  for (const falsch of [{ ...rot, beleg: "erfunden" }, { ...rot, begruendung: "" }, { ...rot, beleg: " " }, { ...rot, beleg: null }, { ...rot, cv: "cv2" }, { ...rot, grund: "belegt" }]) {
    const erg = antwortPruefen([falsch], ziel, texte);
    assert.equal(erg.a1[falsch.cv].farbe, "gelb");
  }
  assert.equal(antwortPruefen([rot], ziel, { cv1: "" }).a1.cv1.grund, "nicht_pruefbar");
});
test("bereites Modell bekommt deutsche Sprachoptionen, JSON-Schema, versionsreine Daten und wird geschlossen", async () => {
  let geschlossen = false;
  global.LanguageModel = { availability: async (o: unknown) => {
    assert.match(JSON.stringify(o), /de/); return "available";
  }, create: async (o: unknown) => {
    assert.match(JSON.stringify(o), /de/);
    return { prompt: async (prompt: string, opt: { responseConstraint: unknown }) => {
      assert.ok(opt.responseConstraint); assert.ok(prompt.includes(rot.beleg));
      assert.ok(!prompt.includes("PRIVATE_NOT_FOR_PROMPT"));
      assert.ok(!prompt.includes("cv2"));
      return JSON.stringify([rot]);
    }, destroy: () => { geschlossen = true; } };
  } };
  const ergebnis = await pruefeGrenzfaelle(ziel, belege, texte);
  assert.equal(ergebnis.a1.cv1.farbe, "rot"); assert.equal(geschlossen, true);
});
test("fehlgeschlagene oder ungültige Modellantwort bleibt gelb und wird nicht protokolliert", async () => {
  global.LanguageModel = { availability: async () => "available", create: async () => ({ prompt: async () => "kein JSON", destroy() {} }) };
  const ergebnis = await pruefeGrenzfaelle(ziel, {}, texte);
  assert.equal(ergebnis.a1.cv1.grund, "nicht_pruefbar");
});
test("fremde Objekt-Schlüssel und doppelte Antworten werden konservativ verworfen", () => {
  assert.equal(antwortPruefen([{ ...rot, farbe: "toString" }], ziel, texte).a1.cv1.farbe, "gelb");
  assert.equal(antwortPruefen([rot, { ...rot, farbe: "gruen", grund: "belegt" }], ziel, texte).a1.cv1.farbe, "gelb");
});

test("Chrome-KI: übertragbar ist grün mit Beleg und Begründung, sonst gelb (Q463)", () => {
  const ueber = { id: "a1", cv: "cv2", farbe: "gruen", grund: "uebertragbar", beleg: "Erfahrung in der Buchhaltung.", begruendung: "übertragbar: Zahlenarbeit" };
  assert.equal(antwortPruefen([ueber], ziel, texte).a1.cv2.grund, "uebertragbar");
  assert.equal(antwortPruefen([{ ...ueber, begruendung: "" }], ziel, texte).a1.cv2.farbe, "gelb");
  assert.equal(antwortPruefen([{ ...ueber, beleg: null }], ziel, texte).a1.cv2.farbe, "gelb");
  assert.equal(antwortPruefen([{ ...ueber, grund: "zusagbar", beleg: null }], ziel, texte).a1.cv2.farbe, "gelb");
});
test("Begründungen über 500 Zeichen werden gekürzt statt verworfen", () => {
  const lang = "ä".repeat(400) + "😀".repeat(200);
  const e = antwortPruefen([{ ...rot, begruendung: ` ${lang} ` }], ziel, texte).a1.cv1;
  assert.equal(e.farbe, "rot");
  assert.equal(Array.from(e.begruendung).length, 500);
  assert.ok(e.begruendung.startsWith("ä"));
});
