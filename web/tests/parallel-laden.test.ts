import test from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { ladeRankingKategorien } from "../lib/rankings.ts";
import { ladePendelzeiten } from "../lib/pendel-daten.ts";

// Attrappe mit Zähler: wie viele Anfragen liefen gleichzeitig? (Antwort kommt erst nach einem Takt.)
function db(antwort: (url: URL, body: unknown) => Response) {
  const stand = { offen: 0, maximal: 0, aufrufe: 0 };
  const sb = createClient("https://datenbank.example.invalid", "test-ohne-zugangsdaten", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: (async (input: string | URL | Request, init?: RequestInit) => {
      const url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
      stand.aufrufe++; stand.offen++; stand.maximal = Math.max(stand.maximal, stand.offen);
      await new Promise((r) => setTimeout(r, 10));
      stand.offen--;
      return antwort(url, init?.body ? JSON.parse(String(init.body)) : null);
    }) as typeof fetch },
  });
  return { sb, stand };
}
const json = (v: unknown, status = 200) => new Response(JSON.stringify(v), { status, headers: { "Content-Type": "application/json" } });
const ids = Array.from({ length: 90 }, (_, i) => "a:" + i); // 3 Portionen à 40/40/10

test("Pendelzeiten: Portionen laufen gleichzeitig, Ergebnis vollständig", async () => {
  const { sb, stand } = db((url) => {
    const gefragt = (url.searchParams.get("job_id") ?? "").replace(/^in\.\(|\)$/g, "").replace(/"/g, "").split(",");
    return json(gefragt.map((job_id) => ({ job_id, minuten: 20, umstiege: 0, ungefaehr: false, stadt: null })));
  });
  const z = await ladePendelzeiten(sb, ids);
  assert.equal(z.size, 90);
  assert.equal(stand.aufrufe, 3);
  assert.equal(stand.maximal, 3);
});

test("Pendelzeiten: Fehler in einer Portion ergibt wie bisher eine leere Karte", async () => {
  let n = 0;
  const { sb } = db(() => (++n === 2 ? json({ code: "XX000", message: "x" }, 500) : json([{ job_id: "a:1", minuten: 5 }])));
  assert.equal((await ladePendelzeiten(sb, ids)).size, 0);
});

test("Ranglisten-Kategorien: Portionen gleichzeitig, Reihenfolge der Portionen bleibt", async () => {
  const firmen = Array.from({ length: 90 }, (_, i) => "F" + i);
  const { sb, stand } = db((_u, body) => {
    const erste = (body as { p_firmen: string[] }).p_firmen[0];
    return json([{ unternehmen: erste, kategorie: "Innovation" }, { unternehmen: "Fremd", kategorie: "Innovation" }, { unternehmen: erste, kategorie: "Unbekannt" }]);
  });
  const r = await ladeRankingKategorien(sb, true, firmen);
  assert.equal(r.fehler, null);
  assert.deepEqual(r.kategorien.map((k) => k.unternehmen), ["F0", "F40", "F80"]);
  assert.equal(stand.aufrufe, 3);
  assert.equal(stand.maximal, 3);
});

test("Ranglisten-Kategorien: Fehler einer Portion ergibt leere Liste mit Meldung, fehlende RPC ohne Meldung", async () => {
  const f = ["A", ...Array.from({ length: 50 }, (_, i) => "F" + i)];
  let n = 0;
  const kaputt = db(() => (++n === 2 ? json({ code: "XX000", message: "x" }, 500) : json([])));
  assert.deepEqual(await ladeRankingKategorien(kaputt.sb, true, f), { kategorien: [], fehler: "Ranglisten-Kategorien konnten nicht geladen werden." });
  const fehlt = db(() => json({ code: "PGRST202", message: "x" }, 404));
  assert.deepEqual(await ladeRankingKategorien(fehlt.sb, true, f), { kategorien: [], fehler: null });
});
