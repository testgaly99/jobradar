import { test } from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { leseFilter } from "../lib/filter.ts";
import { PRO_SEITE, SPALTEN, ladeLogos, stellenAbfrage, stellenFilter } from "../lib/stellen.ts";

test("Standard- und Rankingabfrage behalten sichere Seitenbereiche und 50 Treffer pro Seite", async () => {
  assert.equal(PRO_SEITE, 50);
  for (const mitListe of [false, true]) {
    const aufrufe: URL[] = [];
    const sb = createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
      global: { fetch: async (input) => {
        const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
        aufrufe.push(url);
        return new Response("[]", { headers: { "Content-Type": "application/json" } });
      } },
    });
    for (const [seite, offset] of [[1, "0"], [2, "50"], [3, "100"], [180143985094819, "9007199254740900"]] as const) {
      const f = leseFilter({ liste: mitListe ? "test-a" : undefined, sort: "neu", q: "Data" });
      const ergebnis = await stellenAbfrage(sb, { ...f, seite });
      assert.equal(ergebnis.error, null);
      const url = aufrufe.at(-1)!;
      assert.equal(url.pathname, mitListe ? "/rest/v1/rpc/ranking_stellen" : "/rest/v1/jobs");
      assert.equal(url.searchParams.get("offset"), offset);
      assert.equal(url.searchParams.get("limit"), "50");
      assert.equal(url.searchParams.get("order"), "erstmals_gesehen.desc,id.asc");
      assert.ok(url.searchParams.get("or")?.includes("titel.ilike"));
    }
    assert.equal(aufrufe.length, 4);
  }
});

test("Auch direkt gebaute ungültige Filter erzeugen in beiden Abfragewegen nur den ersten sicheren Bereich", async () => {
  for (const liste of [[], ["test-a"]]) {
    let anzahl = 0;
    const sb = createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
      global: { fetch: async (input) => {
        const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
        anzahl++;
        assert.equal(url.searchParams.get("offset"), "0");
        assert.equal(url.searchParams.get("limit"), "50");
        return new Response("[]", { headers: { "Content-Type": "application/json" } });
      } },
    });
    for (const seite of [0, -1, 1.5, NaN, Infinity, Number.MAX_SAFE_INTEGER, 180143985094820, 180143985094821]) {
      const ergebnis = await stellenAbfrage(sb, { ...leseFilter({}), liste, seite });
      assert.equal(ergebnis.error, null, String(seite));
    }
    assert.equal(anzahl, 8);
  }
});

for (const mitListe of [false, true]) {
  test(`${mitListe ? "Ranking" : "Standard"}: Größe wird vor Pagination global geordnet`, async () => {
    // Bereits geordnete künstliche Serverantwort; beweist den HTTP-Vertrag, keine SQL-Ausführung.
    const erwartet = [
      ...Array.from({ length: 57 }, (_, i) => ({ id: `klein:${i}`, companies: { groesse_klasse: "<50" } })),
      ...Array.from({ length: 52 }, (_, i) => ({ id: `mittel:${i}`, companies: { groesse_klasse: "50–249" } })),
      { id: "gross:1", companies: { groesse_klasse: "250–999" } },
      { id: "sehrgross:1", companies: { groesse_klasse: "1.000+" } },
      { id: "unbekannt:1", companies: { groesse_klasse: null } },
    ];
    const aufrufe: URL[] = [];
    const sb = createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
      global: { fetch: async input => {
        const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
        aufrufe.push(url);
        const offset = Number(url.searchParams.get("offset"));
        return new Response(JSON.stringify(erwartet.slice(offset, offset + 50)), {
          headers: { "Content-Type": "application/json", "content-range": `${offset}-${Math.min(offset + 49, erwartet.length - 1)}/${erwartet.length}` },
        });
      } },
    });
    const ids: string[] = [];
    for (const seite of [1, 2, 3]) {
      const r = await stellenAbfrage(sb, { ...leseFilter({ sort: "groesse", liste: mitListe ? ["test-a", "test-b"] : undefined, level: "Senior" }), seite });
      assert.equal(r.error, null);
      assert.equal(r.count, erwartet.length);
      ids.push(...((r.data ?? []) as unknown as { id: string }[]).map(j => j.id));
    }
    assert.deepEqual(ids, erwartet.map(j => j.id));
    assert.deepEqual(aufrufe.map(u => u.searchParams.get("offset")), ["0", "50", "100"]);
    for (const url of aufrufe) {
      assert.equal(url.searchParams.get("order"), mitListe ? "companies->groesse_sort.desc.nullslast,companies->groesse_rang.asc,erstmals_gesehen.desc,id.asc" : "companies(groesse_sort).desc.nullslast,erstmals_gesehen.desc,id.asc");
      // Sortierspalte muss im Embed mitselektiert sein, sonst Fehler 42703 (Live-Bug)
      assert.match(url.searchParams.get("select") ?? "", mitListe ? /companies(?!\()/ : /companies!inner\([^)]*groesse_sort/);
      assert.equal(url.searchParams.get("erfahrungslevel"), "in.(Senior)");
      assert.equal(url.searchParams.get("limit"), "50");
    }
  });
}

