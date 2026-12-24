import test from "node:test";
import assert from "node:assert/strict";
import { firmenStellenMit, gruppiere, ladeListenAnsicht } from "../lib/listen-ansicht.ts";
import { ladeRankingZuordnungen, type RankingZuordnung } from "../lib/rankings.ts";
import { leseFilter } from "../lib/filter.ts";
import { SPALTEN } from "../lib/stellen.ts";

const z = (unternehmen: string, liste_id: string, rang: number | null, name = liste_id.toUpperCase()): RankingZuordnung =>
  ({ unternehmen, liste_id, name, jahr: 2026, rang, quelle_url: "https://beispiel.example/", lizenz: "test" });
const kat = new Map([["dax", "Börsennotiert"], ["mdax", "Börsennotiert"], ["sdax", "Börsennotiert"], ["tecdax", "Börsennotiert"],
  ["top", "Top-Arbeitgeber"], ["index", "Innovation"], ["neu-boerse", "Börsennotiert"]]);
const stellen = (...n: [string, number][]) => new Map(n);
const leer = new Map<string, string>();

test("Liste mit Rang sortiert Kacheln nach Rang", () => {
  const b = gruppiere([z("B", "top", 2), z("A", "top", 1), z("C", "top", 3)], stellen(["A", 1], ["B", 2], ["C", 3]), new Map(), leer, "top", kat);
  assert.deepEqual(b[0].kacheln.map((k) => k.firma), ["A", "B", "C"]);
  assert.equal(b[0].kacheln[1].stellen, 2);
});

test("Liste ohne Rang: größte Firma zuerst, unbekannte Größe zuletzt, dann Name", () => {
  const g = new Map([["Klein", 0], ["Gross", 3], ["Mitte", 2], ["Unbekannt", 99]]);
  const b = gruppiere(["Unbekannt", "Klein", "Mitte", "Gross", "Zeta", "Alpha"].map((n) => z(n, "index", null)),
    stellen(...["Unbekannt", "Klein", "Mitte", "Gross", "Zeta", "Alpha"].map((n) => [n, 1] as [string, number])), g, leer, "index", kat);
  assert.deepEqual(b[0].kacheln.map((k) => k.firma), ["Gross", "Mitte", "Klein", "Alpha", "Unbekannt", "Zeta"]);
});

test("Firma ohne passende Stelle und leere Liste fehlen", () => {
  const b = gruppiere([z("A", "dax", 1), z("B", "dax", 2), z("C", "mdax", 1)], stellen(["A", 1]), new Map(), leer, "alle", kat);
  assert.deepEqual(b.map((x) => x.id), ["alle"]);
  assert.deepEqual(b[0].kacheln.map((k) => k.firma), ["A"]);
});

test("alle: gemeinsame Firmenkacheln, mehrere Top-10-Listen zuerst", () => {
  const zu = [z("X", "tecdax", 5), z("X", "dax", 3), z("Y", "sdax", 1), z("Z", "mdax", 1)];
  const b = gruppiere(zu, stellen(["X", 2], ["Y", 1], ["Z", 1]), new Map(), leer, "alle", kat);
  assert.deepEqual(b.map((x) => x.id), ["alle"]);
  assert.deepEqual(b[0].kacheln.map(k=>k.firma),["X","Y","Z"]);
  assert.match(b[0].kacheln[0].hinweis!,/Top 3 \(2 Listen\)/);
});

test("alle: maximal zwei Kategorien plus weitere, keine Listennamen", () => {
  const zu = [z("A", "index", null), z("A", "neu-boerse", 1, "Neu"), z("A", "dax", 1), z("A", "top", 1)];
  const b = gruppiere(zu, stellen(["A", 1]), new Map(), leer, "alle", kat);
  assert.equal(b[0].kacheln.length,1);
  assert.equal(b[0].kacheln[0].hinweis,'Top-Arbeitgeber · Top 3 · Börsennotiert · Top 3 (2 Listen) · +1 weitere');
});

