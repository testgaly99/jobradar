import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { MELDUNGEN, fehlerAdresse, fehlerCode, meldungAusAdresse } from "../lib/fehler-meldung.ts";
import { OFFLINE_GESPERRT } from "../lib/offline.ts";
import { OHNE_PENDEL, pendelStartSpeichernMit } from "../lib/pendel-daten.ts";
import { NICHT_LESBAR } from "../lib/zusatzfirma.ts";
import { entfernenErlaubt, selbstLoeschenErlaubt } from "../lib/nutzerliste.ts";
import { fehlerText } from "../lib/fehler.ts";

test("?fehler=beliebig ergibt keine Meldung, bekannter Code den festen Text", () => {
  for (const v of ["beliebig", "Ihr Konto wurde gesperrt", "", "constructor", "__proto__", undefined, ["speichern"]]) assert.equal(meldungAusAdresse(v), null);
  assert.equal(meldungAusAdresse("speichern"), "Speichern fehlgeschlagen. Bitte später erneut versuchen.");
});

test("Text → Code → Text bleibt wortgleich; unbekannter Text wird zu „allgemein“; basis mit ? bekommt &", () => {
  for (const [c, t] of Object.entries(MELDUNGEN)) assert.equal(meldungAusAdresse(fehlerCode(t)), t, c);
  assert.equal(new Set(Object.values(MELDUNGEN)).size, Object.keys(MELDUNGEN).length);
  assert.equal(fehlerAdresse("/konto", "Irgendein fremder Text"), "/konto?fehler=allgemein");
  assert.equal(fehlerAdresse("/stellen?q=a", MELDUNGEN.speichern), "/stellen?q=a&fehler=speichern");
});

test("Texte aus den Quellen sind eingetragen (keine stille Umwandlung zu „allgemein“)", async () => {
  const bekannt = (t: string | null) => { assert.ok(t); assert.notEqual(fehlerCode(t), "allgemein", t); };
  for (const t of [OFFLINE_GESPERRT, OHNE_PENDEL, NICHT_LESBAR]) bekannt(t);
  assert.equal(fehlerText({}), MELDUNGEN.allgemein);
  bekannt(selbstLoeschenErlaubt({ istAdmin: true, adminEnv: "a@b.de" }));
  bekannt(selbstLoeschenErlaubt({ istAdmin: false }));
  bekannt(entfernenErlaubt({ zielId: "1", eigeneId: "1", zielEmail: "x@y.de", adminEnv: "a@b.de" }));
  bekannt(entfernenErlaubt({ zielId: "1", eigeneId: "2" }));
  bekannt(await pendelStartSpeichernMit(null as never, "", "0"));
  bekannt(await pendelStartSpeichernMit(null as never, null, "99"));
});

test("Keine Aktion schreibt Fließtext in ?fehler= (nur Codes über fehlerAdresse)", () => {
  for (const d of ["app/stellen/actions.ts", "app/stellen/pendel-actions.ts", "app/konto/actions.ts", "app/konto/pendel-actions.ts", "app/admin/nutzer/actions.ts"])
    assert.doesNotMatch(readFileSync(new URL("../" + d, import.meta.url), "utf8").split(/\r?\n/).filter((z) => !z.includes("/bewerbung/")).join("\n"), /fehler=\$\{|fehler='\s*\+|fehler=' *\+|\?fehler=['"`]\s*\+/, d);
});

test("Seiten zeigen ?fehler= nur über meldungAusAdresse", () => {
  for (const d of ["app/stellen/page.tsx", "app/konto/page.tsx", "app/stellen/[id]/page.tsx", "app/admin/nutzer/page.tsx"])
    assert.match(readFileSync(new URL("../" + d, import.meta.url), "utf8"), /meldungAusAdresse\(/, d);
});