function sbMitAufrufen(aufrufe: URL[]) {
  return createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: async (input) => {
      aufrufe.push(new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url));
      return new Response("[]", { headers: { "Content-Type": "application/json" } });
    } },
  });
}

test("sort=passung: View stellen_passung, kleinster Wert zuerst, ohne Ergebnis am Ende, dann neueste", async () => {
  const aufrufe: URL[] = [];
  await stellenAbfrage(sbMitAufrufen(aufrufe), { ...leseFilter({ sort: "passung" }) });
  assert.equal(aufrufe[0].pathname, "/rest/v1/stellen_passung");
  assert.equal(aufrufe[0].searchParams.get("order"), "passung_sortwert.asc.nullslast,erstmals_gesehen.desc,id.asc");
});

test("sort=passung mit Listenfilter: ranking_stellen, gleiche Sortierung", async () => {
  const aufrufe: URL[] = [];
  await stellenAbfrage(sbMitAufrufen(aufrufe), { ...leseFilter({ sort: "passung", liste: "test-a" }) });
  assert.equal(aufrufe[0].pathname, "/rest/v1/rpc/ranking_stellen");
  assert.equal(aufrufe[0].searchParams.get("order"), "passung_sortwert.asc.nullslast,erstmals_gesehen.desc,id.asc");
});

test("andere Sortierungen fassen die View nie an (Gäste dürfen sie nicht lesen)", async () => {
  for (const sort of ["neu", "groesse", "rangliste"]) {
    const aufrufe: URL[] = [];
    await stellenAbfrage(sbMitAufrufen(aufrufe), { ...leseFilter({ sort }) });
    assert.equal(aufrufe[0].pathname, "/rest/v1/jobs", sort);
  }
});

test("dir=auf kehrt die Reihenfolge um; passung bleibt nullslast", async () => {
  const fall: [string, string][] = [
    ["neu", "erstmals_gesehen.asc,id.asc"],
    ["rangliste", "erstmals_gesehen.asc,id.asc"],
    ["passung", "passung_sortwert.desc.nullslast,erstmals_gesehen.desc,id.asc"],
    ["groesse", "companies(groesse_sort).asc.nullslast,erstmals_gesehen.desc,id.asc"],
  ];
  for (const [sort, order] of fall) {
    const aufrufe: URL[] = [];
    await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ sort, dir: "auf" }));
    assert.equal(aufrufe[0].searchParams.get("order"), order, sort);
  }
});