test('Freunde erhalten keine Stufen oder genauen Plätze',()=>{
  const b=gruppiere([z('A','top',1)],stellen(['A',1]),new Map(),leer,'alle',kat,'ab',[],false);
  assert.equal(b[0].kacheln[0].hinweis,'Top-Arbeitgeber');assert.equal(b[0].kacheln[0].rang,null);
  assert.equal(gruppiere([z('A','top',1)],stellen(['A',1]),new Map(),leer,'top',kat,'ab',[],false)[0].kacheln[0].rang,null);
});

test('Kategoriefilter bewertet Kacheln global nur anhand passender Listen',()=>{
  const kategorien=new Map([['a','Innovation'],['b','Innovation'],['c','Top-Arbeitgeber']]);
  const zu=[z('A','a',5),z('A','c',3),z('B','a',4),z('B','b',5)];
  const alle=gruppiere(zu,stellen(['A',1],['B',1]),new Map(),leer,'alle',kategorien);
  const gefiltert=gruppiere(zu,stellen(['A',1],['B',1]),new Map(),leer,'alle',kategorien,'ab',['Innovation']);
  assert.deepEqual(alle[0].kacheln.map(k=>k.firma),['A','B']);
  assert.deepEqual(gefiltert[0].kacheln.map(k=>k.firma),['B','A']);
  assert.match(gefiltert[0].kacheln[0].hinweis!,/^Innovation/);
});

test("einzelne Liste zeigt nur diese", () => {
  const b = gruppiere([z("A", "dax", 1), z("A", "mdax", 1)], stellen(["A", 1]), new Map(), leer, "mdax", kat);
  assert.deepEqual(b.map((x) => x.id), ["mdax"]);
});

test("Logo und Rang landen in der Kachel", () => {
  const b = gruppiere([z("A", "dax", 7)], stellen(["A", 4]), new Map(), new Map([["A", "https://logo.example/a.png"]]), "dax", kat);
  assert.deepEqual(b[0].kacheln[0], { firma: "A", logo: "https://logo.example/a.png", rang: 7, stellen: 4 });
});

test("richtung auf: Rang letzter zuerst, Größe klein zuerst; ohne Rang/Größe bleiben hinten", () => {
  const rang = gruppiere([z("B", "top", 2), z("A", "top", 1), z("C", "top", 3), z("N", "top", null)], stellen(["A", 1], ["B", 1], ["C", 1], ["N", 1]), new Map(), leer, "top", kat, "auf");
  assert.deepEqual(rang[0].kacheln.map((k) => k.firma), ["C", "B", "A", "N"]);
  const g = new Map([["Klein", 0], ["Gross", 3], ["Unbekannt", 99]]);
  const ohne = gruppiere(["Unbekannt", "Klein", "Gross", "Zeta"].map((n) => z(n, "index", null)),
    stellen(...["Unbekannt", "Klein", "Gross", "Zeta"].map((n) => [n, 1] as [string, number])), g, leer, "index", kat, "auf");
  assert.deepEqual(ohne[0].kacheln.map((k) => k.firma), ["Klein", "Gross", "Unbekannt", "Zeta"]);
});

test("firmenStellen: mehr als 100 Treffer geben einen Link auf die gefilterte Liste", async () => {
  const viele = Array.from({ length: 101 }, (_, i) => ({ id: "a:" + i, titel: "T", ort: null, companies: {} }));
  const r = await firmenStellenMit(attrappe({ data: viele, error: null }).sb, { admin: false }, "SAP", "seit=7");
  assert.ok("stellen" in r && r.stellen.length === 100);
  assert.ok("alle" in r && r.alle === "/stellen?firma=SAP&seit=7");
});

// Aufzeichnende Attrappe: jede Methode merkt sich Name und Argumente und gibt dieselbe Kette zurück; await liefert das Ergebnis.
function attrappe(ergebnis: { data: unknown; error: unknown } = { data: [], error: null }) {
  const calls: [string, unknown[]][] = [];
  const kette: unknown = new Proxy({}, { get: (_t, name: string) => name === "then"
    ? (res: (v: unknown) => void) => res(ergebnis)
    : (...a: unknown[]) => { calls.push([name, a]); return kette; } });
  return { sb: kette as never, calls };
}

test("firmenStellen ohne Anmeldung: Fehler, keine Abfrage", async () => {
  const { sb, calls } = attrappe();
  const r = await firmenStellenMit(sb, null, "SAP", "");
  assert.ok("fehler" in r);
  assert.equal(calls.length, 0);
});

