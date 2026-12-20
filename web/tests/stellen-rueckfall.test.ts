import { test } from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { leseFilter } from "../lib/filter.ts";
import { stellenAbfrage } from "../lib/stellen.ts";
import { stellenMitRueckfall, ZEIT_FEHLER } from "../lib/stellen-rueckfall.ts";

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

test("Fehler 57014: genau eine Wiederholung, Sortierung neu, count planned, Hinweis gesetzt", async () => {
  const { sb, aufrufe } = attrappe([ZEIT_FEHLER, null]);
  const fil = f("groesse");
  const r = await stellenMitRueckfall(sb, fil, undefined, await erste(sb, fil));
  assert.equal(r.rueckfall, true);
  assert.equal(r.ergebnis.error, null);
  assert.equal(aufrufe.length, 2);
  assert.equal(aufrufe[0].prefer?.includes("count=estimated"), true);
  assert.equal(aufrufe[1].prefer, "count=planned");
  assert.equal(aufrufe[1].url.searchParams.get("order"), "erstmals_gesehen.desc,id.asc");
});

test("Auch die Wiederholung scheitert: kein zweiter Versuch, Fehler bleibt sichtbar", async () => {
  const { sb, aufrufe } = attrappe([ZEIT_FEHLER, ZEIT_FEHLER]);
  const fil = f("neu");
  const r = await stellenMitRueckfall(sb, fil, undefined, await erste(sb, fil));
  assert.equal(r.rueckfall, true);
  assert.equal(r.ergebnis.error?.code, ZEIT_FEHLER);
  assert.equal(aufrufe.length, 2);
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
