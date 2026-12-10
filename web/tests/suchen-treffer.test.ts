import { test } from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { leseFilter } from "../lib/filter.ts";
import { ladeAbfrageOpt, stellenFilter } from "../lib/stellen.ts";
import { rankingFilter } from "../lib/rankings.ts";
import { deutschWirksam } from "../lib/sprachniveau.ts";
import { sucheFilter, type Konto } from "../lib/suchen-treffer.ts";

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
