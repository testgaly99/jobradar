import test from "node:test";
import assert from "node:assert/strict";
import { leseFilter } from "../lib/filter.ts";
import { ladeStellen } from "../lib/stellen-laden.ts";
import { SPALTEN, SPALTEN_ANGEMELDET, type AbfrageOpt } from "../lib/stellen.ts";

type Antwort = { data: unknown[] | null; count: number | null; error: { code?: string | null; message?: string } | null };
type Abfrage = { quelle: string; selectOpt: { count?: string; head?: boolean } | undefined; calls: [string, unknown[]][] };

// Aufzeichnende Attrappe: jede Abfrage (from/rpc) merkt sich select-Optionen und alle Kettenaufrufe; await ruft antwort(abfrage) auf.
function attrappe(antwort: (q: Abfrage) => Antwort) {
  const abfragen: Abfrage[] = [];
  const mk = (quelle: string) => {
    const q: Abfrage = { quelle, selectOpt: undefined, calls: [] };
    abfragen.push(q);
    const kette: unknown = new Proxy({}, { get: (_t, name: string) => name === "then"
      ? (res: (v: unknown) => void) => res(antwort(q))
      : (...a: unknown[]) => { q.calls.push([name, a]); if (name === "select" && quelle.startsWith("from:")) q.selectOpt = a[1] as Abfrage["selectOpt"]; return kette; } });
    return kette;
  };
  return { sb: { from: (t: string) => mk("from:" + t), rpc: (r: string, _a?: unknown, o?: Abfrage["selectOpt"]) => { const k = mk("rpc:" + r); (abfragen.at(-1) as Abfrage).selectOpt = o; return k; } } as never, abfragen };
}

const ist = (q: Abfrage, name: string, ...arg: unknown[]) => q.calls.some(([n, a]) => n === name && arg.every((x, i) => JSON.stringify(a[i]) === JSON.stringify(x)));
const kopf = (q: Abfrage) => q.selectOpt?.head === true;
const bewertetFilter = (q: Abfrage) => ist(q, "not", "passung_sortwert", "is", null);
const unbewertetFilter = (q: Abfrage) => ist(q, "is", "passung_sortwert", null);
const zeilen = (n: number) => Array.from({ length: n }, (_, i) => ({ id: "x:" + i }));
const opt: AbfrageOpt = { angemeldet: true, sperrliste: [], synonyme: [] };
const passung = (extra: Record<string, string> = {}) => leseFilter({ sort: "passung", q: "Data", ...extra });
// Gesamtzählung bei Passung: ids aus jobs statt Kopf-Zählung auf der Sicht.
const gesamtAbfrage = (q: Abfrage) => q.quelle === "from:jobs";

test("ohne Filter mit Facetten: keine Zählung angefordert, count = Summe der Firmenzahlen", async () => {
  const { sb, abfragen } = attrappe(() => ({ data: zeilen(3), count: null, error: null }));
  const r = await ladeStellen(sb, leseFilter({}), undefined, { A: 10, B: 5 });
  assert.equal(r.count, 15);
  assert.equal(abfragen.length, 1);
  assert.equal(abfragen[0].selectOpt?.count, undefined);
});

test("mit Filter: exakte Zählung wird angefordert, count kommt aus der Abfrage", async () => {
  const { sb, abfragen } = attrappe(() => ({ data: zeilen(3), count: 42, error: null }));
  const r = await ladeStellen(sb, leseFilter({ q: "Data" }), undefined, { A: 10, B: 5 });
  assert.equal(r.count, 42);
  assert.equal(abfragen[0].selectOpt?.count, "exact");
});

test("Passung, volle bewertete Seite: eine id-Abfrage und eine Zeilenabfrage, keine Abfrage der Unbewerteten", async () => {
  const { sb, abfragen } = attrappe((q) => ({ data: zeilen(gesamtAbfrage(q) ? 500 : 50), count: null, error: null }));
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.equal(r.data?.length, 50);
  assert.equal(r.count, 500);
  assert.equal(abfragen.filter((q) => !kopf(q) && !gesamtAbfrage(q)).length, 2);
  assert.ok(!abfragen.some(unbewertetFilter));
  const d = abfragen.find((q) => !gesamtAbfrage(q))!;
  assert.ok(bewertetFilter(d));
  assert.ok(ist(d, "range", 0, 49));
  assert.equal(d.selectOpt?.count, undefined);
});