test("dir=auf mit Listenfilter (rpc): gleiche Umkehr, Größe ohne Angabe bleibt am Ende", async () => {
  const fall: [string, string][] = [
    ["neu", "erstmals_gesehen.asc,id.asc"],
    ["passung", "passung_sortwert.desc.nullslast,erstmals_gesehen.desc,id.asc"],
    ["groesse", "companies->groesse_sort.asc.nullslast,companies->groesse_rang.asc,erstmals_gesehen.desc,id.asc"],
  ];
  for (const [sort, order] of fall) {
    const aufrufe: URL[] = [];
    await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ sort, dir: "auf", liste: "test-a" }));
    assert.equal(aufrufe[0].pathname, "/rest/v1/rpc/ranking_stellen", sort);
    assert.equal(aufrufe[0].searchParams.get("order"), order, sort);
    assert.ok((aufrufe[0].searchParams.get("select") ?? "").endsWith(",companies"), sort);
  }
});

test("Größe: Standard ist größte zuerst, dir=auf kleinste zuerst, Unbekannt bleibt in beiden Richtungen am Ende", async () => {
  const fall: [Record<string, unknown>, string, string][] = [
    [{}, "companies(groesse_sort).desc.nullslast,erstmals_gesehen.desc,id.asc", "companies->groesse_sort.desc.nullslast,companies->groesse_rang.asc,erstmals_gesehen.desc,id.asc"],
    [{ dir: "auf" }, "companies(groesse_sort).asc.nullslast,erstmals_gesehen.desc,id.asc", "companies->groesse_sort.asc.nullslast,companies->groesse_rang.asc,erstmals_gesehen.desc,id.asc"],
  ];
  for (const [extra, jobs, rpc] of fall) {
    const aufrufe: URL[] = [];
    await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ sort: "groesse", ...extra }));
    assert.equal(aufrufe[0].searchParams.get("order"), jobs, JSON.stringify(extra));
    await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ sort: "groesse", liste: "test-a", ...extra }));
    assert.equal(aufrufe[1].searchParams.get("order"), rpc, JSON.stringify(extra));
  }
});

test("stellenFilter(sb, f, spalten): dritter Parameter ersetzt die Auswahl; Größe sortiert immer über groesse_sort", async () => {
  const aufrufe: URL[] = [];
  await stellenFilter(sbMitAufrufen(aufrufe), leseFilter({ sort: "groesse" }), { tabelle: "id,companies!inner(aktiv)", rpc: "id" });
  assert.equal(aufrufe[0].searchParams.get("select"), "id,companies!inner(aktiv)");
  await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ sort: "groesse", dir: "auf" }));
  assert.ok((aufrufe[1].searchParams.get("order") ?? "").startsWith("companies(groesse_sort).asc"));
});

test("Ohne sort=groesse steht groesse_sort nie im Select (läuft auch ohne Migration 028)", async () => {
  for (const sort of ["neu", "passung", "rangliste"]) {
    const aufrufe: URL[] = [];
    await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ sort }));
    assert.ok(!(aufrufe[0].searchParams.get("select") ?? "").includes("groesse_sort"), sort);
  }
});

test("Ranking-Pfad: p_volltext=true nur bei Volltextsuche oder Ausschlusswort (Migration 052, Abschnittstext nur bei Suche)", async () => {
  const bodys = async (p: Record<string, unknown>, pendel = false) => {
    const out: Record<string, unknown>[] = [];
    const sb = createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
      auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
      global: { fetch: async (_i, init) => { out.push(JSON.parse(String(init?.body))); return new Response("[]", { headers: { "Content-Type": "application/json" } }); } },
    });
    await stellenAbfrage(sb, leseFilter({ liste: "test-a", ...p }), { angemeldet: true, sperrliste: [], synonyme: [], pendel });
    return out[0];
  };
  assert.equal((await bodys({ q: "SAP", volltext: "1" })).p_volltext, true);
  assert.equal((await bodys({ ohne: "Sales", volltext: "1" })).p_volltext, true);
  assert.ok(!("p_volltext" in await bodys({ volltext: "1" })));
  assert.ok(!("p_volltext" in await bodys({ q: "SAP" })));
  assert.equal((await bodys({ q: "SAP", volltext: "1", pendel_max: "30" }, true)).p_volltext, true);
});

