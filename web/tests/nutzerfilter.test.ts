import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createClient } from "@supabase/supabase-js";
import { filterZuUrl, leseFilter } from "../lib/filter.ts";
import { stellenAbfrage } from "../lib/stellen.ts";
import {
  abschlussSetzenMit, adresseGueltig, begriffeEingabe, firmaEntsperrenMit, firmaSperrenMit, sucheLoeschenMit,
  sucheSpeichernMit, sucheUmbenennenMit, synonymgruppeLoeschenMit, synonymgruppeSpeichernMit,
} from "../lib/nutzerfilter.ts";

// Supabase-Attrappe: merkt Tabelle, Aktion und Werte; jede Abfrage endet mit dem vorgegebenen Fehler.
type Fehler = { code?: string; message: string; hint?: string } | null;
function attrappe(error: Fehler = null) {
  const aufrufe: { tabelle: string; art: string; werte?: unknown; eq: [string, unknown][] }[] = [];
  const sb = { from: (tabelle: string) => {
    const z = { tabelle, art: "", werte: undefined as unknown, eq: [] as [string, unknown][] };
    aufrufe.push(z);
    const q: Record<string, unknown> = {};
    for (const art of ["insert", "update", "upsert", "delete"]) q[art] = (w?: unknown) => { z.art = art; z.werte = w; return q; };
    q.eq = (s: string, w: unknown) => { z.eq.push([s, w]); return q; };
    q.then = (res: (v: { error: Fehler }) => unknown) => res({ error });
    return q;
  } };
  return { sb: sb as never, aufrufe };
}
const LIMIT = (n: number): Fehler => ({ code: "P0001", message: "nutzerdaten_limit", hint: `LIMIT_${n}` });

test("Sperrliste: 201. Firma wird mit Meldung abgelehnt, Eigentümer kommt aus der Sitzung", async () => {
  const a = attrappe(LIMIT(200));
  assert.match((await firmaSperrenMit(a.sb, "u1", "Acme AG"))!, /200/);
  assert.deepEqual(a.aufrufe[0].werte, { owner_id: "u1", unternehmen: "Acme AG" });
  assert.equal(await firmaSperrenMit(attrappe().sb, "u1", "Acme AG"), null);
  assert.equal(await firmaSperrenMit(attrappe({ code: "23505", message: "doppelt" }).sb, "u1", "Acme AG"), null); // schon gesperrt = ok
  assert.ok(await firmaSperrenMit(attrappe().sb, "u1", "  "));
  assert.ok(await firmaSperrenMit(attrappe().sb, "", "Acme"));
  assert.match((await firmaSperrenMit(attrappe({ code: "42501", message: "rls" }).sb, "u1", "Fremd"))!, /nicht verfügbar/);
});

test("Wieder zeigen löscht nur die eigene Zeile", async () => {
  const a = attrappe();
  assert.equal(await firmaEntsperrenMit(a.sb, "u1", "Acme AG"), null);
  assert.deepEqual(a.aufrufe[0].eq, [["owner_id", "u1"], ["unternehmen", "Acme AG"]]);
  assert.equal(a.aufrufe[0].art, "delete");
});

test("Synonymgruppen: 2–10 Begriffe je 2–60 Zeichen, 51. Gruppe wird abgelehnt", async () => {
  assert.deepEqual(begriffeEingabe(" BI Analyst, Data Analyst ,bi analyst"), { begriffe: ["BI Analyst", "Data Analyst"] }); // Doppelte (ohne Groß/Klein) fallen weg
  assert.ok("fehler" in begriffeEingabe("BI, bi"));
  assert.deepEqual(begriffeEingabe("BI Analyst, Data Analyst"), { begriffe: ["BI Analyst", "Data Analyst"] });
  assert.ok("fehler" in begriffeEingabe("nur einer"));
  assert.ok("fehler" in begriffeEingabe("a, bb"));
  assert.ok("fehler" in begriffeEingabe("xx, " + "y".repeat(61)));
  assert.ok("fehler" in begriffeEingabe(Array.from({ length: 11 }, (_, i) => "Begriff" + i).join(",")));
  assert.ok("begriffe" in begriffeEingabe(Array.from({ length: 10 }, (_, i) => "Begriff" + i).join(",")));
  const a = attrappe(LIMIT(50));
  assert.match((await synonymgruppeSpeichernMit(a.sb, "u1", null, "BI, Data"))!, /50/);
  assert.deepEqual(a.aufrufe[0].werte, { owner_id: "u1", begriffe: ["BI", "Data"] });
  const b = attrappe();
  assert.equal(await synonymgruppeSpeichernMit(b.sb, "u1", "7", "BI, Data"), null);
  assert.deepEqual([b.aufrufe[0].art, b.aufrufe[0].eq], ["update", [["id", "7"], ["owner_id", "u1"]]]);
  assert.ok(await synonymgruppeSpeichernMit(attrappe().sb, "u1", "7; drop", "BI, Data"));
  const c = attrappe();
  assert.equal(await synonymgruppeLoeschenMit(c.sb, "u1", "7"), null);
  assert.deepEqual(c.aufrufe[0].eq, [["id", "7"], ["owner_id", "u1"]]);
});

