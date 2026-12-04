import test from "node:test";
import assert from "node:assert/strict";
import { leseEinstellung, nachfassAuftrag, nachfassErledigtMit } from "../lib/erinnerungen.ts";

test("Einstellung: 7 bis 90 Tage, sonst Fehlermeldung; Häkchen schaltet ab", () => {
  const form = (an: string | null, tage: string) => { const f = new FormData(); if (an) f.set("nachfass_an", an); f.set("nachfass_tage", tage); return f; };
  assert.deepEqual(leseEinstellung(form("on", "6")), { fehler: "Bitte 7 bis 90 Tage." });
  assert.deepEqual(leseEinstellung(form("on", "91")), { fehler: "Bitte 7 bis 90 Tage." });
  assert.deepEqual(leseEinstellung(form("on", "7,5")), { fehler: "Bitte 7 bis 90 Tage." });
  assert.deepEqual(leseEinstellung(form("on", "30")), { nachfass_an: true, nachfass_tage: 30 });
  assert.deepEqual(leseEinstellung(form(null, "90")), { nachfass_an: false, nachfass_tage: 90 });
});

// Attrappe: update(...).eq(...).is(...).select() liefert, was die Datenbank (RLS) zurückgibt.
function attrappe(zeilen: { id: string }[], fehler: unknown = null) {
  const aufrufe: [string, unknown[]][] = [];
  const kette: Record<string, unknown> = {};
  for (const n of ["from", "update", "eq", "is", "select"]) kette[n] = (...a: unknown[]) => { aufrufe.push([n, a]); return kette; };
  kette.then = (res: (v: unknown) => void) => res({ data: fehler ? null : zeilen, error: fehler });
  return { sb: kette as never, aufrufe };
}

test("Nachfassen erledigt: setzt heute; fremde Bewerbung (RLS liefert nichts) ändert nichts", async () => {
  const eigen = attrappe([{ id: "a1" }]);
  assert.deepEqual(await nachfassErledigtMit(eigen.sb, "a1", "2026-12-04"), { ok: true });
  assert.ok(eigen.aufrufe.some(([n, a]) => n === "update" && (a[0] as Record<string, string>).nachfass_erledigt_am === "2026-12-04"));
  assert.ok(eigen.aufrufe.some(([n, a]) => n === "eq" && a[0] === "id" && a[1] === "a1"));
  assert.ok(eigen.aufrufe.some(([n, a]) => n === "eq" && a[0] === "status" && a[1] === "beworben"));
  const fremd = attrappe([]);
  assert.ok("fehler" in await nachfassErledigtMit(fremd.sb, "fremd", "2026-12-04"));
  assert.ok("fehler" in await nachfassErledigtMit(attrappe([], { code: "x" }).sb, "a1", "2026-12-04"));
  assert.ok("fehler" in await nachfassErledigtMit(attrappe([]).sb, "", "2026-12-04"));
});

test("Mail mit Claude: Auftrag enthält Firma, Stelle, Datum und Anrede-Zeile, erfindet nichts", () => {
  const url = nachfassAuftrag({ firma: "Prüffirma", stelle: "Datenanalyse", beworben_seit: "2026-11-04", kontakt: { name: "Erika Muster", anrede: "frau" } });
  assert.ok(url.startsWith("https://claude.ai/new?q="));
  const text = decodeURIComponent(url.slice("https://claude.ai/new?q=".length));
  for (const teil of ["Prüffirma", "Datenanalyse", "04.11.2026", "Sehr geehrte Frau Muster", "erfinde nichts"]) assert.ok(text.includes(teil), teil);
  const ohne = decodeURIComponent(nachfassAuftrag({ firma: "X", stelle: "", beworben_seit: null, kontakt: null }).split("q=")[1]);
  assert.ok(ohne.includes("Sehr geehrte Damen und Herren"));
});