test("Passung, Seite 1 mit 30 Bewerteten: Rest wird mit Unbewerteten aufgefüllt (range 0–19)", async () => {
  // Gesamtzählung voll (1.000) plus Probe (1 Zeile): gekappt muss auch bei der aufgefüllten Seite ankommen
  const { sb, abfragen } = attrappe((q) => gesamtAbfrage(q) ? { data: zeilen(ist(q, "range", 1000, 1000) ? 1 : 1000), count: null, error: null }
    : schritt2(q) ? { data: [...zeilen(30), ...zeilen(20).map((z) => ({ id: "u" + z.id, u: 1 }))], count: null, error: null }
    : unbewertetFilter(q) ? { data: zeilen(20).map((z) => ({ id: "u" + z.id })), count: null, error: null } : { data: zeilen(30), count: null, error: null });
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.equal(r.data?.length, 50);
  const u = abfragen.find(unbewertetFilter)!;
  assert.ok(ist(u, "range", 0, 19));
  assert.ok(ist(u, "order", "erstmals_gesehen", { ascending: false }));
  assert.equal(u.selectOpt?.count, undefined);
  assert.equal((r.data as { u?: number }[]).slice(30).every((z) => z.u === 1), true);
  assert.equal(r.count, 1000);
  assert.equal(r.gekappt, true);
});

test("Passung, Seite 3 ohne Bewertete: bewertete Gesamtzahl (Kopf-Zählung) bestimmt den Beginn der Unbewerteten", async () => {
  const { sb, abfragen } = attrappe((q) => gesamtAbfrage(q) ? { data: zeilen(500), count: null, error: null }
    : kopf(q) ? { data: null, count: 70, error: null }
    : unbewertetFilter(q) || schritt2(q) ? { data: zeilen(50), count: null, error: null } : { data: [], count: null, error: null });
  const r = await ladeStellen(sb, passung({ seite: "3" }), opt, undefined);
  assert.equal(r.data?.length, 50);
  assert.ok(abfragen.some((q) => kopf(q) && bewertetFilter(q) && q.quelle === "from:stellen_passung"));
  const u = abfragen.find(unbewertetFilter)!;
  assert.ok(ist(u, "range", 30, 79));
  assert.equal(r.count, 500);
});

test("Passung: Fehler der bewerteten Abfrage wird durchgereicht, keine weitere Abfrage der Unbewerteten", async () => {
  const fehler = { code: "57014", message: "timeout" };
  const { sb, abfragen } = attrappe((q) => gesamtAbfrage(q) ? { data: zeilen(500), count: null, error: null } : { data: null, count: null, error: fehler });
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.deepEqual(r.error, fehler);
  assert.ok(!abfragen.some(unbewertetFilter));
});

test("Passung, Richtung auf: Sortwert absteigend, Unbewertete weiter am Ende", async () => {
  const { sb, abfragen } = attrappe((q) => ({ data: zeilen(gesamtAbfrage(q) ? 5 : 50), count: null, error: null }));
  await ladeStellen(sb, passung({ dir: "auf" }), opt, undefined);
  const d = abfragen.find((q) => !gesamtAbfrage(q))!;
  assert.ok(ist(d, "order", "passung_sortwert", { ascending: false, nullsFirst: false }));
});

test("Passung ohne Filter mit Facetten: Gesamtzahl aus Facetten, keine Kopf-Zählung", async () => {
  const { sb, abfragen } = attrappe(() => ({ data: zeilen(50), count: null, error: null }));
  const r = await ladeStellen(sb, leseFilter({ sort: "passung" }), opt, { A: 70, B: 30 });
  assert.equal(r.count, 100);
  assert.ok(!abfragen.some(kopf) && !abfragen.some(gesamtAbfrage));
});