const GUT = filterZuUrl(leseFilter({ q: "Data", stadt: "München", gehalt_min: "70000" }));
test("Gespeicherte Suchen: 31. Suche abgelehnt; nur unveränderte relative Adressen", async () => {
  const a = attrappe(LIMIT(30));
  assert.match((await sucheSpeichernMit(a.sb, "u1", "Meine Suche", GUT))!, /30/);
  assert.deepEqual(a.aufrufe[0].werte, { owner_id: "u1", name: "Meine Suche", adresse: GUT });
  assert.equal(await sucheSpeichernMit(attrappe().sb, "u1", "Meine Suche", "/stellen"), null);
  for (const fremd of ["https://boese.example/stellen?q=a", "//boese.example/stellen", "/konto", "/stellenx", "/stellen?q=a&x=1", "/stellen?gehalt_min=abc",
    "/stellen?sort=neu", "javascript:alert(1)", "/stellen?" + "q=a".repeat(1000), "stellen", ""]) {
    const b = attrappe();
    assert.ok(await sucheSpeichernMit(b.sb, "u1", "X", fremd), fremd);
    assert.equal(b.aufrufe.length, 0, "nichts gespeichert: " + fremd);
  }
  assert.ok(await sucheSpeichernMit(attrappe().sb, "u1", "", GUT));
  assert.ok(await sucheSpeichernMit(attrappe().sb, "u1", "n".repeat(61), GUT));
  assert.ok(await sucheSpeichernMit(attrappe().sb, "u1", "Meine", 42 as never));
});

test("adresseGueltig: genau das, was leseFilter→filterZuUrl unverändert lässt", () => {
  for (const p of [{}, { q: "Data", firma: ["A", "B"] }, { ohne_firma: "Acme", abschluss: "alle", sort: "passung" }]) assert.ok(adresseGueltig(filterZuUrl(leseFilter(p))), JSON.stringify(p));
  assert.equal(adresseGueltig("/stellen?q="), false); // leerer Wert wird beim Umschreiben weggelassen
});

test("Umbenennen, Löschen, Abschluss: immer mit owner_id der Sitzung", async () => {
  const a = attrappe();
  assert.equal(await sucheUmbenennenMit(a.sb, "u1", "5", " Neu "), null);
  assert.deepEqual([a.aufrufe[0].art, a.aufrufe[0].werte, a.aufrufe[0].eq], ["update", { name: "Neu" }, [["id", "5"], ["owner_id", "u1"]]]);
  assert.ok(await sucheUmbenennenMit(attrappe().sb, "u1", "5", ""));
  const b = attrappe();
  assert.equal(await sucheLoeschenMit(b.sb, "u1", "5"), null);
  assert.deepEqual(b.aufrufe[0].eq, [["id", "5"], ["owner_id", "u1"]]);
  assert.ok(await sucheLoeschenMit(attrappe().sb, "u1", "x"));
  for (const [eingabe, erwartet] of [[3, 3], ["2", 2], [null, null], ["", null]] as const) {
    const c = attrappe();
    assert.equal(await abschlussSetzenMit(c.sb, "u1", eingabe), null);
    assert.deepEqual(c.aufrufe[0].werte, { owner_id: "u1", abschluss: erwartet });
  }
  for (const falsch of [0, 5, "x", 2.5]) assert.ok(await abschlussSetzenMit(attrappe().sb, "u1", falsch as never));
});

test("Ohne Migration 033 (fehlende Tabelle) kommt eine freundliche Meldung statt eines Absturzes", async () => {
  for (const code of ["42P01", "PGRST205", "42703"]) {
    const a = attrappe({ code, message: "fehlt" });
    for (const m of [await firmaSperrenMit(a.sb, "u1", "A"), await sucheSpeichernMit(a.sb, "u1", "A", "/stellen"), await abschlussSetzenMit(a.sb, "u1", 2),
      await synonymgruppeSpeichernMit(a.sb, "u1", null, "aa, bb"), await sucheLoeschenMit(a.sb, "u1", "1")]) assert.match(m!, /Migration 033/);
  }
  assert.match((await firmaSperrenMit(attrappe({ message: "kaputt" }).sb, "u1", "A"))!, /nicht gespeichert|später/i);
});

