import { test } from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { leseFilter } from "../lib/filter.ts";
import { ladeAbfrageOpt, stellenFilter } from "../lib/stellen.ts";
import { rankingFilter } from "../lib/rankings.ts";
import { deutschWirksam } from "../lib/sprachniveau.ts";
import { sucheFilter, pendelPasst, suchenTreffer, type Konto } from "../lib/suchen-treffer.ts";
import { hauptprogramm } from "../scripts/suchen-treffer.ts";
import { existsSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const JSON_KOPF = { headers: { "Content-Type": "application/json" } };

function client(aufrufe: URL[]) {
  return createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: async (input) => {
      const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
      aufrufe.push(url);
      const t = url.pathname.split("/").at(-1);
      const antwort = t === "sperrliste" ? [{ unternehmen: "Gesperrt AG" }] : t === "synonymgruppen" ? [{ begriffe: ["Data", "Daten"] }] : t === "such_einstellung" ? { abschluss: 2 } : [];
      return new Response(JSON.stringify(antwort), JSON_KOPF);
    } },
  });
}

// Vergleichbar: Pfad plus alle Parameter außer Auswahl, Reihenfolge und Seitenbereich.
const vergleich = (u: URL) => ({ pfad: u.pathname, p: [...u.searchParams].filter(([k]) => !["select", "order", "limit", "offset"].includes(k)) });

test("Nachtlauf und Website erzeugen dieselben Filter", async () => {
  const k: Konto = { niveau: "C1", pendelStart: false };
  // Kanonische Schreibweise (wie filterZuUrl sie speichert), sonst wäre die Adresse ungültig.
  const adressen = ["/stellen?q=Data", "/stellen?deutsch=B2", "/stellen?deutsch=alle", "/stellen?liste=abc", "/stellen?abschluss=alle&gehalt_min=60000&nur_angabe=1", "/stellen?stadt=M%C3%BCnchen&sort=passung", "/stellen?pendel_max=30"];
  for (const adresse of adressen) {
    const params: Record<string, string[]> = {};
    for (const [n, v] of new URLSearchParams(adresse.split("?")[1])) (params[n] ??= []).push(v);

    // Website-Seite (wie app/stellen/page.tsx, Zeilenrechte ohne owner)
    const aw: URL[] = [];
    const sbW = client(aw);
    const opt = await ladeAbfrageOpt(sbW, true);
    const f = rankingFilter(leseFilter(params), true);
    f.pendel_max = null; f.pendel_bekannt = false;
    const deutsch = deutschWirksam(f.deutsch, k.niveau, true);
    aw.length = 0;
    await stellenFilter(sbW, { ...f, deutsch, sort: "neu" }, undefined, opt);
    const web = aw.map(vergleich);
    assert.equal(web.length, 1, adresse);

    // Nachtlauf-Seite
    const an: URL[] = [];
    const sbN = client(an);
    const optN = await ladeAbfrageOpt(sbN, true, "u1");
    const ladeN = [...an];
    an.length = 0;
    await stellenFilter(sbN, sucheFilter(adresse, k)!, undefined, optN);
    assert.deepEqual(an.map(vergleich), web, adresse);

    assert.equal(ladeN.filter((u) => u.searchParams.get("owner_id") === "eq.u1").length, 3, adresse);
    const ladeW: URL[] = [];
    await ladeAbfrageOpt(client(ladeW), true);
    assert.equal(ladeW.filter((u) => u.searchParams.has("owner_id")).length, 0, adresse);
  }
  assert.equal(sucheFilter("/fremd", k), null);
  assert.equal(sucheFilter("/stellen?x=1", k), null);
});

// ---- Task 1: Treffer je Konto ----
type Zeile = Record<string, unknown>;
function fake(aufrufe: URL[], tabellen: Record<string, (owner: string, url: URL) => { status?: number; body: unknown }>): typeof fetch {
  return async (input) => {
    const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : (input as Request).url);
    aufrufe.push(url);
    const teile = url.pathname.split("/");
    const t = url.pathname.includes("/rpc/") ? "rpc/" + teile.at(-1) : teile.at(-1)!;
    const owner = (url.searchParams.get("owner_id") ?? "").replace("eq.", "");
    const r = (tabellen[t] ?? (() => ({ body: [] })))(owner, url);
    return new Response(JSON.stringify(r.body), { status: r.status ?? 200, ...JSON_KOPF });
  };
}
const clientMit = (f: typeof fetch) => createClient("https://datenbank.example.invalid", "test", { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false }, global: { fetch: f } });