const probe = (q: Abfrage) => ist(q, "range", 1000, 1000);
const treffer = (n: number) => attrappe((q) => gesamtAbfrage(q)
  ? { data: zeilen(probe(q) ? (n > 1000 ? 1 : 0) : Math.min(n, 1000)), count: null, error: null }
  : { data: zeilen(50), count: null, error: null });

test("Passung: Gesamtzahl bis 1.000 exakt aus jobs, darüber gekappt", async () => {
  for (const [n, count, gekappt, abrufe] of [[0, 0, false, 1], [50, 50, false, 1], [1000, 1000, false, 2], [1001, 1000, true, 2]] as const) {
    const { sb, abfragen } = treffer(n);
    const r = await ladeStellen(sb, passung(), { ...opt, sperrliste: ["X"] }, undefined);
    assert.equal(r.count, count, String(n));
    assert.equal(!!r.gekappt, gekappt, String(n));
    const g = abfragen.filter(gesamtAbfrage);
    assert.equal(g.length, abrufe, String(n));
    assert.equal(auswahl(g[0]), "id,companies!inner(aktiv)");
    assert.ok(ist(g[0], "limit", 1000));
    assert.ok(g.every((q) => q.selectOpt?.count === undefined));
    // gleiche Filter wie die Zeilenabfrage auf der Sicht
    const filter = (q: Abfrage) => q.calls.filter(([m, a]) => !["select", "order", "range", "limit"].includes(m) && !(m === "not" && a[0] === "passung_sortwert"));
    assert.deepEqual(filter(g[0]), filter(abfragen.find(bewertetFilter)!));
  }
});

test("Passung: Fehler nur in der Gesamtzählung (erste Abfrage oder Probe) wird durchgereicht", async () => {
  const fehler = { code: "57014", message: "timeout" };
  for (const beiProbe of [false, true]) {
    const { sb } = attrappe((q) => gesamtAbfrage(q) && probe(q) === beiProbe ? { data: null, count: null, error: fehler }
      : { data: zeilen(gesamtAbfrage(q) ? 1000 : 50), count: null, error: null });
    const r = await ladeStellen(sb, passung(), opt, undefined);
    assert.deepEqual(r.error, fehler, String(beiProbe));
    assert.equal(r.data, null);
  }
});

// ---- Zwei-Schritt-Liste (Nachmessung M8, L2) und Volltext nur geschätzt (L3) ----
// Spalten von jobs_offen_zaehl_idx (Migration 061, PR #191): Schlüssel unternehmen plus INCLUDE. Liest Schritt 1 in jobs nur diese,
// kann Postgres die Treffer per Index-Only-Scan filtern, sortieren und blättern.
const INDEX_061 = new Set(["unternehmen", "id", "status", "sichtbar", "dublette_von", "titel", "staedte", "gruppe_staedte", "remote", "gruppe_remote",
  "land", "erfahrungslevel", "arbeitsmodell", "vertragsart", "abteilung", "deutsch_stufe", "erstmals_gesehen", "f_abschluss", "f_erfahrung",
  "f_fuehrung", "f_vertrieb", "f_gehalt_max", "f_schaetz_max", "f_befristet", "f_urlaubstage", "f_variabel", "f_buerotage", "f_remote_gebiet",
  "f_workation", "f_vermittler", "f_ghost", "f_kundenbranche"]);