// Review Focus 5: gesperrte Firma weder in der Liste (beide Pfade) noch in den Facetten
function sbMitAufrufen(aufrufe: URL[]) {
  return createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: async (input) => { aufrufe.push(new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url)); return new Response("[]", { headers: { "Content-Type": "application/json" } }); } },
  });
}
test("Review Focus 5: Sperrliste wirkt in Liste mit und ohne Rangliste; leere Liste (Wieder zeigen) filtert nichts", async () => {
  for (const liste of [undefined, "test-a"]) {
    const gesperrt: URL[] = [], frei: URL[] = [];
    await stellenAbfrage(sbMitAufrufen(gesperrt), leseFilter({ liste }), { angemeldet: true, sperrliste: ["Boese AG"], synonyme: [] });
    await stellenAbfrage(sbMitAufrufen(frei), leseFilter({ liste }), { angemeldet: true, sperrliste: [], synonyme: [] });
    assert.equal(gesperrt[0].searchParams.get("unternehmen"), 'not.in.("Boese AG")');
    assert.equal(frei[0].searchParams.get("unternehmen"), null);
  }
});
test("Review Focus 5: facetten() lässt gesperrte Firmen für Angemeldete aus, Gäste-Zweig bleibt ohne Sperrliste", () => {
  const sql = readFileSync(new URL("../../supabase/migrations/045_facetten_schnell.sql", import.meta.url), "utf8");
  const fn = sql.slice(sql.indexOf("create or replace function public.facetten"));
  const [gast, angemeldet] = fn.split("  with j as (").slice(1);
  assert.ok(!gast.includes("sperrliste"));
  assert.match(angemeldet, /not exists \(select 1 from public\.sperrliste s where s\.owner_id = auth\.uid\(\) and s\.unternehmen = j\.unternehmen\)/);
});

test("Export: Filter, Pendelstart/-zeiten und Erinnerungen, nur eigene Zeilen", async () => {
  const { nutzerfilterExportMit } = await import("../lib/nutzerfilter.ts");
  const gelesen: [string, unknown][] = [];
  const sb = (fehler: { code: string; message: string } | null) => ({ from: (t: string) => {
    const q: Record<string, unknown> = {};
    let von = 0;
    q.select = () => q; q.order = () => q; q.range = (start: number) => { von = start; return q; };
    q.eq = (s: string, w: unknown) => { gelesen.push([t + "." + s, w]); return q; };
    q.then = (res: (v: unknown) => unknown) => res(fehler ? { data: null, error: fehler } : { data: von ? [] : [{ tabelle: t }], error: null });
    return q;
  } }) as never;
  const r = await nutzerfilterExportMit(sb(null), "u1");
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.deepEqual(Object.keys(j).sort(), ["abschluss", "erinnerung_einstellungen", "pendel_start", "pendelzeiten", "sperrliste", "suchen", "synonymgruppen"]);
  assert.equal(gelesen.length, 7);
  assert.ok(gelesen.every(([, w]) => w === "u1"));
  const leer = await (await nutzerfilterExportMit(sb({ code: "42P01", message: "fehlt" }), "u1")).json();
  assert.match(leer.hinweis, /Migration 032\/033\/036/);
  assert.equal((await nutzerfilterExportMit(sb(null), "")).status, 401);
});

test("Export: mehr als 1000 Pendelzeiten werden seitenweise exportiert; fehlende neue Tabellen verwerfen keine Filter", async () => {
  const { nutzerfilterExportMit } = await import("../lib/nutzerfilter.ts");
  const sb = { from(t: string) {
    let start = 0;
    const q = { select: () => q, eq: () => q, order: () => q, range: (von: number) => { start = von; return q; },
      then: (res: (v: unknown) => unknown) => res(t === "pendel_start" ? { error: { code: "42P01" }, data: null } :
        { data: t === "pendelzeiten" ? Array.from({ length: Math.min(1000, Math.max(0, 1001 - start)) }, (_, i) => ({ job_id: String(start + i) })) : [{ tabelle: t }], error: null }) };
    return q;
  } } as never;
  const r = await nutzerfilterExportMit(sb, "u1");
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.pendelzeiten.length, 1001);
  assert.deepEqual(j.pendel_start, []);
  assert.equal(j.sperrliste.length, 1);
  assert.ok(j.hinweis);
});
