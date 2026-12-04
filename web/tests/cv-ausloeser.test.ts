import { test } from "node:test";
import assert from "node:assert/strict";
import { sollRechnen, auftraegeWaehlen, ergebnisAusStufe1, browserSpeichernMit, passungSortwert, type SpeicherPort, type Gespeichert } from "../lib/cv-ausloeser.ts";

const anf = [{ id: "a1", text: "SQL erforderlich", muss: true }, { id: "a2", text: "Englisch C1", muss: false }];
const cvs = [{ id: "cv1", text: "SQL täglich eingesetzt.", hash: "c1", standard: true }];
const bewertungen = { cv1: [{ id: "a1", stufe: "sicher" as const, beleg: "SQL täglich eingesetzt.", wert: 0.94 },
  { id: "a2", stufe: "grenzfall" as const, beleg: "SQL täglich eingesetzt.", wert: 0.87 }] };
const daten = () => ergebnisAusStufe1(anf, "h1", cvs, bewertungen, ["cv1"], false);

test("gültige Ergebnisse wiederverwenden; Schätzung durch Beleg-Abgleich verbessern", () => {
  assert.equal(sollRechnen({ istAdmin: true, vorhanden: { weg: "claude" }, gueltig: true }), null);
  assert.equal(sollRechnen({ istAdmin: false, vorhanden: { weg: "browser" }, gueltig: true }), null);
  assert.equal(sollRechnen({ istAdmin: true, vorhanden: null, gueltig: false }), "browser-vorlaeufig");
  assert.equal(sollRechnen({ istAdmin: false, vorhanden: null, gueltig: false }), "browser");
  assert.equal(sollRechnen({ istAdmin: true, vorhanden: { weg: "schaetzung" }, gueltig: true }), null);
  assert.equal(sollRechnen({ istAdmin: true, vorhanden: { weg: "browser-vorlaeufig" }, gueltig: true }), null);
  assert.equal(sollRechnen({ istAdmin: true, vorhanden: { weg: "schaetzung" }, gueltig: false }), null);
  assert.equal(sollRechnen({ istAdmin: false, vorhanden: { weg: "schaetzung" }, gueltig: true }), "browser");
  assert.equal(sollRechnen({ istAdmin: false, vorhanden: { weg: "browser" }, gueltig: false }), "browser");
});
test("Warteschlange enthält höchstens20 unterschiedliche Ziele, gemerkte zuerst", () => {
  const k = Array.from({ length: 30 }, (_, i) => ({ schluessel: String(i), gemerkt: i >= 15 }));
  const aus = auftraegeWaehlen([...k, k[15]], 20);
  assert.equal(aus.length, 20); assert.equal(new Set(aus.map((x) => x.schluessel)).size, 20);
  assert.ok(aus.slice(0, 15).every((x) => x.gemerkt));
});
test("Stufe1 markiert nur versionsreine Belege grün und niemals rot", () => {
  const e = daten();
  assert.equal(e.anforderungen[0].je_cv.cv1.farbe, "gruen");
  assert.equal(e.anforderungen[1].je_cv.cv1.grund, "nicht_automatisch");
  const admin = ergebnisAusStufe1(anf, "h1", cvs, bewertungen, ["cv1"], true).anforderungen[1].je_cv.cv1;
  assert.deepEqual([admin.farbe, admin.grund, admin.beleg], ["gelb", "nicht_pruefbar", null]);
  assert.equal(admin.begruendung, "konnte nicht geprüft werden");
  assert.equal(ergebnisAusStufe1(anf, "h1", [{ ...cvs[0], text: "Fremde Version." }], bewertungen, ["cv1"], false).anforderungen[0].je_cv.cv1.farbe, "gelb");
});
test("Sortwert folgt Nachtlauf: Muss-Rot vor Gelb, beste Version und gerade Rundung", () => {
  assert.equal(passungSortwert(anf, daten()), 50);
  const e = daten(); e.anforderungen[0].je_cv.cv1.farbe = "rot";
  assert.equal(passungSortwert(anf, e), 1050);
});