const auswahl = (q: Abfrage) => String(q.calls.find(([n]) => n === "select")?.[1][0] ?? "");
const schritt1 = (q: Abfrage) => q.calls.some(([n]) => n === "range");
const schritt2 = (q: Abfrage) => q.calls.some(([n, a]) => n === "in" && a[0] === "id");
const reihe = (r: Antwort) => (r.data as { id: string }[]).map((z) => z.id);
// Alle jobs-Spalten einer Abfrage: Auswahl ohne Firmen-Embed, Sortierung, Filter (auch in or(); Firmen-or mit referencedTable zählt nicht).
function jobsSpalten(q: Abfrage): string[] {
  const s = auswahl(q).replace(/companies!inner\([^)]*\)/, "").split(",");
  for (const [n, a] of q.calls) {
    if (n === "or" && !a[1]) s.push(...[...String(a[0]).matchAll(/(?:^|[,(])([a-z_]+)\.(?:not\.)?[a-z]+\./g)].map((m) => m[1]));
    else if (["eq", "in", "is", "not", "gte", "lte", "overlaps", "order"].includes(n)) s.push(String(a[0]));
  }
  return s.filter((c) => c && !c.startsWith("companies"));
}
// Schritt 1 liefert ids (Reihenfolge der Seite), Schritt 2 die Zeilen umgekehrt, Kopf-Abfragen nur eine Zahl.
const zweiSchritte = (ids: string[], count: number | null = 42, kopfZahl: number | null = null) => attrappe((q) =>
  kopf(q) ? { data: null, count: kopfZahl, error: null }
    : schritt2(q) ? { data: [...ids].reverse().map((id) => ({ id, zeile: true })), count: null, error: null }
      : { data: ids.map((id) => ({ id })), count, error: null });

test("Filter wirkt: Schritt 1 liest in jobs nur Spalten von jobs_offen_zaehl_idx (061), zählt exakt, sortiert und blättert", async () => {
  const { sb, abfragen } = zweiSchritte(["c:1", "a:1", "b:1"]);
  const f = { ...leseFilter({ q: "Data", ohne: "Praktikum", stadt: ["Berlin", "Remote"], level: "Senior", modell: "Hybrid", vertrag: "Festanstellung",
    bereich: "IT", firma: ["A", "C"], land: "Deutschland", seit: "7", groesse: "1.000+", kategorie: "Software", ma_von: "50", eigentuemer: "familie",
    geschaeft: "software", kunde: "Auto", erf_max: "5", fuehrung: "mit", vertrieb: "kein", gehalt_min: "60000", schaetzung: "1", befristet: "nein",
    urlaub_min: "28", variabel: "1", buero_max: "2", remote_gebiet: "de", workation: "1", ohne_ghost: "1", ohne_vermittler: "1", ohne_firma: "B", seite: "3" }), deutsch: "B2" };
  const r = await ladeStellen(sb, f, { ...opt, sperrliste: ["D"], synonyme: [["Data", "Daten"]], abschluss: 3 }, { A: 10 });
  assert.equal(abfragen.length, 2);
  const s1 = abfragen.find(schritt1)!;
  assert.equal(s1.quelle, "from:jobs");
  assert.equal(auswahl(s1), "id,companies!inner(aktiv)");
  assert.deepEqual(jobsSpalten(s1).filter((c) => !INDEX_061.has(c)), []);
  assert.ok(jobsSpalten(s1).includes("f_kundenbranche") && jobsSpalten(s1).includes("deutsch_stufe")); // Filter sind wirklich angekommen
  assert.equal(s1.selectOpt?.count, "exact");
  assert.ok(ist(s1, "order", "erstmals_gesehen", { ascending: false }) && ist(s1, "order", "id") && ist(s1, "range", 100, 149));
  const s2 = abfragen.find(schritt2)!;
  assert.equal(s2.quelle, "from:jobs");
  assert.equal(auswahl(s2), SPALTEN_ANGEMELDET);
  assert.ok(ist(s2, "in", "id", ["c:1", "a:1", "b:1"]));
  assert.equal(s2.selectOpt?.count, undefined);
  assert.ok(!s2.calls.some(([n]) => n === "range" || n === "order"));
  assert.deepEqual(reihe(r), ["c:1", "a:1", "b:1"]);
  assert.equal(r.count, 42);
  assert.equal(r.error, null);
});

