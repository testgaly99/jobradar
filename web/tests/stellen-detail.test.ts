import test from "node:test";
import assert from "node:assert/strict";
import { ladeStellenDetail } from "../lib/stellen-detail.ts";

type Abfrage = { quelle: string; calls: [string, unknown[]][] };

// Aufzeichnende Attrappe: antwort(abfrage) liefert das Ergebnis beim await.
function attrappe(antwort: (q: Abfrage) => { data: unknown; error: unknown }) {
  const abfragen: Abfrage[] = [];
  const mk = (quelle: string) => {
    const q: Abfrage = { quelle, calls: [] };
    abfragen.push(q);
    const kette: unknown = new Proxy({}, { get: (_t, name: string) => name === "then"
      ? (res: (v: unknown) => void) => res({ count: null, ...antwort(q) })
      : (...a: unknown[]) => { q.calls.push([name, a]); return kette; } });
    return kette;
  };
  return { sb: { from: (t: string) => mk("from:" + t), rpc: (r: string) => mk("rpc:" + r) } as never, abfragen };
}

const ist = (q: Abfrage, name: string, ...arg: unknown[]) => q.calls.some(([n, a]) => n === name && arg.every((x, i) => JSON.stringify(a[i]) === JSON.stringify(x)));
const von = (abfragen: Abfrage[], quelle: string) => abfragen.filter((q) => q.quelle === quelle);
const stelle = (extra: object = {}) => ({ id: "s:1", unternehmen: "Firma", url: "https://x.example/1", staedte: ["Berlin"], remote: false, ...extra });
const nutzer = { id: "u1", admin: false };
const abgleich = async () => null;
// Jobs-Abfragen mit Spaltenliste liefern die Stelle; alles andere leer.
const antwortStelle = (extra: object = {}, pendelStart: unknown = null) => (q: Abfrage) => {
  if (q.quelle === "from:jobs" && q.calls.some(([n, a]) => n === "select" && String(a[0]).includes("titel"))) return { data: stelle(extra), error: null };
  if (q.quelle === "from:pendel_start") return { data: pendelStart, error: null };
  return { data: null, error: null };
};

test("erste jobs-Abfrage enthält dublette_von, keine eigene Abfrage nur darauf", async () => {
  const { sb, abfragen } = attrappe(antwortStelle());
  await ladeStellenDetail(sb, nutzer, "s:1", abgleich);
  const spalten = abfragen.filter((q) => q.quelle === "from:jobs").map((q) => String(q.calls.find(([n]) => n === "select")![1][0]));
  assert.ok(spalten[0].includes("dublette_von"));
  assert.ok(!spalten.includes("dublette_von"));
});

test("Gast: keine Abfragen auf Konto-Tabellen", async () => {
  const { sb, abfragen } = attrappe(antwortStelle());
  await ladeStellenDetail(sb, null, "s:1", abgleich);
  const quellen = abfragen.map((q) => q.quelle);
  for (const t of ["from:applications", "from:wunschfirmen", "from:companies", "from:firmen_standorte", "from:pendel_start", "rpc:firmen_verlauf"]) assert.ok(!quellen.includes(t), t);
});

test("Pendelzeiten nur mit gesetztem Start", async () => {
  const mit = attrappe(antwortStelle({}, { haltestelle_id: "h", haltestelle_name: "H", fussweg_min: 5 }));
  await ladeStellenDetail(mit.sb, nutzer, "s:1", abgleich);
  const ohne = attrappe(antwortStelle());
  await ladeStellenDetail(ohne.sb, nutzer, "s:1", abgleich);
  const zeiten = (a: Abfrage[]) => a.filter((q) => q.quelle.includes("pendelzeit")).length;
  assert.ok(zeiten(mit.abfragen) > 0);
  assert.equal(zeiten(ohne.abfragen), 0);
});

test("dublette_von = X: Dubletten und Haupteintrag über X", async () => {
  const { sb, abfragen } = attrappe(antwortStelle({ dublette_von: "X" }));
  await ladeStellenDetail(sb, null, "s:1", abgleich);
  const jobs = von(abfragen, "from:jobs");
  assert.ok(jobs.some((q) => ist(q, "eq", "dublette_von", "X")));
  assert.ok(jobs.some((q) => ist(q, "eq", "id", "X")));
});

// #180 (Text nur einmal): gekuerzt_am bleibt eine eigene Abfrage, sonst scheitert ohne Migration 056 die ganze Stelle; Bewerbung mit Snapshot für den Rückfall.
test("gekuerzt_am eigene Abfrage, Bewerbung mit Snapshot-Spalten", async () => {
  const { sb, abfragen } = attrappe(antwortStelle());
  await ladeStellenDetail(sb, nutzer, "s:1", abgleich);
  const spalten = (quelle: string) => von(abfragen, quelle).map((q) => String(q.calls.find(([n]) => n === "select")![1][0]));
  assert.ok(!spalten("from:jobs")[0].includes("gekuerzt_am"));
  assert.ok(spalten("from:jobs").includes("gekuerzt_am"));
  assert.ok(spalten("from:applications").includes("id,status,snapshot_text,snapshot_abschnitte"));
});

test("Stelle fehlt: null", async () => {
  const { sb } = attrappe(() => ({ data: null, error: null }));
  assert.equal(await ladeStellenDetail(sb, nutzer, "s:1", abgleich), null);
});

// Dubletten wertet die KI nicht aus: sie zeigen die Auswertung des Haupteintrags, eine eigene (ältere) nur als Rückfall.
test("Dublette zeigt die KI-Auswertung des Haupteintrags, sonst die eigene", async () => {
  const lade = async (zeilen: object[], extra: object = { dublette_von: "X" }) => {
    const basis = antwortStelle(extra);
    const { sb } = attrappe((q) => q.calls.some(([n, a]) => n === "select" && String(a[0]).includes("ki_modell")) ? { data: zeilen, error: null } : basis(q));
    return (await ladeStellenDetail(sb, nutzer, "s:1", abgleich))!.kr.data;
  };
  const eigene = { id: "s:1", ki: { a: 1 }, ki_modell: "m" }, haupt = { id: "X", ki: { b: 2 }, ki_modell: "m" };
  assert.deepEqual(await lade([eigene, haupt]), haupt);
  assert.deepEqual(await lade([eigene, { ...haupt, ki: null, ki_modell: null }]), eigene);
  assert.deepEqual(await lade([{ ...eigene, ki: null }, { ...haupt, ki: null, ki_modell: "fehler" }]), { ...haupt, ki: null, ki_modell: "fehler" });
  assert.deepEqual(await lade([eigene], {}), eigene);
  assert.equal(await lade([], {}), null);
});