// ---- Phase 5: neue Filter nur für Angemeldete ----
const ANGEMELDET = { angemeldet: true, sperrliste: [] as string[], synonyme: [] as string[][] };
async function hole(p: Record<string, unknown>, mitListe: boolean, opt: Parameters<typeof stellenAbfrage>[2] = ANGEMELDET): Promise<URL> {
  const aufrufe: URL[] = [];
  await stellenAbfrage(sbMitAufrufen(aufrufe), leseFilter({ ...p, liste: mitListe ? "test-a" : undefined }), opt);
  return aufrufe[0];
}
// Tabellenpfad: Firmenbedingungen stehen als companies.or (referencedTable), ohne Spaltenpräfix.
const oders = (u: URL) => [...u.searchParams.getAll("or"), ...u.searchParams.getAll("companies.or")];

// [Adresse, Spalte(n) in der Firmentabelle?, Bedingung mit Null-Zweig, Bedingung bei nur_angabe]
const FAELLE: [string, Record<string, unknown>, string, string][] = [
  ["ma_von", { ma_von: "50" }, "(mitarbeitende_ca.is.null,mitarbeitende_ca.gte.50)", "(mitarbeitende_ca.gte.50)"],
  ["ma_bis", { ma_bis: "1000" }, "(mitarbeitende_ca.is.null,mitarbeitende_ca.lte.1000)", "(mitarbeitende_ca.lte.1000)"],
  ["eigentuemer", { eigentuemer: "familie" }, '(eigentuemer.is.null,eigentuemer.ov.{"familie"})', '(eigentuemer.ov.{"familie"})'],
  ["geschaeft", { geschaeft: ["beratung", "handel"] }, '(geschaeftsmodell.is.null,geschaeftsmodell.in.("beratung","handel"))', '(geschaeftsmodell.in.("beratung","handel"))'],
  ["kunde", { kunde: "Finanzen" }, '(f_kundenbranche.is.null,f_kundenbranche.ov.{"Finanzen"})', '(f_kundenbranche.ov.{"Finanzen"})'],
  ["erf_max", { erf_max: "5" }, "(f_erfahrung.is.null,f_erfahrung.lte.5)", "(f_erfahrung.lte.5)"],
  ["fuehrung mit", { fuehrung: "mit" }, "(f_fuehrung.is.null,f_fuehrung.eq.true)", "(f_fuehrung.eq.true)"],
  ["fuehrung ohne", { fuehrung: "ohne" }, "(f_fuehrung.is.null,f_fuehrung.eq.false)", "(f_fuehrung.eq.false)"],
  ["vertrieb", { vertrieb: ["kein", "etwas"] }, '(f_vertrieb.is.null,f_vertrieb.in.("kein","etwas"))', '(f_vertrieb.in.("kein","etwas"))'],
  ["abschluss", { abschluss: "3" }, "(f_abschluss.is.null,f_abschluss.lte.3)", "(f_abschluss.lte.3)"],
  ["gehalt_min", { gehalt_min: "70000" }, "(f_gehalt_max.is.null,f_gehalt_max.gte.70000)", "(f_gehalt_max.gte.70000)"],
  ["gehalt_min + schaetzung", { gehalt_min: "70000", schaetzung: "1" },
    "(and(f_gehalt_max.is.null,f_schaetz_max.is.null),f_gehalt_max.gte.70000,and(f_gehalt_max.is.null,f_schaetz_max.gte.70000))",
    "(f_gehalt_max.gte.70000,and(f_gehalt_max.is.null,f_schaetz_max.gte.70000))"],
  ["befristet ja", { befristet: "ja" }, "(f_befristet.is.null,f_befristet.eq.true)", "(f_befristet.eq.true)"],
  ["befristet nein", { befristet: "nein" }, "(f_befristet.is.null,f_befristet.eq.false)", "(f_befristet.eq.false)"],
  ["urlaub_min", { urlaub_min: "30" }, "(f_urlaubstage.is.null,f_urlaubstage.gte.30)", "(f_urlaubstage.gte.30)"],
  ["variabel", { variabel: "1" }, "(f_variabel.is.null,f_variabel.eq.true)", "(f_variabel.eq.true)"],
  ["buero_max", { buero_max: "2" }, "(f_buerotage.is.null,f_buerotage.lte.2)", "(f_buerotage.lte.2)"],
  ["remote_gebiet", { remote_gebiet: "eu" }, '(f_remote_gebiet.is.null,f_remote_gebiet.in.("eu"))', '(f_remote_gebiet.in.("eu"))'],
  ["workation", { workation: "1" }, "(f_workation.is.null,f_workation.eq.true)", "(f_workation.eq.true)"],
  ["ohne_ghost", { ohne_ghost: "1" }, "(f_ghost.is.null,f_ghost.eq.{})", "(f_ghost.eq.{})"],
  ["ohne_vermittler", { ohne_vermittler: "1" }, "(f_vermittler.is.null,f_vermittler.eq.false)", "(f_vermittler.eq.false)"],
];

