import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { NANO_MEHR, nachRueckfrage, RUECKFRAGE_TEXT, grenzDatenAus, chromeAngebot, genauerPruefen, type GrenzDaten } from "../lib/cv-genauer.ts";

const global = globalThis as typeof globalThis & { LanguageModel?: unknown };
afterEach(() => { delete global.LanguageModel; });

const anforderungen = [{ id: "a1", text: "Führerschein Klasse B", muss: true }, { id: "a2", text: "SQL", muss: true }];
const text = "Führerschein Klasse B nicht vorhanden.\nSQL täglich.";
const cvs = [{ id: "cv1", text, hash: "c1", standard: true }];
const eintragOffen = { farbe: "gelb" as const, grund: "nicht_automatisch", beleg: "Führerschein Klasse B nicht vorhanden.", begruendung: "nicht automatisch prüfbar" };
const gruen = { farbe: "gruen" as const, grund: "belegt", beleg: "SQL täglich.", begruendung: "" };
const vorhanden = { weg: "browser", id: 1, erstellt: "2026-11-26T00:00:00Z", empfohlen: ["cv1"], anforderungs_hash: "h1", cv_hashes: { cv1: "c1" },
  anforderungen: [{ id: "a1", je_cv: { cv1: eintragOffen } }, { id: "a2", je_cv: { cv1: gruen } }] };
const stand = { art: "bereit" as const, cvs: cvs.map((c) => ({ ...c, name: "CV", standard: true })), anforderungen, anforderungsHash: "h1", vorhanden };

test("Admin bekommt nie ein Angebot; ebenso nicht ohne offenen Grenzfall oder bei Schätzung", () => {
  assert.equal(grenzDatenAus(true, stand), null);
  assert.equal(grenzDatenAus(false, { ...stand, vorhanden: { ...vorhanden, weg: "schaetzung" } }), null);
  assert.equal(grenzDatenAus(false, { ...stand, vorhanden: { ...vorhanden, anforderungen: [{ id: "a2", je_cv: { cv1: gruen } }] } }), null);
  assert.equal(grenzDatenAus(false, { ...stand, art: "ohne" } as never), null);
  const d = grenzDatenAus(false, stand)!;
  assert.deepEqual(d.anforderungen.map((a) => a.id), ["a1"]);
  assert.deepEqual(d.belege, { cv1: [{ id: "a1", beleg: eintragOffen.beleg }] });
});

test("ladbar ohne Klick: kein create, Angebot nur wenn Server Grenzfälle meldet", async () => {
  let creates = 0;
  global.LanguageModel = { availability: async () => "downloadable", create: async () => { creates++; return { destroy() {} }; } };
  const daten = grenzDatenAus(false, stand)!;
  assert.deepEqual(await chromeAngebot(async () => daten), { stufe: "ladbar", daten });
  assert.equal(creates, 0);
  assert.equal(await chromeAngebot(async () => null), null);
  global.LanguageModel = { availability: async () => "unavailable", create: async () => { creates++; } };
  let gefragt = false;
  assert.equal(await chromeAngebot(async () => { gefragt = true; return daten; }), null);
  assert.equal(gefragt, false); // ohne Chrome-KI gar nicht erst den Server fragen
});

test("nach dem Laden: Grenzfall wird neu geprüft, Rest bleibt, gespeichert wird mit gleichem Aufbau", async () => {
  const rot = [{ id: "a1", cv: "cv1", farbe: "rot", grund: "nicht_erfuellt", beleg: eintragOffen.beleg, begruendung: "Im CV verneint." }];
  global.LanguageModel = { availability: async () => "available", create: async () => ({ prompt: async () => JSON.stringify(rot), destroy() {} }) };
  let gespeichert: unknown = null;
  const r = await genauerPruefen(grenzDatenAus(false, stand) as GrenzDaten, async (d) => { gespeichert = d; return { art: "gespeichert" }; });
  assert.equal(r, "fertig");
  const g = gespeichert as { weg: string; anforderungen: { id: string; je_cv: Record<string, { farbe: string }> }[] };
  assert.equal(g.weg, "browser");
  assert.equal(g.anforderungen[0].je_cv.cv1.farbe, "rot");
  assert.equal(g.anforderungen[1].je_cv.cv1.farbe, "gruen");
});

test("Chrome kann nicht prüfen: Zelle bleibt nicht_automatisch, Fehler beim Speichern wird gemeldet", async () => {
  global.LanguageModel = { availability: async () => "available", create: async () => { throw new Error("x"); } };
  let gespeichert: { anforderungen: { je_cv: Record<string, { grund: string }> }[] } | null = null;
  assert.equal(await genauerPruefen(grenzDatenAus(false, stand)!, async (d) => { gespeichert = d as never; return { art: "gespeichert" }; }), "fertig");
  assert.equal(gespeichert!.anforderungen[0].je_cv.cv1.grund, "nicht_automatisch");
  assert.equal(await genauerPruefen(grenzDatenAus(false, stand)!, async () => ({ art: "fehler" })), "fehler");
});

test("bereit: Angebot meldet Stufe bereit, Nachprüfung läuft ohne create-Download; Admin (Server null) nutzt das Modell nie", async () => {
  let creates = 0, prompts = 0;
  global.LanguageModel = { availability: async () => "available", create: async () => { creates++; return { prompt: async () => { prompts++; return "[]"; }, destroy() {} }; } };
  const daten = grenzDatenAus(false, stand)!;
  const a = await chromeAngebot(async () => daten);
  assert.equal(a?.stufe, "bereit");
  assert.equal(creates, 0); // Angebot allein lädt und prüft nichts
  assert.equal(await genauerPruefen(a!.daten, async () => ({ art: "gespeichert" })), "fertig");
  assert.equal(creates, 1); assert.equal(prompts, 1); // eine Prüf-Sitzung, kein Download-Aufruf mit monitor
  creates = 0; prompts = 0;
  assert.equal(await chromeAngebot(async () => grenzDatenAus(true, stand)), null);
  assert.equal(creates + prompts, 0);
});

test("Rückfrage: Text nennt Modell und Speicher; Abbrechen ruft nichts auf; Jetzt laden erzeugt genau einmal create", async () => {
  assert.match(RUECKFRAGE_TEXT, /Gemini Nano/); assert.match(RUECKFRAGE_TEXT, /22 GB/); assert.match(RUECKFRAGE_TEXT, /kein Rot/);
  let creates = 0;
  global.LanguageModel = { availability: async () => "downloadable", create: async () => { creates++; return { destroy() {} }; } };
  // Der erste Klick im Knopf setzt nur den Anzeigezustand und ruft nichts aus der Bibliothek auf.
  assert.equal(await nachRueckfrage("abbrechen", () => {}), null);
  assert.equal(creates, 0);
  assert.equal(await nachRueckfrage("laden", () => {}), true);
  assert.equal(creates, 1);
});

test("Nano-Erklärung nennt die vier Anwendungsfälle und die Testphase; reiner Text startet nie einen Download", () => {
  let creates = 0;
  global.LanguageModel = { availability: async () => "downloadable", create: async () => { creates++; return { destroy() {} }; } };
  const alles = [NANO_MEHR.einleitung, ...NANO_MEHR.punkte, NANO_MEHR.schluss].join(" ");
  for (const w of ["zusammenfassen", "umformulieren", "Korrekturlesen", "Freie Fragen", "Testphase"]) assert.match(alles, new RegExp(w));
  assert.equal(NANO_MEHR.punkte.length, 4);
  assert.equal(creates, 0); // Der Umschalter im Kasten ruft nichts aus cv-chrome auf, nur setMehr.
});
