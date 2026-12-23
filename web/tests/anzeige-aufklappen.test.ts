import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { runInNewContext } from "node:vm";
import * as anzeige from "../lib/anzeige.ts";

const require = createRequire(import.meta.url);
const ts = require("typescript");
const lade = (pfad: string) => ts.transpileModule(readFileSync(new URL(pfad, import.meta.url), "utf8"), {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText as string;

const jobId = "Prüffirma:7";
type Ergebnis = { abschnitte: unknown; text: string | null; begriffe: string[]; spalten: unknown[]; geschaetzt: boolean; abgleich: boolean; kuerzHinweis?: string | null } | { fehler: string };

// Attrappe: jobs liefert eine Zeile, wichtige_punkte zwei Begriffe; zählt die Abfragen.
function modul(nutzer: object | null, abgleich: object | null = { zustand: "fertig", spalten: ["S1"] }, kaputt: "abschnitte" | "anforderungsliste" | "gekuerzt_am" | null = null, url = "https://jobs.firma.example/1", zeile: object = {}) {
  const abfragen: string[] = [];
  const spaltenListen: string[] = [];
  const sb = { from: (t: string) => {
    abfragen.push(t);
    const antwort = t === "jobs"
      ? { data: { url, abschnitte: [{ titel: "Anforderungen", punkte: ["SQL"] }], text: "Volltext", gekuerzt_am: null, anforderungsliste: [], anforderungs_hash: "h", ...zeile }, error: null }
      : { data: [{ begriff: "SQL" }, { begriff: "Excel" }], error: null };
    let spalten = "";
    const k: Record<string, unknown> = { select: (c: string) => { spalten = c; spaltenListen.push(c); return k; }, eq: () => k, maybeSingle: async () => (kaputt && spalten.includes(kaputt) ? { data: null, error: { code: "42703" } } : t === "jobs" && spalten.startsWith("anforderungsliste") ? { data: { anforderungsliste: [], anforderungs_hash: "h" }, error: null } : antwort), then: (r: (x: unknown) => unknown) => r(antwort) };
    return k;
  } };
  const exports = {} as Record<string, unknown>;
  const imports: Record<string, object> = {
    "next/navigation": {}, "next/cache": {},
    "@/lib/supabase/server": { createClient: async () => sb },
    "@/lib/nutzer": { aktuellerNutzer: async () => nutzer },
    "@/lib/filter": { ID_FORM: /^[^:]{1,100}:\S{1,200}$/ },
    "@/lib/anzeige": { ...anzeige, leseAbschnitte: (x: unknown) => x },
    "@/lib/ohne-volltext": { ohneVolltext: (u: string) => /(^|\.)careers\.microsoft\.com$/.test(new URL(u).hostname), zaehleAbgleich: () => [{ name: "CV", gruen: 1, gelb: 0, rot: 0 }] },
    "../cv-abgleich": { ladeAbgleich: async () => abgleich }, "react": {}, "./stellen-karten": {},
  };
  runInNewContext(lade("../app/stellen/actions.ts"), {
    exports, require: (n: string) => imports[n] ?? new Proxy({}, { get: () => () => {} }),
  });
  return { anzeigeLaden: exports.anzeigeLaden as (id: string) => Promise<Ergebnis>, abfragen, spaltenListen };
}

test("anzeigeLaden: Gast bekommt Fehler und keine Abfrage", async () => {
  const m = modul(null);
  assert.ok("fehler" in await m.anzeigeLaden(jobId));
  assert.equal(m.abfragen.length, 0);
});

test("anzeigeLaden: ungültige ID ergibt Fehler ohne Abfrage", async () => {
  const m = modul({ id: "u", admin: false });
  assert.ok("fehler" in await m.anzeigeLaden("ohne-doppelpunkt"));
  assert.equal(m.abfragen.length, 0);
});

test("anzeigeLaden: reicht Abschnitte, Begriffe und Spalten durch", async () => {
  const r = await modul({ id: "u", admin: false }).anzeigeLaden(jobId);
  assert.deepEqual(JSON.parse(JSON.stringify(r)), { abschnitte: [{ titel: "Anforderungen", punkte: ["SQL"] }], text: "Volltext", begriffe: ["SQL", "Excel"], spalten: ["S1"], geschaetzt: false, abgleich: true, kuerzHinweis: null });
});

test("anzeigeLaden: ohne fertigen Abgleich keine Spalten", async () => {
  const r = await modul({ id: "u", admin: false }, { zustand: "offen" }).anzeigeLaden(jobId);
  assert.deepEqual(JSON.parse(JSON.stringify((r as { spalten: unknown[] }).spalten)), []);
  assert.equal((r as { abgleich: boolean }).abgleich, true); // Komponente wird eingebunden; der Server entscheidet, ob gerechnet wird
});

test("anzeigeLaden: fehlende Migration 018 (zweite Abfrage scheitert) liefert Anzeige ohne Spalten", async () => {
  const r = await modul({ id: "u", admin: false }, undefined, "anforderungsliste").anzeigeLaden(jobId);
  assert.deepEqual(JSON.parse(JSON.stringify(r)), { abschnitte: [{ titel: "Anforderungen", punkte: ["SQL"] }], text: "Volltext", begriffe: ["SQL", "Excel"], spalten: [], geschaetzt: false, abgleich: false, kuerzHinweis: null });
});

test("anzeigeLaden: gekürzte Stelle zeigt den Kürzungshinweis", async () => {
  const r = await modul({ id: "u", admin: false }, undefined, null, undefined, { abschnitte: null, text: null, gekuerzt_am: "2026-12-20" }).anzeigeLaden(jobId);
  assert.match((r as { kuerzHinweis: string }).kuerzHinweis, /Platzgründen/);
});

test("anzeigeLaden: ohne Migration 056 (gekuerzt_am-Abfrage scheitert) Anzeige trotzdem, kein Kürzungshinweis", async () => {
  const r = await modul({ id: "u", admin: false }, undefined, "gekuerzt_am", undefined, { abschnitte: null, text: null, gekuerzt_am: "2026-12-20" }).anzeigeLaden(jobId);
  assert.ok(!("fehler" in r), JSON.stringify(r));
  assert.equal((r as { kuerzHinweis: string | null }).kuerzHinweis, null);
});

test("anzeigeLaden: scheiternde Anzeigen-Abfrage ergibt Fehler", async () => {
  assert.ok("fehler" in await modul({ id: "u", admin: false }, undefined, "abschnitte").anzeigeLaden(jobId));
});

test("anzeigeLaden: Nachtschätzung (weg = schaetzung) setzt geschaetzt", async () => {
  const r = await modul({ id: "u", admin: false }, { zustand: "fertig", spalten: ["S1"], geschaetzt: true }).anzeigeLaden(jobId);
  assert.equal((r as { geschaetzt: boolean }).geschaetzt, true);
});

test("anzeigeLaden: auch bei fertigem Ergebnis (zweiter Besuch) und ohne Anforderungsabschnitt", async () => {
  assert.equal(((await modul({ id: "u", admin: false }).anzeigeLaden(jobId)) as { abgleich: boolean }).abgleich, true);
  assert.equal(((await modul({ id: "u", admin: false }, { zustand: "kein_abschnitt" }).anzeigeLaden(jobId)) as { abgleich: boolean }).abgleich, false);
});

test("anzeigeLaden: Microsoft-Stelle liefert weder Text noch Abschnitte, aber Link und Zählung", async () => {
  const m = modul({ id: "u", admin: false }, undefined, null, "https://apply.careers.microsoft.com/careers/job/1");
  const r = JSON.parse(JSON.stringify(await m.anzeigeLaden(jobId)));
  assert.equal(r.text, null); assert.equal(r.abschnitte, null); assert.deepEqual(r.begriffe, []); assert.deepEqual(r.spalten, []);
  assert.deepEqual(r.ohneVolltext, { url: "https://apply.careers.microsoft.com/careers/job/1", zaehlung: [{ name: "CV", gruen: 1, gelb: 0, rot: 0 }] });
  assert.ok(!JSON.stringify(r).includes("\"Volltext\"") && !JSON.stringify(r).includes("SQL"));
});

test("anzeigeLaden: url, abschnitte und text kommen in EINER Abfrage (kein zweiter Rundweg)", async () => {
  const m = modul({ id: "u", admin: false });
  await m.anzeigeLaden(jobId);
  assert.equal(m.spaltenListen.filter((c) => c.includes("abschnitte") || c.includes("url")).length, 1);
});
