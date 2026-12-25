import test from "node:test";
import assert from "node:assert/strict";
import type { SupabaseClient } from "@supabase/supabase-js";
import { ladeBrowserStand, schreibeBrowserZeile, pruefeBrowserErgebnis } from "../lib/cv-browser-daten.ts";
import { ergebnisAusStufe1 } from "../lib/cv-ausloeser.ts";
import einwilligungen from "../lib/cv-einwilligung.json" with { type: "json" };

const n = { id: "eigen", admin: false }, ziel = { job_id: "Test:1" };
const cvs = [{ id: "cv1", standard: false, hash: "h", text: "SQL in der Praxis." }];
const anf = [{ id: "a01", text: "SQL", muss: true }];
const daten = ergebnisAusStufe1(anf, "anf", cvs, { cv1: [{ id: "a01", stufe: "sicher", beleg: cvs[0].text, wert: 1 }] }, ["cv1"], false);
type Zeile = Record<string, unknown>;
// tor: hält die Antworten aller Tabellen außer cv_einwilligung zurück (nur die Anforderung der Abfrage wird aufgezeichnet).
function datenbank(tabellen: Record<string, Zeile[]>, tor?: Promise<void>) {
  const aufrufe: string[] = [];
  const sb = { from(t: string) {
    aufrufe.push(t);
    let zeilen = tabellen[t] ?? [], aenderung: Zeile | undefined;
    const warte = t === "cv_einwilligung" ? undefined : tor;
    const q = {
      select: () => q, order: () => q,
      eq(k: string, v: unknown) { zeilen = zeilen.filter(z => z[k] === v); return q; },
      is(k: string, v: unknown) { return q.eq(k, v); },
      update(d: Zeile) { aenderung = d; return q; },
      maybeSingle() { return (warte ?? Promise.resolve()).then(() => ({ data: zeilen[0] ?? null, error: null })); },
      then(resolve: (x: unknown) => unknown) { return (warte ?? Promise.resolve()).then(() => { if (aenderung) zeilen.forEach(z => Object.assign(z, aenderung)); return resolve({ data: zeilen, error: null }); }); },
    }; return q;
  } };
  return { sb: sb as unknown as SupabaseClient, aufrufe };
}

test("fehlende oder veraltete Einwilligung beendet Lesen vor allen privaten CV-Daten", async () => {
  for (const zeilen of [[], [{ owner_id: "fremd", fassung: einwilligungen.browser.fassung }], [{ owner_id: "eigen", fassung: einwilligungen.admin.fassung }]]) {
    const { sb, aufrufe } = datenbank({ cv_einwilligung: zeilen });
    assert.equal((await ladeBrowserStand(sb, n, ziel)).art, "ohne");
    assert.deepEqual(aufrufe, ["cv_einwilligung"]);
  }
});

test("eigene Bewerbung ohne Stelle und ausschließlich eigene CV-Versionen", async () => {
  const tabellen = { cv_einwilligung: [{ owner_id: n.id, fassung: einwilligungen.browser.fassung }],
    applications: [{ id: "a", owner_id: n.id, job_id: null, anforderungsliste: anf, anforderungs_hash: "anf" }],
    cv_texte: [{ owner_id: n.id, dokument_id: "cv1", text: cvs[0].text, hash: "h" }],
    documents: [{ owner_id: n.id, art: "cv", id: "cv1" }, { owner_id: "fremd", art: "cv", id: "2" }, { owner_id: n.id, art: "anlage", id: "3" }],
  };
  const { sb } = datenbank(tabellen);
  const r = await ladeBrowserStand(sb, n, { application_id: "a" });
  assert.equal(r.art, "bereit");
  if (r.art === "bereit") assert.deepEqual(r.cvs.map(c => c.id), ["cv1"]);
  tabellen.applications[0].owner_id = "fremd";
  assert.equal((await ladeBrowserStand(sb, n, { application_id: "a" })).art, "ohne");
  tabellen.applications[0] = { ...tabellen.applications[0], owner_id: n.id, job_id: "Test:1" as unknown as null };
  assert.equal((await ladeBrowserStand(sb, n, { application_id: "a" })).art, "ohne");
});