for (const mitListe of [false, true]) {
  test(`${mitListe ? "Ranking" : "Standard"}: jeder neue Filter gilt mit Null-Zweig, bei nur_angabe ohne ihn`, async () => {
    for (const [name, p, mit, ohne] of FAELLE) {
      assert.ok(oders(await hole(p, mitListe)).includes(mit), `${name}: ${mit}`);
      const u = await hole({ ...p, nur_angabe: "1" }, mitListe);
      assert.ok(oders(u).includes(ohne), `${name} nur_angabe: ${ohne}`);
      assert.ok(!oders(u).includes(mit), `${name} nur_angabe ohne Null-Zweig`);
    }
  });
}

test("Firmenfilter: Tabellenpfad über referencedTable companies (Spalten ohne Präfix), Ranglistenpfad top-level", async () => {
  const p = { ma_von: "50", eigentuemer: "familie", geschaeft: "handel", erf_max: "5" };
  const t = await hole(p, false);
  const tc = t.searchParams.getAll("companies.or");
  assert.deepEqual(tc, ["(mitarbeitende_ca.is.null,mitarbeitende_ca.gte.50)", '(eigentuemer.is.null,eigentuemer.ov.{"familie"})', '(geschaeftsmodell.is.null,geschaeftsmodell.in.("handel"))']);
  assert.deepEqual(t.searchParams.getAll("or"), ["(f_erfahrung.is.null,f_erfahrung.lte.5)"]);
  const r = await hole(p, true);
  assert.deepEqual(r.searchParams.getAll("companies.or"), []);
  assert.ok(r.searchParams.getAll("or").includes("(mitarbeitende_ca.is.null,mitarbeitende_ca.gte.50)"));
});

test("Review Focus 2: mit Rangliste gelten dieselben Bedingungen wie ohne (geschnitten mit der Liste)", async () => {
  const p = { ...Object.assign({}, ...FAELLE.map((f) => f[1])), vertrieb: "kein", ohne_firma: "Acme", q: "Data", stadt: ["München"], seit: "7" };
  const ohne = await hole(p, false, { ...ANGEMELDET, sperrliste: ["Boese AG"] });
  const mit = await hole(p, true, { ...ANGEMELDET, sperrliste: ["Boese AG"] });
  assert.deepEqual(oders(mit).sort(), oders(ohne).sort());
  for (const u of [ohne, mit]) {
    assert.equal(u.searchParams.get("dublette_von"), "is.null");
    assert.equal((u.searchParams.get("select") ?? "").split(",").filter((c) => c === "gruppe_staedte").length, 1); // genau einmal im select
    assert.equal(u.searchParams.get("unternehmen"), 'not.in.("Boese AG","Acme")');
    assert.ok(u.searchParams.get("erstmals_gesehen")?.startsWith("gte."));
  }
  assert.equal(mit.pathname, "/rest/v1/rpc/ranking_stellen");
});