function port(zeile: Gespeichert | null = null) {
  let gespeichert = zeile;
  const p: SpeicherPort = {
    laden: async () => ({ anforderungsHash: "h1", cvHashes: { cv1: "c1" }, vorhanden: gespeichert }),
    einfuegen: async (e) => {
      if (gespeichert) return "konflikt";
      gespeichert = { ...e, id: 1, erstellt: "t1" }; return "gespeichert";
    },
    ersetzen: async (e, alt) => {
      if (gespeichert?.id !== alt.id || gespeichert?.erstellt !== alt.erstellt) return "konflikt";
      gespeichert = { ...e, id: alt.id, erstellt: "t2" }; return "gespeichert";
    },
  };
  return { p, lesen: () => gespeichert, setzen: (e: Gespeichert) => { gespeichert = e; } };
}
test("zwei gleichzeitige Browser-Aufrufe ergeben eine Zeile ohne Fehler", async () => {
  const db = port();
  const ergebnisse = await Promise.all([browserSpeichernMit(daten(), db.p), browserSpeichernMit(daten(), db.p)]);
  assert.ok(db.lesen());
  assert.ok(ergebnisse.every((e) => e.art === "gespeichert" || e.art === "vorhanden"));
});
test("Claude gewinnt auch zwischen erneutem Lesen und Schreiben", async () => {
  const alt: Gespeichert = { ...daten(), id: 1, erstellt: "alt", anforderungs_hash: "veraltet" };
  const db = port(alt);
  const original = db.p.ersetzen;
  db.p.ersetzen = async (e, a) => { db.setzen({ ...daten(), weg: "claude", cv_hashes: { cv1: "c1", __profil_fassung: "3" }, id: 2, erstellt: "claude" }); return original(e, a); };
  const r = await browserSpeichernMit(daten(), db.p);
  assert.equal(r.art, "vorhanden"); assert.equal(db.lesen()?.weg, "claude");
});
test("geänderter CV oder veränderte Anforderungen verhindern verspätete Speicherung", async () => {
  const db = port();
  db.p.laden = async () => ({ anforderungsHash: "h1", cvHashes: { cv1: "NEU" }, vorhanden: null });
  assert.equal((await browserSpeichernMit(daten(), db.p)).art, "veraltet");
  assert.equal(db.lesen(), null);
});

test("merkAuftraege: höchstens 20, „Neu gemerkt“ und „Gemerkt“ vor „Für später“, darin neueste zuerst", async () => {
  const { merkAuftraege } = await import("../lib/cv-ausloeser.ts");
  const tag = (i: number) => `2026-11-${String(i + 1).padStart(2, "0")}T10:00:00+00:00`;
  // 30 Zeilen: die 20 neuesten sind „Für später“, dazu 5 „Neu gemerkt“, 4 „Gemerkt“, 1 ohne Stufe (Migration 026 fehlt)
  const zeilen = Array.from({ length: 30 }, (_, i) => ({ id: `a${i}`, job_id: `j:${i}`, erstellt_am: tag(i),
    merk_stufe: i >= 10 ? "spaeter" : i < 5 ? "neu" : i < 9 ? "gemerkt" : undefined }));
  const aus = merkAuftraege(zeilen);
  assert.equal(aus.length, 20);
  assert.deepEqual(aus.slice(0, 10), [9, 8, 7, 6, 5, 4, 3, 2, 1, 0].map((i) => ({ job_id: `j:${i}` })));
  assert.deepEqual(aus.slice(10), [29, 28, 27, 26, 25, 24, 23, 22, 21, 20].map((i) => ({ job_id: `j:${i}` })));
  // Bewerbung ohne Stelle wird über ihre eigene ID gerechnet; doppelte Stelle nur einmal.
  assert.deepEqual(merkAuftraege([{ id: "b1", job_id: null, erstellt_am: tag(1), merk_stufe: "neu" },
    { id: "b2", job_id: "j:1", erstellt_am: tag(2) }, { id: "b3", job_id: "j:1", erstellt_am: tag(0) }]),
  [{ job_id: "j:1" }, { application_id: "b1" }]);
});

test("Stufe 1 im Browser: Haltung/Bereitschaft grün zusagbar ohne Beleg, Fachliches nicht (Q464)", () => {
  const a = [{ id: "r", text: "Reisebereitschaft", muss: true }, { id: "p", text: "Leidenschaft für Python-Kenntnisse", muss: true }];
  const b = { cv1: [{ id: "r", stufe: "nicht_belegt" as const, beleg: null, wert: 0 }, { id: "p", stufe: "nicht_belegt" as const, beleg: null, wert: 0 }] };
  for (const admin of [true, false]) {
    const e = ergebnisAusStufe1(a, "h1", [{ id: "cv1", text: "x", hash: "c", standard: true }], b, ["cv1"], admin);
    assert.deepEqual(e.anforderungen[0].je_cv.cv1, { farbe: "gruen", grund: "zusagbar", beleg: null, begruendung: "kannst du zusagen" });
    assert.equal(e.anforderungen[1].je_cv.cv1.farbe, "gelb");
  }
});