test("firmenStellen: Filter aus der Adresse und die Firma werden angewendet, ohne Passung neueste zuerst", async () => {
  const { sb, calls } = attrappe({ data: [{ id: "a:1", titel: "T", ort: "München", companies: {} }], error: null });
  const r = await firmenStellenMit(sb, { admin: false }, "SAP", "modell=Remote&seit=7&sort=rangliste");
  // Ganze Zeilen wie in der Stellenliste (Karten wie bei „Empfohlen“, Q493) und der Filter für die Karten
  assert.ok("stellen" in r);
  assert.deepEqual(r.stellen, [{ id: "a:1", titel: "T", ort: "München", companies: {} }]);
  assert.deepEqual(r.f.modell, ["Remote"]);
  assert.ok(calls.some(([n, a]) => n === "select" && a[0] === SPALTEN));
  // L5: die Zahl wird nie gelesen, also kein count: exact
  assert.ok(calls.some(([n, a]) => n === "select" && a[1] === undefined));
  assert.ok(calls.some(([n, a]) => n === "in" && a[0] === "arbeitsmodell" && (a[1] as string[])[0] === "Remote"));
  assert.ok(calls.some(([n, a]) => n === "gte" && a[0] === "erstmals_gesehen"));
  assert.ok(calls.some(([n, a]) => n === "eq" && a[0] === "unternehmen" && a[1] === "SAP"));
  assert.ok(calls.some(([n, a]) => n === "order" && a[0] === "erstmals_gesehen"));
  assert.ok(!calls.some(([n, a]) => n === "order" && a[0] === "passung_sortwert"));
});

test("firmenStellen: ungültige Eingaben und Datenbankfehler ergeben Fehler", async () => {
  assert.ok("fehler" in await firmenStellenMit(attrappe().sb, { admin: false }, "", ""));
  assert.ok("fehler" in await firmenStellenMit(attrappe().sb, { admin: false }, 5, ""));
  assert.ok("fehler" in await firmenStellenMit(attrappe({ data: null, error: { code: "x" } }).sb, { admin: false }, "SAP", ""));
});

// Zählende Attrappe: Tabellen/RPCs werden gezählt, Zählseiten (order("id").gt("id", letzte).limit) liefern 1000 Zeilen je Seite bis "gesamt".
// mitCount: je Seitenabfrage, ob eine Zählung (count) angefordert wurde; gt: die Blätter-Marken.
// Aggregat-Modus (select enthält count()): antwortet mit Gruppenzeilen { unternehmen, anzahl, groesse_rang, logo_url } statt Seiten,
// geblättert über gt("unternehmen", …); gruppen = Zahl der Firmen (Standard 5, F0 hat 7 Stellen, anzahl als Text wie bei bigint).
// aggregatFehler: die Aggregat-Abfrage scheitert mit diesem Fehler (seit dem Hotfix 24.12. immer Meldung, keine Seiten-Schleife mehr).
function zaehler(o: { gesamt?: number; fehlerSeite?: number; gruppen?: number; aggregatFehler?: { code: string } } = {}) {
  const n: Record<string, number> = {};
  const mitCount: boolean[] = []; const gt: unknown[][] = []; const zuFirmen: string[][] = [];
  const mk = (key: string, rpcOpt?: { count?: string }) => {
    n[key] = (n[key] ?? 0) + 1;
    if (key === "rpc:ranking_stellen") mitCount.push(!!rpcOpt?.count);
    let von = 0; let aggregat = false;
    const kette: unknown = new Proxy({}, { get: (_t, name: string) => name === "then"
      ? (res: (v: unknown) => void) => {
        if (aggregat && (key === "from:jobs" || key === "rpc:ranking_stellen")) {
          if (o.aggregatFehler) return res({ data: null, error: o.aggregatFehler });
          const m = Math.max(0, Math.min(1000, (o.gruppen ?? 5) - von));
          return res({ data: Array.from({ length: m }, (_, i) => ({ unternehmen: "F" + String(von + i).padStart(4, "0"), anzahl: String(von + i === 0 ? 7 : 1), groesse_rang: 2, logo_url: "https://l/x.png" })), error: null });
        }
        if (key === "from:jobs" || key === "rpc:ranking_stellen") {
          if (von === (o.fehlerSeite ?? -1) * 1000) return res({ data: null, error: { code: "x" } });
          const m = Math.max(0, Math.min(1000, (o.gesamt ?? 0) - von));
          return res({ data: Array.from({ length: m }, (_, i) => ({ id: String(von + i).padStart(6, "0"), unternehmen: "F" + ((von + i) % 5), companies: { groesse_rang: 2, logo_url: "https://l/x.png" } })), error: null });
        }
        if (key === "rpc:ranking_zuordnungen") return res({ data: [{ unternehmen: "F0000", liste_id: "dax", name: "DAX", jahr: 2026, rang: 1, quelle_url: "https://beispiel.example/", lizenz: "test" }], error: null });
        return res({ data: [], error: null });
      }
      : (...a: unknown[]) => {
        if (name === "select" && /count\(\)/.test(String(a[0]))) aggregat = true;
        if (name === "select" && key === "from:jobs" && !aggregat) mitCount.push(!!(a[1] as { count?: string } | undefined)?.count);
        if (name === "gt") { gt.push(a); von = a[0] === "unternehmen" ? Number(String(a[1]).slice(1)) + 1 : Number(a[1]) + 1; }
        return kette;
      } });
    return kette;
  };
  return { sb: { from: (t: string) => mk("from:" + t), rpc: (r: string, args?: { p_firmen?: string[] }, opt?: { count?: string }) => { if (r === "ranking_zuordnungen") zuFirmen.push(args?.p_firmen ?? []); return mk("rpc:" + r, opt); } } as never, n, mitCount, gt, zuFirmen };
}