test("pendelPasst wie pendel_passt", () => {
  assert.equal(pendelPasst(undefined, true, 15, true), true);
  assert.equal(pendelPasst(undefined, false, 30, true), false);
  assert.equal(pendelPasst(undefined, false, 30, false), true);
  assert.equal(pendelPasst({ minuten: null }, false, 30, true), false);
  assert.equal(pendelPasst({ minuten: 40 }, false, 30, false), false);
  assert.equal(pendelPasst({ minuten: 25 }, false, 30, false), true);
  assert.equal(pendelPasst({ minuten: 120 }, false, null, true), true);
});

test("Treffer je Konto, still, ungültige Suche, nur Zahlen", async () => {
  const a: URL[] = [];
  const suchen: Zeile[] = [
    { owner_id: "u1", name: "Data", adresse: "/stellen?q=Data" },
    { owner_id: "u1", name: "Alt (still)", adresse: "/stellen?q=Alt" },
    { owner_id: "u1", name: "Kaputt", adresse: "/stellen?x=1" },
    { owner_id: "u2", name: "Weg", adresse: "/stellen?liste=weg" },
  ];
  // Rangliste: übersprungen und gezählt, nicht als Fehler
  const sb = clientMit(fake(a, {
    suchen: () => ({ body: suchen }),
    digest_stand: () => ({ body: [{ ab: "2026-12-05" }] }),
    jobs: (_o, u) => ({ body: u.searchParams.get("select")?.includes("remote") ? [{ id: "A:2", remote: false }, { id: "A:1", remote: false }] : [] }),
    "rpc/ranking_stellen": () => ({ status: 400, body: { code: "22023", message: "Geheim AG …" } }),
  }));
  const r = await suchenTreffer(sb, "2026-12-10");
  assert.deepEqual(r.konten.u1, [{ name: "Data", adresse: "/stellen?q=Data", ids: ["A:2", "A:1"] }]);
  assert.deepEqual(r.konten.u2, []);
  assert.equal(r.suchen, 3);
  assert.equal(r.fehler, 1);
  assert.equal(r.rangliste, 1);
  assert.ok(a.some((u) => u.pathname.endsWith("/jobs") && u.searchParams.get("erstmals_gesehen") === "gt.2026-12-05"));
});

test("Suchen mit Rangliste oder Rangkategorie: übersprungen, gezählt, keine Ranking-Abfrage", async () => {
  const a: URL[] = [];
  const sb = clientMit(fake(a, {
    suchen: () => ({ body: [
      { owner_id: "u1", name: "L", adresse: "/stellen?liste=abc" }, { owner_id: "u1", name: "K", adresse: "/stellen?rangkategorie=Beratung" },
      { owner_id: "u1", name: "Data", adresse: "/stellen?q=Data" },
    ] }),
    jobs: (_o, u) => ({ body: u.searchParams.get("select")?.includes("remote") ? [{ id: "A:1", remote: false }] : [] }),
  }));
  const r = await suchenTreffer(sb, "2026-12-10");
  assert.equal(r.rangliste, 2);
  assert.equal(r.fehler, 0);
  assert.deepEqual(r.konten.u1.map((t) => t.name), ["Data"]);
  assert.ok(!a.some((u) => u.pathname.includes("ranking")));
});

for (const tabelle of ["sperrliste", "synonymgruppen", "such_einstellung"]) test(`Lesefehler bei ${tabelle} überspringt das Konto (Nachtlauf)`, async () => {
  const sb = clientMit(fake([], {
    suchen: () => ({ body: [
      { owner_id: "u1", name: "A", adresse: "/stellen?q=A" }, { owner_id: "u1", name: "B", adresse: "/stellen?q=B" },
      { owner_id: "u2", name: "C", adresse: "/stellen?q=C" },
    ] }),
    [tabelle]: (o) => o === "u1" ? { status: 500, body: { code: "XX000", message: "Geheim AG" } } : { body: tabelle === "such_einstellung" ? { abschluss: 1 } : [] },
    jobs: (_o, u) => ({ body: u.searchParams.get("select")?.includes("remote") ? [{ id: "A:1", remote: false }] : [] }),
  }));
  const r = await suchenTreffer(sb, "2026-12-10");
  assert.deepEqual(r.konten.u1, []);
  assert.equal(r.fehler, 2);
  assert.deepEqual(r.konten.u2.map((t) => t.name), ["C"]);
});

test("Pendel im Speicher", async () => {
  const a: URL[] = [];
  const sb = clientMit(fake(a, {
    suchen: () => ({ body: [{ owner_id: "u1", name: "Nah", adresse: "/stellen?pendel_max=30" }] }),
    pendel_start: () => ({ body: [{ haltestelle_id: "h" }] }),
    jobs: (_o, u) => ({ body: u.searchParams.get("select")?.includes("remote") ? [{ id: "A:1", remote: false }, { id: "A:2", remote: true }, { id: "A:3", remote: false }] : [] }),
    pendelzeiten: () => ({ body: [{ job_id: "A:1", minuten: 20 }, { job_id: "A:3", minuten: 50 }] }),
  }));
  const r = await suchenTreffer(sb, "2026-12-10");
  assert.deepEqual(r.konten.u1[0].ids, ["A:1", "A:2"]);
  assert.ok(!a.some((u) => u.pathname.includes("pendel_stellen")));
});

