import { test } from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { leseFilter, seitenBereich } from "../lib/filter.ts";
import { stellenAbfrage } from "../lib/stellen.ts";
import { stellenMitRueckfall, trefferOhneFilter, ZEIT_FEHLER } from "../lib/stellen-rueckfall.ts";

// Attrappe: zeichnet jede Abfrage auf (URL + Prefer-Kopf); antwortet der Reihe nach mit den vorgegebenen Fehlercodes (null = Erfolg).
function attrappe(codes: (string | null)[]) {
  const aufrufe: { url: URL; prefer: string | null }[] = [];
  const sb = createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: async (input, init) => {
      const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
      aufrufe.push({ url, prefer: new Headers(init?.headers).get("Prefer") });
      const code = codes[aufrufe.length - 1] ?? null;
      return code
        ? new Response(JSON.stringify({ code, message: "x" }), { status: 500, headers: { "Content-Type": "application/json" } })
        : new Response("[]", { headers: { "Content-Type": "application/json", "Content-Range": "*/0" } });
    } },
  });
  return { sb, aufrufe };
}
const f = (sort: string) => leseFilter({ sort, q: "Data" });
const erste = (sb: ReturnType<typeof attrappe>["sb"], fil = f("groesse")) => stellenAbfrage(sb, fil);

test("Fehler 57014: genau eine Wiederholung, Sortierung neu, Seite ohne Zählung, Schätzung als Kopf-Abfrage, Hinweis gesetzt", async () => {
  const { sb, aufrufe } = attrappe([ZEIT_FEHLER, null, null]);
  const fil = leseFilter({ sort: "groesse", q: "Data", seite: "2" });
  const r = await stellenMitRueckfall(sb, fil, undefined, await erste(sb, fil));
  assert.equal(r.rueckfall, true);
  assert.equal(r.ergebnis.error, null);
  assert.equal(r.ergebnis.count, 0); // aus der Kopf-Abfrage (Content-Range */0)
  assert.equal(aufrufe.length, 3);
  assert.equal(aufrufe[0].prefer?.includes("count=exact"), true);
  // P172: count=planned an der Seitenabfrage gab ab Seite 2 ein 416 (Schätzung < Offset) und „Keine Stellen“.
  assert.ok(!aufrufe[1].prefer?.includes("count="));
  assert.equal(aufrufe[1].url.searchParams.get("order"), "erstmals_gesehen.desc,id.asc");
  assert.equal(aufrufe[1].url.searchParams.get("offset"), String(seitenBereich(2).von));
  assert.equal(aufrufe[2].prefer?.includes("count=planned"), true);
  assert.equal(aufrufe[2].url.searchParams.get("limit"), "0");
  assert.equal(aufrufe[2].url.searchParams.get("offset"), null);
});

test("Auch die Wiederholung scheitert: kein zweiter Versuch, Fehler bleibt sichtbar", async () => {
  const { sb, aufrufe } = attrappe([ZEIT_FEHLER, ZEIT_FEHLER]);
  const fil = f("neu");
  const r = await stellenMitRueckfall(sb, fil, undefined, await erste(sb, fil));
  assert.equal(r.rueckfall, true);
  assert.equal(r.ergebnis.error?.code, ZEIT_FEHLER);
  assert.equal(aufrufe.length, 3); // Seite und Schätzung laufen parallel
});

test("Anderer Fehler: kein Rückfall, keine Wiederholung", async () => {
  const { sb, aufrufe } = attrappe(["42703"]);
  const fil = f("groesse");
  const r = await stellenMitRueckfall(sb, fil, undefined, await erste(sb, fil));
  assert.equal(r.rueckfall, false);
  assert.equal(r.ergebnis.error?.code, "42703");
  assert.equal(aufrufe.length, 1);
});

test("Kein Fehler: kein Rückfall, keine Wiederholung", async () => {
  const { sb, aufrufe } = attrappe([null]);
  const fil = f("groesse");
  const r = await stellenMitRueckfall(sb, fil, undefined, await erste(sb, fil));
  assert.equal(r.rueckfall, false);
  assert.equal(aufrufe.length, 1);
});

// Live 22.12.: Rückfall zeigte angemeldet 1.254 statt ~22.400 (Planer-Schätzung). Ohne wirksamen Filter zählen die Firmen-Facetten exakt.
const firma = { A: 3, B: 4 };
const leer = () => leseFilter({});

test("Rückfall ohne Filter: Trefferzahl exakt aus den Firmen-Facetten; Seite, Sortierung, Richtung sind kein Filter", () => {
  assert.equal(trefferOhneFilter(leer(), undefined, firma), 7);
  assert.equal(trefferOhneFilter(leseFilter({ seite: "3", sort: "passung", dir: "auf", rl: "x" }), undefined, firma), 7);
  assert.equal(trefferOhneFilter({ ...leer(), deutsch: "alle" }, undefined, firma), 7); // "alle" = gespeicherte Stufe aus
});

test("Rückfall mit wirksamem Filter oder ohne Facetten: keine Facetten-Zahl, Schätzung bleibt", () => {
  for (const p of [{ q: "Data" }, { stadt: "München" }, { firma: "A" }, { liste: "1" }, { seit: "7" }, { ohne: "Praktikum" }, { gehalt_min: "60000" }, { pendel_max: "30" }, { pendel_bekannt: "1" }, { ohne_firma: "A" }])
    assert.equal(trefferOhneFilter(leseFilter(p), undefined, firma), null, JSON.stringify(p));
  assert.equal(trefferOhneFilter({ ...leer(), deutsch: "B2" }, undefined, firma), null);
  assert.equal(trefferOhneFilter(leer(), undefined, undefined), null);
  assert.equal(trefferOhneFilter(leer(), undefined, {}), null);
});

test("Gespeicherter Abschluss wirkt als Filter, abschluss=alle schaltet ihn ab; Sperrliste ziehen die Facetten selbst ab", () => {
  const opt = { angemeldet: true, sperrliste: ["A"], synonyme: [], abschluss: 3 };
  assert.equal(trefferOhneFilter(leer(), opt, firma), null);
  assert.equal(trefferOhneFilter(leseFilter({ abschluss: "alle" }), opt, firma), 7);
  assert.equal(trefferOhneFilter(leseFilter({ abschluss: "2" }), { ...opt, abschluss: null }, firma), null);
  assert.equal(trefferOhneFilter(leer(), { ...opt, abschluss: null }, firma), 7);
});