test("Review Focus 3: Stadt-Filter prüft staedte oder gruppe_staedte; Remote-Stellen bleiben immer sichtbar (Q872)", async () => {
  for (const mitListe of [false, true]) {
    const erwartet = '(staedte.ov.{"München"},gruppe_staedte.ov.{"München"},remote.eq.true,gruppe_remote.eq.true)';
    assert.ok(oders(await hole({ stadt: ["München"] }, mitListe)).includes(erwartet));
    assert.ok(oders(await hole({ stadt: ["München", "Remote"] }, mitListe)).includes(erwartet));
    const nur = oders(await hole({ stadt: ["Remote"] }, mitListe));
    assert.ok(nur.includes("(remote.eq.true,gruppe_remote.eq.true)"));
  }
});

test("Review Focus 4: Gast bekommt keine neuen Spalten im Select, aber Dubletten-Filter und Gruppen-Städte (Q869)", async () => {
  for (const mitListe of [false, true]) {
    const gast = { angemeldet: false, sperrliste: ["X"], synonyme: [["Data Analyst", "BI Analyst"]] };
    const u = await hole({ ...Object.assign({}, ...FAELLE.map((f) => f[1])), ohne_firma: "Acme", stadt: ["München"], q: "BI Analyst" }, mitListe, gast);
    const roh = decodeURIComponent(u.search);
    assert.ok(!/f_|mitarbeitende_ca|eigentuemer|geschaeftsmodell|not\.in/.test(roh) && !/gruppe_remote|dublette_von/.test(u.searchParams.get("select") ?? ""), roh); // Gast wählt nur gruppe_staedte (weitere Orte auf der Karte, Q972), sonst keine Q130-Spalten
    assert.equal(u.searchParams.get("dublette_von"), "is.null");
    assert.ok(oders(u).includes('(staedte.ov.{"München"},gruppe_staedte.ov.{"München"},remote.eq.true,gruppe_remote.eq.true)')); // Q953: Gast filtert über die Gruppe
    assert.ok(oders(u).includes('(titel.ilike."%BI Analyst%")'));
  }
  const ohneOpt: URL[] = [];
  await stellenAbfrage(sbMitAufrufen(ohneOpt), leseFilter({ gehalt_min: "70000" }));
  assert.ok(!decodeURIComponent(ohneOpt[0].search).includes("f_gehalt"));
});

test("Angemeldet: Select enthält die neuen Spalten, Embed zusätzlich Firmenangaben; Gäste behalten SPALTEN", async () => {
  const t = (await hole({}, false)).searchParams.get("select") ?? "";
  assert.ok(t.includes("f_gehalt_max") && t.includes("dublette_von") && t.includes("gruppe_staedte") && t.includes("f_schaetz_max"));
  assert.match(t, /companies!inner\([^)]*mitarbeitende_ca,eigentuemer,geschaeftsmodell/);
  const r = (await hole({}, true)).searchParams.get("select") ?? "";
  assert.ok(r.includes("f_gehalt_max") && r.endsWith(",companies"));
  assert.equal((await hole({}, false, { ...ANGEMELDET, angemeldet: false })).searchParams.get("select"), SPALTEN);
  const g = (await hole({}, true, { ...ANGEMELDET, angemeldet: false })).searchParams.get("select") ?? "";
  assert.ok(!g.includes("f_") && g.endsWith(",companies"));
});

test("Ohne gesetzte neue Filter fragt ein Angemeldeter nur dublette_von zusätzlich (kein or, keine Sperrliste)", async () => {
  const u = await hole({}, false);
  assert.equal(u.searchParams.get("dublette_von"), "is.null");
  assert.deepEqual(u.searchParams.getAll("or"), []);
  assert.equal(u.searchParams.get("unternehmen"), null);
});