test("fehlt einem von mehreren CVs der Text, nennt der Stand diesen CV (M4)", async () => {
  const { sb } = datenbank({ cv_einwilligung: [{ owner_id: n.id, fassung: einwilligungen.browser.fassung }],
    applications: [{ id: "a", owner_id: n.id, job_id: null, anforderungsliste: anf, anforderungs_hash: "anf" }],
    cv_texte: [{ owner_id: n.id, dokument_id: "cv1", text: cvs[0].text, hash: "h" }],
    documents: [{ owner_id: n.id, art: "cv", id: "cv1", name: "CV Daten" }, { owner_id: n.id, art: "cv", id: "cv2", name: "CV Vertrieb" }] });
  assert.deepEqual(await ladeBrowserStand(sb, n, { application_id: "a" }), { art: "text_fehlt", name: "CV Vertrieb" });
});

test("nach der Einwilligung werden Stelle, CV-Liste, CV-Texte und Ergebnis angefordert, bevor die erste antwortet", async () => {
  let freigeben!: () => void;
  const tor = new Promise<void>((r) => { freigeben = r; });
  const { sb, aufrufe } = datenbank({ cv_einwilligung: [{ owner_id: n.id, fassung: einwilligungen.browser.fassung }],
    jobs: [{ id: "Test:1", anforderungsliste: anf, anforderungs_hash: "anf" }],
    cv_texte: [{ owner_id: n.id, dokument_id: "cv1", text: cvs[0].text, hash: "h" }],
    documents: [{ owner_id: n.id, art: "cv", id: "cv1" }] }, tor);
  const lauf = ladeBrowserStand(sb, n, ziel);
  await new Promise((r) => setTimeout(r, 50));
  assert.deepEqual(aufrufe, ["cv_einwilligung", "jobs", "documents", "cv_texte", "cv_ergebnisse"]);
  freigeben();
  assert.equal((await lauf).art, "bereit");
});

test("atomarer Ersatz vergleicht Eigentümer, Ziel, ID, Zeitstempel und bisherigen Weg", async () => {
  const alt = { ...daten, id: 7, erstellt: "2026-01-01T00:00:00.000Z" };
  for (const anders of [{ owner_id: "fremd" }, { job_id: "Test:2" }, { id: 8 }, { erstellt: "neuer" }, { weg: "claude" }, {}]) {
    const zeile = { owner_id: n.id, ...ziel, ...alt, ...anders };
    const { sb } = datenbank({ cv_ergebnisse: [zeile] });
    const erfolgreich = !Object.keys(anders).length;
    assert.equal(await schreibeBrowserZeile(sb, n.id, ziel, daten, alt), erfolgreich ? "gespeichert" : "konflikt");
    if (erfolgreich) assert.notEqual(zeile.erstellt, alt.erstellt);
  }
});

test("falsche Dimensionen, fremde Texte und unzulässige Rollenformate werden verworfen", () => {
  const pruefe = (d: unknown, admin = false) => pruefeBrowserErgebnis(d, anf, "anf", cvs, admin);
  assert.ok(pruefe(daten));
  assert.equal(pruefe({ ...daten, empfohlen: ["fremd"] }), null);
  assert.equal(pruefe({ ...daten, geprueft: [] }), null);
  assert.equal(pruefe({ ...daten, cv_hashes: { cv1: "alt" } }), null);
  assert.equal(pruefe({ ...daten, anforderungen: [] }), null);
  const rot = (beleg: string, begruendung: string) => ({ ...daten, anforderungen: [{ id: "a01", je_cv: { cv1: { farbe: "rot", grund: "nicht_erfuellt", beleg, begruendung } } }] });
  assert.equal(pruefe(rot("erfunden", "Widerspruch")), null);
  assert.equal(pruefe(rot(" ", "Widerspruch")), null);
  assert.equal(pruefe(rot("SQL", "")), null);
  assert.ok(pruefe(rot("SQL", "Widerspruch")));
  assert.equal(pruefe({ ...rot("SQL", "Widerspruch"), weg: "browser-vorlaeufig" }, true), null);
  assert.equal(pruefe(daten, true), null);
});
test("Admin-Ergebnis darf Grenzfälle als gelb nicht_pruefbar tragen", () => {
  const gelb = { weg: "browser-vorlaeufig", anforderungs_hash: "anf", cv_hashes: { cv1: "h" }, geprueft: ["cv1"], empfohlen: ["cv1"],
    anforderungen: [{ id: "a01", je_cv: { cv1: { farbe: "gelb", grund: "nicht_pruefbar", beleg: null, begruendung: "konnte nicht geprüft werden" } } }] };
  assert.ok(pruefeBrowserErgebnis(gelb, anf, "anf", cvs, true));
  assert.equal(pruefeBrowserErgebnis({ ...gelb, weg: "browser" }, anf, "anf", cvs, false) !== null, true);
});