test("ladeListenAnsicht ohne wirksamen Filter: Zahlen aus den Firmen-Facetten, keine jobs-Abfrage, Logos aus companies", async () => {
  const { sb, n, gt, zuFirmen } = zaehler({ gesamt: 2500 });
  const r = await ladeListenAnsicht(sb, leseFilter({}), "alle", false, undefined, { F0000: 7, F0001: 1, Leer: 0 });
  assert.equal(r.fehler, null);
  assert.equal(n["from:jobs"], undefined);
  assert.deepEqual(gt, []);
  assert.equal(n["from:companies"], 1);
  assert.deepEqual(zuFirmen[0], ["F0000", "F0001"]);
  assert.deepEqual(r.bloecke[0].kacheln.map((k) => [k.firma, k.stellen]), [["F0000", 7], ["F0001", 1]]);
});

test("ladeListenAnsicht mit wirksamem Filter: Facetten zählen nicht, Aggregat über jobs", async () => {
  const { sb, n } = zaehler({ gesamt: 2500 });
  const r = await ladeListenAnsicht(sb, leseFilter({ q: "sap" }), "alle", false, undefined, { F0000: 7 });
  assert.equal(r.fehler, null);
  assert.equal(n["from:jobs"], 1);
});

test("ladeListenAnsicht: Ranglisten-Filter → companies-Abfrage für Logos bleibt", async () => {
  const { sb, n, mitCount } = zaehler({ gesamt: 10 });
  const r = await ladeListenAnsicht(sb, leseFilter({ liste: ["dax"] }), "alle");
  assert.equal(r.fehler, null);
  assert.equal(n["rpc:ranking_stellen"], 1);
  assert.equal(n["from:companies"], 1);
  assert.deepEqual(mitCount, [false]);
});

test("ladeRankingZuordnungen: 120 Firmen → eine RPC", async () => {
  const { sb, n } = zaehler();
  const r = await ladeRankingZuordnungen(sb, true, Array.from({ length: 120 }, (_, i) => "F" + i));
  assert.equal(r.fehler, null);
  assert.equal(n["rpc:ranking_zuordnungen"], 1);
});