test("CLI gibt nie Fehlertext aus", async () => {
  const datei = join(mkdtempSync(join(tmpdir(), "st-")), "t.json");
  const zeilen: string[] = [];
  const f: typeof fetch = async () => new Response(JSON.stringify({ code: "XX000", message: "Geheim AG" }), { status: 500, ...JSON_KOPF });
  const env = { SUPABASE_URL: "https://datenbank.example.invalid", SUPABASE_SERVICE_KEY: "test" };
  assert.equal(await hauptprogramm(datei, env, (z) => zeilen.push(z), f), 2); // Supabase 5xx = fremder Ausfall
  assert.equal(zeilen.length, 1);
  assert.match(zeilen[0], /fehlgeschlagen/);
  assert.doesNotMatch(zeilen[0], /Geheim/);
  assert.equal(existsSync(datei), false);
  const z2: string[] = [];
  assert.equal(await hauptprogramm(datei, {}, (z) => z2.push(z)), 1);
  assert.match(z2[0], /\(Umgebung\)/);
});

test("CLI: Exit 2 nur bei fremdem Ausfall (5xx, keine Verbindung), Zugangsfehler bleibt 1", async () => {
  const datei = join(mkdtempSync(join(tmpdir(), "st-")), "t.json");
  const env = { SUPABASE_URL: "https://datenbank.example.invalid", SUPABASE_SERVICE_KEY: "test" };
  const mit = (f: typeof fetch) => hauptprogramm(datei, env, () => {}, f);
  const antwort = (status: number, code: string) => async () => new Response(JSON.stringify({ code, message: "x" }), { status, ...JSON_KOPF });
  assert.equal(await mit(antwort(401, "PGRST301")), 1);
  assert.equal(await mit(antwort(403, "42501")), 1);
  assert.equal(await mit(antwort(400, "42703")), 1);
  assert.equal(await mit(antwort(503, "PGRST000")), 2);
  assert.equal(await mit(async () => { throw new TypeError("fetch failed"); }), 2);
});

for (const tabelle of ["sprach_einstellung", "pendel_start", "digest_stand"]) test(`Lesefehler bei ${tabelle} überspringt das Konto`, async () => {
  const kaputt = (o: string) => o === "u1" ? { status: 500, body: { code: "XX000", message: "Geheim AG" } } : { body: [] };
  const sb = clientMit(fake([], {
    suchen: () => ({ body: [
      { owner_id: "u1", name: "A", adresse: "/stellen?q=A" }, { owner_id: "u1", name: "B", adresse: "/stellen?q=B" }, { owner_id: "u1", name: "S (still)", adresse: "/stellen?q=S" },
      { owner_id: "u2", name: "C", adresse: "/stellen?q=C" },
    ] }),
    [tabelle]: kaputt,
    jobs: (_o, u) => ({ body: u.searchParams.get("select")?.includes("remote") ? [{ id: "A:1", remote: false }] : [] }),
  }));
  const r = await suchenTreffer(sb, "2026-12-10");
  assert.deepEqual(r.konten.u1, []);
  assert.equal(r.fehler, 2);
  assert.deepEqual(r.konten.u2, [{ name: "C", adresse: "/stellen?q=C", ids: ["A:1"] }]);
});

test("Pendelzeiten-Lesefehler überspringt nur diese Suche", async () => {
  const sb = clientMit(fake([], {
    suchen: () => ({ body: [
      { owner_id: "u1", name: "Nah", adresse: "/stellen?pendel_max=30" }, { owner_id: "u1", name: "Data", adresse: "/stellen?q=Data" },
      { owner_id: "u2", name: "C", adresse: "/stellen?q=C" },
    ] }),
    pendel_start: () => ({ body: [{ haltestelle_id: "h" }] }),
    jobs: (_o, u) => ({ body: u.searchParams.get("select")?.includes("remote") ? [{ id: "A:1", remote: false }] : [] }),
    pendelzeiten: () => ({ status: 500, body: { code: "XX000", message: "Geheim AG" } }),
  }));
  const r = await suchenTreffer(sb, "2026-12-10");
  assert.equal(r.fehler, 1);
  assert.deepEqual(r.konten.u1.map((t) => t.name), ["Data"]);
  assert.equal(r.konten.u2.length, 1);
});