test("Schritt 2 liefert in eigener Reihenfolge und ohne eine inzwischen geschlossene Stelle: Reihenfolge aus Schritt 1 bleibt", async () => {
  const { sb } = attrappe((q) => schritt2(q) ? { data: [{ id: "a:1", t: "A" }, { id: "c:1", t: "C" }], count: null, error: null }
    : { data: [{ id: "c:1" }, { id: "b:1" }, { id: "a:1" }], count: 3, error: null });
  const r = await ladeStellen(sb, leseFilter({ q: "Data" }), undefined, undefined);
  assert.deepEqual(r.data, [{ id: "c:1", t: "C" }, { id: "a:1", t: "A" }]);
  assert.equal(r.count, 3);
});

test("Schritt 1 ohne Treffer: keine zweite Abfrage, leere Liste, Zahl aus Schritt 1", async () => {
  const { sb, abfragen } = attrappe(() => ({ data: [], count: 0, error: null }));
  const r = await ladeStellen(sb, leseFilter({ q: "Seltenes" }), undefined, { A: 10 });
  assert.deepEqual(r.data, []);
  assert.equal(r.count, 0);
  assert.equal(r.error, null);
  assert.equal(abfragen.length, 1);
});

test("Fehler in Schritt 1 (z. B. 57014): wird durchgereicht, damit der Rückfall der Seite greift; keine zweite Abfrage", async () => {
  const fehler = { code: "57014", message: "timeout" };
  const { sb, abfragen } = attrappe(() => ({ data: null, count: null, error: fehler }));
  const r = await ladeStellen(sb, leseFilter({ sort: "groesse", q: "Data" }), undefined, undefined);
  assert.deepEqual(r.error, fehler);
  assert.equal(r.data, null);
  assert.equal(abfragen.length, 1);
});

test("Fehler in Schritt 2: wird durchgereicht, keine halbe Liste", async () => {
  const fehler = { code: "57014", message: "timeout" };
  const { sb } = attrappe((q) => schritt2(q) ? { data: null, count: null, error: fehler } : { data: zeilen(3), count: 3, error: null });
  const r = await ladeStellen(sb, leseFilter({ q: "Data" }), undefined, undefined);
  assert.deepEqual(r.error, fehler);
  assert.equal(r.data, null);
});

test("ohne Filter auf Seite 1 (neueste und älteste zuerst): bleibt eine Abfrage mit den bisherigen Spalten", async () => {
  for (const dir of ["ab", "auf"]) {
    const { sb, abfragen } = attrappe(() => ({ data: zeilen(50), count: null, error: null }));
    const r = await ladeStellen(sb, leseFilter({ dir }), undefined, { A: 10 });
    assert.equal(abfragen.length, 1, dir);
    assert.equal(auswahl(abfragen[0]), SPALTEN, dir);
    assert.ok(!abfragen.some(schritt2), dir);
    assert.equal(r.data?.length, 50);
    assert.equal(r.count, 10);
  }
});

test("Sortierung Größe ohne Filter: zwei Schritte, Schritt 1 mit groesse_sort im Firmen-Embed und ohne Zählung; Zahl aus den Facetten", async () => {
  const { sb, abfragen } = zweiSchritte(["a:1", "b:1"], null);
  const r = await ladeStellen(sb, leseFilter({ sort: "groesse" }), undefined, { A: 10, B: 5 });
  const s1 = abfragen.find(schritt1)!;
  assert.equal(auswahl(s1), "id,companies!inner(aktiv,groesse_sort)");
  assert.ok(ist(s1, "order", "companies(groesse_sort)", { ascending: false, nullsFirst: false }));
  assert.equal(s1.selectOpt?.count, undefined);
  assert.equal(auswahl(abfragen.find(schritt2)!), SPALTEN.replace("groesse_rang,", "groesse_rang,groesse_sort,"));
  assert.deepEqual(reihe(r), ["a:1", "b:1"]);
  assert.equal(r.count, 15);
});

test("Seite 2 ohne Filter: zwei Schritte, Schritt 1 blättert (range 50–99) ohne Zählung", async () => {
  const { sb, abfragen } = zweiSchritte(["a:1"], null);
  const r = await ladeStellen(sb, leseFilter({ seite: "2" }), undefined, { A: 70 });
  const s1 = abfragen.find(schritt1)!;
  assert.ok(ist(s1, "range", 50, 99));
  assert.equal(s1.selectOpt?.count, undefined);
  assert.equal(abfragen.length, 2);
  assert.equal(r.count, 70);
});