test("ladeListenAnsicht: Aggregat-Fehler (nicht 57014) → fehler gesetzt, keine Blöcke, keine Schleife über Stellen", async () => {
  const { sb, n, gt } = zaehler({ gesamt: 2500, aggregatFehler: { code: "PGRST123" } });
  const r = await ladeListenAnsicht(sb, leseFilter({}), "alle");
  assert.ok(r.fehler);
  assert.deepEqual(r.bloecke, []);
  assert.equal(n["from:jobs"], 1);
  assert.deepEqual(gt, []);
});

test("firmenStellen mit Nutzerfiltern: Mindestgehalt, Sperrliste und Dubletten gelten auch in der aufgeklappten Firma", async () => {
  const opt = { angemeldet: true, sperrliste: ["Boese AG"], synonyme: [] };
  const { sb, calls } = attrappe({ data: [], error: null });
  const r = await firmenStellenMit(sb, { admin: false }, "SAP", "gehalt_min=70000", opt);
  assert.ok("stellen" in r);
  assert.ok(calls.some(([n, a]) => n === "is" && a[0] === "dublette_von"));
  assert.ok(calls.some(([n, a]) => n === "or" && String(a[0]).includes("f_gehalt_max.gte.70000")));
  assert.ok(calls.some(([n, a]) => n === "not" && a[0] === "unternehmen" && String(a[2]).includes("Boese AG")));
  // Ohne opt (angemeldet, ohne Nutzerfilter; Gäste lehnt firmenStellenMit ab): keine Nutzerfilter, aber der Dubletten-Filter gilt auch hier (Q869, Migration 047)
  const alt = attrappe({ data: [], error: null });
  await firmenStellenMit(alt.sb, { admin: false }, "SAP", "gehalt_min=70000");
  assert.ok(alt.calls.some(([n, a]) => n === "is" && a[0] === "dublette_von"));
  assert.ok(!alt.calls.some(([n, a]) => n === "or" && String(a[0]).includes("f_gehalt_max")));
});

test("ladeListenAnsicht mit Aggregat: eine Abfrage, keine Seiten-Schleife, Zahlen aus count()", async () => {
  const { sb, n, mitCount, gt } = zaehler({ gesamt: 2500 });
  const r = await ladeListenAnsicht(sb, leseFilter({}), "alle");
  assert.equal(r.fehler, null);
  assert.equal(n["from:jobs"], 1);
  assert.deepEqual(gt, []);
  assert.deepEqual(mitCount, []);
  assert.equal(n["from:companies"], undefined);
  // F0000 hat laut Aggregat 7 Stellen (anzahl kommt als Text), dazu Rang aus der Zuordnung
  const k = r.bloecke[0].kacheln.find((x) => x.firma === "F0000")!;
  assert.equal(k.stellen, 7);
  assert.equal(k.logo, "https://l/x.png");
});

test("ladeListenAnsicht: Zeitfehler 57014 beim Aggregat → sofort Fehler, keine Schleife", async () => {
  const { sb, n } = zaehler({ gesamt: 2500, aggregatFehler: { code: "57014" } });
  const r = await ladeListenAnsicht(sb, leseFilter({}), "alle");
  assert.ok(r.fehler);
  assert.equal(n["from:jobs"], 1);
});

test("ladeListenAnsicht, Ranglisten-Filter: Aggregat über ranking_stellen, Logos weiter aus companies", async () => {
  const { sb, n, mitCount, zuFirmen } = zaehler({ gruppen: 3 });
  const r = await ladeListenAnsicht(sb, leseFilter({ liste: ["dax"] }), "alle");
  assert.equal(r.fehler, null);
  assert.equal(n["rpc:ranking_stellen"], 1);
  assert.equal(n["from:companies"], 1);
  assert.deepEqual(mitCount, [false]);
  assert.deepEqual(zuFirmen[0], ["F0000", "F0001", "F0002"]);
});

test("ladeListenAnsicht: genau 1.000 Gruppen → zweite Aggregat-Seite mit gt(unternehmen, letzte)", async () => {
  const { sb, n, gt, zuFirmen } = zaehler({ gruppen: 1500 });
  const r = await ladeListenAnsicht(sb, leseFilter({}), "alle");
  assert.equal(r.fehler, null);
  assert.equal(n["from:jobs"], 2);
  assert.deepEqual(gt, [["unternehmen", "F0999"]]);
  assert.equal(zuFirmen[0].length, 1500);
});
