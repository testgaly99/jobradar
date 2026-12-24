import test from "node:test";
import assert from "node:assert/strict";
import { leseFilter } from "../lib/filter.ts";
import { ladeStellen } from "../lib/stellen-laden.ts";
import type { AbfrageOpt } from "../lib/stellen.ts";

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

test("Passung, volle bewertete Seite: genau eine Datenabfrage, keine Abfrage der Unbewerteten", async () => {
  const { sb, abfragen } = attrappe((q) => kopf(q) ? { data: null, count: 500, error: null } : { data: zeilen(50), count: null, error: null });
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.equal(r.data?.length, 50);
  assert.equal(r.count, 500);
  assert.equal(abfragen.filter((q) => !kopf(q)).length, 1);
  assert.ok(!abfragen.some(unbewertetFilter));
  const d = abfragen.find((q) => !kopf(q))!;
  assert.ok(bewertetFilter(d));
  assert.ok(ist(d, "range", 0, 49));
  assert.equal(d.selectOpt?.count, undefined);
});

test("Passung, Seite 1 mit 30 Bewerteten: Rest wird mit Unbewerteten aufgefüllt (range 0–19)", async () => {
  const { sb, abfragen } = attrappe((q) => kopf(q) ? { data: null, count: 500, error: null }
    : unbewertetFilter(q) ? { data: zeilen(20).map((z) => ({ ...z, u: 1 })), count: null, error: null } : { data: zeilen(30), count: null, error: null });
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.equal(r.data?.length, 50);
  const u = abfragen.find(unbewertetFilter)!;
  assert.ok(ist(u, "range", 0, 19));
  assert.ok(ist(u, "order", "erstmals_gesehen", { ascending: false }));
  assert.equal(u.selectOpt?.count, undefined);
  assert.equal((r.data as { u?: number }[]).slice(30).every((z) => z.u === 1), true);
  assert.equal(r.count, 500);
});

test("Passung, Seite 3 ohne Bewertete: bewertete Gesamtzahl (Kopf-Zählung) bestimmt den Beginn der Unbewerteten", async () => {
  const { sb, abfragen } = attrappe((q) => kopf(q) ? { data: null, count: bewertetFilter(q) ? 70 : 500, error: null }
    : unbewertetFilter(q) ? { data: zeilen(50), count: null, error: null } : { data: [], count: null, error: null });
  const r = await ladeStellen(sb, passung({ seite: "3" }), opt, undefined);
  assert.equal(r.data?.length, 50);
  assert.ok(abfragen.some((q) => kopf(q) && bewertetFilter(q)));
  const u = abfragen.find(unbewertetFilter)!;
  assert.ok(ist(u, "range", 30, 79));
  assert.equal(r.count, 500);
});

test("Passung: Fehler der bewerteten Abfrage wird durchgereicht, keine weitere Abfrage der Unbewerteten", async () => {
  const fehler = { code: "57014", message: "timeout" };
  const { sb, abfragen } = attrappe((q) => kopf(q) ? { data: null, count: 500, error: null } : { data: null, count: null, error: fehler });
  const r = await ladeStellen(sb, passung(), opt, undefined);
  assert.deepEqual(r.error, fehler);
  assert.ok(!abfragen.some(unbewertetFilter));
});

test("Passung, Richtung auf: Sortwert absteigend, Unbewertete weiter am Ende", async () => {
  const { sb, abfragen } = attrappe((q) => kopf(q) ? { data: null, count: 5, error: null } : { data: zeilen(50), count: null, error: null });
  await ladeStellen(sb, passung({ dir: "auf" }), opt, undefined);
  const d = abfragen.find((q) => !kopf(q))!;
  assert.ok(ist(d, "order", "passung_sortwert", { ascending: false, nullsFirst: false }));
});

test("Passung ohne Filter mit Facetten: Gesamtzahl aus Facetten, keine Kopf-Zählung", async () => {
  const { sb, abfragen } = attrappe(() => ({ data: zeilen(50), count: null, error: null }));
  const r = await ladeStellen(sb, leseFilter({ sort: "passung" }), opt, { A: 70, B: 30 });
  assert.equal(r.count, 100);
  assert.ok(!abfragen.some(kopf));
});