test("Listenfilter (ranking_stellen): eine Abfrage wie bisher, volle Spalten, exakte Zählung, kein zweiter Funktionsaufruf", async () => {
  const { sb, abfragen } = zweiSchritte(["a:1", "b:1"]);
  const r = await ladeStellen(sb, leseFilter({ liste: "test-a", q: "Data", seite: "2" }), opt, undefined);
  assert.equal(abfragen.length, 1);
  assert.equal(abfragen[0].quelle, "rpc:ranking_stellen");
  assert.ok(auswahl(abfragen[0]).endsWith(",companies"));
  assert.equal(abfragen[0].selectOpt?.count, "exact");
  assert.ok(!abfragen.some(schritt2));
  assert.equal(r.count, 42);
  assert.deepEqual(reihe(r), ["a:1", "b:1"]);
});

test("Pendelfilter (pendel_stellen): eine Abfrage; mit Volltext Schätzung als eigene Kopf-Abfrage", async () => {
  const { sb, abfragen } = zweiSchritte(["a:1"], null, 900);
  const r = await ladeStellen(sb, leseFilter({ pendel_max: "45", q: "Data", volltext: "1", sort: "groesse" }), { ...opt, pendel: true }, undefined);
  const daten = abfragen.filter((q) => !kopf(q));
  assert.equal(daten.length, 1);
  assert.equal(daten[0].quelle, "rpc:pendel_stellen");
  assert.equal(daten[0].selectOpt?.count, undefined);
  assert.equal(abfragen.find(kopf)?.selectOpt?.count, "planned");
  assert.equal(r.count, 900);
  assert.equal(r.geschaetzt, true);
});

test("Volltext: keine exakte Zählung; Planer-Schätzung als eigene Kopf-Abfrage, nie unter den gezeigten Zeilen", async () => {
  const { sb, abfragen } = zweiSchritte(zeilen(50).map((z) => z.id), null, 3);
  const r = await ladeStellen(sb, leseFilter({ q: "Data", volltext: "1", seite: "2" }), opt, undefined);
  assert.ok(!abfragen.some((q) => q.selectOpt?.count === "exact"));
  assert.equal(abfragen.find(kopf)?.selectOpt?.count, "planned");
  // limit 0: sonst rechnet PostgREST für page_total die Abfrage bis db-max-rows (1000) aus, die Schätzung wäre kaum billiger.
  assert.ok(ist(abfragen.find(kopf)!, "limit", 0));
  // An der Seitenabfrage selbst antwortete PostgREST mit 416 (PGRST103), sobald offset > Schätzung.
  assert.equal(abfragen.find(schritt1)!.selectOpt?.count, undefined);
  assert.equal(r.geschaetzt, true);
  assert.equal(r.count, 100); // Seite 2 ist voll: mindestens 50 + 50
  assert.equal(r.data?.length, 50);
});

test("Volltext mit großer Schätzung (auch nur Ausschluss): Zahl ist die Schätzung", async () => {
  const { sb } = zweiSchritte(["a:1"], null, 900);
  const r = await ladeStellen(sb, leseFilter({ ohne: "Praktikum", volltext: "1" }), opt, undefined);
  assert.equal(r.count, 900);
  assert.equal(r.geschaetzt, true);
});

test("Volltext-Haken ohne Suchwort und ohne gültiges Ausschlusswort: zählt exakt wie bisher, keine Schätzung", async () => {
  const { sb, abfragen } = zweiSchritte(["a:1"], 7);
  const r = await ladeStellen(sb, leseFilter({ volltext: "1", stadt: "Berlin", ohne: "x" }), opt, undefined);
  assert.equal(abfragen.find(schritt1)!.selectOpt?.count, "exact");
  assert.ok(!abfragen.some(kopf));
  assert.equal(r.count, 7);
  assert.ok(!r.geschaetzt);
});