test("Admin-Ergebnis browser-vorlaeufig speichert keine Belegtexte (wie die Schätzung), Freunde schon", () => {
  const admin = pruefeBrowserErgebnis({ ...daten, weg: "browser-vorlaeufig" }, anf, "anf", cvs, true);
  assert.equal(admin?.anforderungen[0].je_cv.cv1.farbe, "gruen");
  assert.equal(admin?.anforderungen[0].je_cv.cv1.beleg, null);
  assert.equal(pruefeBrowserErgebnis(daten, anf, "anf", cvs, false)?.anforderungen[0].je_cv.cv1.beleg, cvs[0].text);
});

test("Server nimmt zusagbar (ohne Beleg) an, übertragbar nur für Freunde mit Beleg und Begründung", () => {
  const zeile = (e: object, weg = "browser") => ({ weg, anforderungs_hash: "anf", cv_hashes: { cv1: "h" }, geprueft: ["cv1"], empfohlen: ["cv1"],
    anforderungen: [{ id: "a01", je_cv: { cv1: e } }] });
  const zusage = { farbe: "gruen", grund: "zusagbar", beleg: null, begruendung: "kannst du zusagen" };
  assert.ok(pruefeBrowserErgebnis(zeile(zusage), anf, "anf", cvs, false));
  assert.ok(pruefeBrowserErgebnis(zeile(zusage, "browser-vorlaeufig"), anf, "anf", cvs, true));
  const ueber = { farbe: "gruen", grund: "uebertragbar", beleg: cvs[0].text, begruendung: "übertragbar: SQL" };
  assert.ok(pruefeBrowserErgebnis(zeile(ueber), anf, "anf", cvs, false));
  assert.equal(pruefeBrowserErgebnis(zeile({ ...ueber, begruendung: "" }), anf, "anf", cvs, false), null);
  assert.equal(pruefeBrowserErgebnis(zeile({ ...zusage, beleg: "erfunden" }), anf, "anf", cvs, false), null);
});

test("Begründungen bis 500 Zeichen bleiben unverändert (für jede Rolle)", () => {
  for (const admin of [false, true]) {
    const mitGrund = (laenge: number) => ({ ...daten, weg: admin ? "browser-vorlaeufig" : "browser",
      anforderungen: [{ id: "a01", je_cv: { cv1: { farbe: "gelb", grund: "nicht_belegt", beleg: null, begruendung: "x".repeat(laenge) } } }] });
    assert.ok(pruefeBrowserErgebnis(mitGrund(500), anf, "anf", cvs, admin));
    assert.ok(pruefeBrowserErgebnis(mitGrund(501), anf, "anf", cvs, admin)); // wird gekürzt, nicht verworfen
  }
});

test("zu lange Begründungen werden auf 500 Zeichen gekürzt, ohne Surrogatpaar zu zerschneiden", () => {
  for (const admin of [false, true]) {
    const lang = "😀".repeat(501);
    const r = pruefeBrowserErgebnis({ ...daten, weg: admin ? "browser-vorlaeufig" : "browser",
      anforderungen: [{ id: "a01", je_cv: { cv1: { farbe: "gelb", grund: "nicht_belegt", beleg: null, begruendung: lang } } }] }, anf, "anf", cvs, admin);
    assert.ok(r);
    assert.equal(Array.from(r.anforderungen[0].je_cv.cv1.begruendung).length, 500);
    assert.equal(r.anforderungen[0].je_cv.cv1.begruendung, "😀".repeat(500));
  }
});