test("Mein Abschluss: ohne Parameter gilt opt.abschluss, abschluss=alle schaltet aus, Parameter hat Vorrang", async () => {
  const opt = { ...ANGEMELDET, abschluss: 2 };
  assert.ok(oders(await hole({}, false, opt)).includes("(f_abschluss.is.null,f_abschluss.lte.2)"));
  assert.deepEqual(oders(await hole({ abschluss: "alle" }, false, opt)), []);
  assert.deepEqual(oders(await hole({ abschluss: "4" }, false, opt)), ["(f_abschluss.is.null,f_abschluss.lte.4)"]);
  assert.deepEqual(oders(await hole({}, false)), []);
});

test("Synonymgruppen: Suche nach \"BI Analyst\" trifft auch \"Data Analyst\" (beide Pfade, mit Volltext auch im Text)", async () => {
  const opt = { ...ANGEMELDET, synonyme: [["Data Analyst", "BI Analyst"], ["Sales", "Vertrieb"]] };
  for (const mitListe of [false, true]) {
    for (const q of ["BI Analyst", "Data Analyst"]) {
      const o = oders(await hole({ q }, mitListe, opt));
      assert.equal(o.length, 1);
      assert.ok(o[0].includes('titel.ilike."%Data Analyst%"') && o[0].includes('titel.ilike."%BI Analyst%"'), o[0]);
      assert.ok(!o[0].includes("Sales"));
    }
    const v = oders(await hole({ q: "BI Analyst", volltext: "1" }, mitListe, opt))[0];
    const f = mitListe ? "text" : "volltext"; // Ranking-Funktionen liefern kein volltext()
    assert.ok(v.endsWith(`",${f}.imatch."(BI Analyst|Data Analyst)")`), v); // ein Prädikat für alle Begriffe (Final-Review I1)
    assert.equal(oders(await hole({ q: "Controller" }, mitListe, opt))[0], '(titel.ilike."%Controller%")');
  }
});

test("Sperrliste und ohne_firma: ein not.in, Kommas und Anführungszeichen im Namen sind maskiert", async () => {
  const u = await hole({ ohne_firma: ['Müller, "Söhne" AG', "SAP"] }, false, { ...ANGEMELDET, sperrliste: ["SAP", "Acme"] });
  assert.equal(u.searchParams.getAll("unternehmen").length, 1);
  assert.equal(u.searchParams.get("unternehmen"), 'not.in.("SAP","Acme","Müller, \\"Söhne\\" AG")');
});

test("Ungültige neue Parameter ergeben keine Bedingung", async () => {
  const p = { gehalt_min: "viel", buero_max: "9", abschluss: "7", fuehrung: "?", vertrieb: "alles", eigentuemer: "mars" };
  for (const mitListe of [false, true]) assert.deepEqual(oders(await hole(p, mitListe)), []);
});

test("ladeLogos: nur die Firmen der Seite (einmalig) werden angefragt, Gäste lösen keine Abfrage aus", async () => {
  const aufrufe: [string, unknown[]][] = [];
  const q: Record<string, unknown> = {};
  for (const m of ["select", "not", "in"]) q[m] = (...a: unknown[]) => { aufrufe.push([m, a]); return q; };
  q.then = (res: (v: unknown) => unknown) => res({ data: [{ name: "A", logo_url: "x" }], error: null });
  const sb = { from: (t: string) => { aufrufe.push(["from", [t]]); return q; } } as never;
  const gast = await ladeLogos(sb, false, ["A"]);
  assert.deepEqual(gast, { data: [], error: null });
  assert.equal(aufrufe.length, 0);
  const r = await ladeLogos(sb, true, ["A", "B", "A"]);
  assert.deepEqual(r.data, [{ name: "A", logo_url: "x" }]);
  assert.deepEqual(aufrufe.find(([m]) => m === "in"), ["in", ["name", ["A", "B"]]]);
});