test("Passung mit Volltext: Gesamtzahl als Planer-Schätzung (Kopf-Abfrage planned), nie unter den gezeigten Zeilen", async () => {
  const { sb, abfragen } = attrappe((q) => kopf(q) ? { data: null, count: 12, error: null } : { data: zeilen(50), count: null, error: null });
  const r = await ladeStellen(sb, passung({ volltext: "1" }), opt, undefined);
  assert.equal(abfragen.find(kopf)?.selectOpt?.count, "planned");
  assert.ok(ist(abfragen.find(kopf)!, "limit", 0));
  assert.equal(r.geschaetzt, true);
  assert.equal(r.count, 50);
});

// ---- Passung in zwei Schritten (P183: 7 Zeitabbrüche am 26.12. mit Stadtfilter bzw. Titelsuche) ----
const passungZwei = (bew: string[], unb: string[], zeile: (q: Abfrage) => Antwort) => attrappe((q) => gesamtAbfrage(q) ? { data: zeilen(5), count: null, error: null }
  : schritt2(q) ? zeile(q) : { data: (unbewertetFilter(q) ? unb : bew).map((id) => ({ id })), count: null, error: null });

test("Passung mit Filter: Bewertete und Unbewertete lesen nur Index-Spalten, danach eine Zeilenabfrage in der Reihenfolge der ids", async () => {
  const { sb, abfragen } = passungZwei(["c:1", "a:1"], ["b:1"], () => ({ data: ["a:1", "b:1", "c:1"].map((id) => ({ id, zeile: true })), count: null, error: null }));
  const r = await ladeStellen(sb, passung({ stadt: "Berlin", level: "Senior", gehalt_min: "60000", schaetzung: "1" }), opt, undefined);
  const ids = abfragen.filter((q) => bewertetFilter(q) || unbewertetFilter(q));
  assert.equal(ids.length, 2);
  for (const q of ids) {
    assert.equal(auswahl(q), "id,companies!inner(aktiv)");
    assert.deepEqual(jobsSpalten(q).filter((c) => c !== "passung_sortwert" && !INDEX_061.has(c)), []); // passung_sortwert kommt aus cv_ergebnisse
  }
  const z = abfragen.filter(schritt2);
  assert.equal(z.length, 1);
  assert.equal(z[0].quelle, "from:stellen_passung");
  assert.equal(auswahl(z[0]), SPALTEN_ANGEMELDET);
  assert.ok(ist(z[0], "in", "id", ["c:1", "a:1", "b:1"]));
  assert.deepEqual(r.data, ["c:1", "a:1", "b:1"].map((id) => ({ id, zeile: true })));
});

test("Passung mit Filter: Fehler der Zeilenabfrage wird durchgereicht, keine halbe Liste", async () => {
  const fehler = { code: "57014", message: "timeout" };
  const r = await ladeStellen(passungZwei(["a:1"], [], () => ({ data: null, count: null, error: fehler })).sb, passung(), opt, undefined);
  assert.deepEqual(r.error, fehler);
  assert.equal(r.data, null);
});

test("Passung mit Filter ohne Treffer: keine Zeilenabfrage", async () => {
  const { sb, abfragen } = passungZwei([], [], () => ({ data: [], count: null, error: null }));
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.deepEqual(r.data, []);
  assert.ok(!abfragen.some(schritt2));
});

test("Passung ohne Filter oder mit Rangliste: weiter alle Spalten in einer Abfrage", async () => {
  for (const [f, facetten] of [[leseFilter({ sort: "passung" }), { A: 70 }], [passung({ liste: "test-a" }), undefined]] as const) {
    const { sb, abfragen } = attrappe(() => ({ data: zeilen(50), count: null, error: null }));
    await ladeStellen(sb, f, opt, facetten);
    assert.ok(!abfragen.some(schritt2));
    assert.notEqual(auswahl(abfragen.find(bewertetFilter)!), "id,companies!inner(aktiv)");
    assert.notEqual(auswahl(abfragen.find(bewertetFilter)!), "id");
  }
});
