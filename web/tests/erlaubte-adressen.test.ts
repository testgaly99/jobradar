import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { NICHT_FREIGESCHALTET, fehlerText, nichtFreigeschaltet } from "../lib/fehler.ts";
import { adressZeilen, adressePruefen } from "../lib/nutzerliste.ts";

const lies = (p: string) => readFileSync(new URL(p, import.meta.url), "utf8");

test("fehlerText erkennt die Hook-Ablehnung unabhängig vom Code", () => {
  assert.equal(NICHT_FREIGESCHALTET, "Diese Adresse ist nicht freigeschaltet. Bitte frag den Betreiber.");
  assert.equal(fehlerText({ message: "Diese Adresse ist nicht freigeschaltet." }), NICHT_FREIGESCHALTET);
  assert.equal(fehlerText({ code: "validation_failed", message: "Diese Adresse ist nicht freigeschaltet." }), NICHT_FREIGESCHALTET);
  assert.equal(fehlerText({ code: "invalid_credentials" }), "E-Mail oder Passwort stimmt nicht.");
});
test("nichtFreigeschaltet: festes Kennzeichen oder eigene Hook-Meldung, sonst nein", () => {
  const p = (s: string) => nichtFreigeschaltet(new URLSearchParams(s));
  assert.equal(p("fehler=nicht_freigeschaltet"), true);
  assert.equal(p("error=access_denied&error_description=Diese+Adresse+ist+nicht+freigeschaltet."), true);
  assert.equal(p("error=server_error&error_description=Database+error+saving+new+user"), false);
  assert.equal(p("fehler=anderes"), false);
  assert.equal(p(""), false);
});
test("Callback: nur festes Kennzeichen, kein Fehlertext weitergereicht", () => {
  const r = lies("../app/auth/callback/route.ts");
  assert.match(r, /nichtFreigeschaltet\(searchParams\)/);
  assert.match(r, /\/login\?fehler=nicht_freigeschaltet/);
  assert.doesNotMatch(r, /get\("error/);
});
test("Login: Registrieren nur bei registrierung_offen, Meldung aus ? und #, signUp bleibt", () => {
  const l = lies("../app/login/page.tsx");
  assert.match(l, /rpc\("registrierung_offen"\)/);
  assert.match(l, /data === true/);
  assert.match(l, /\{offen && <button[^>]*onClick=\{\(\) => wechsle\("registrieren"\)\}>Registrieren<\/button>\}/);
  assert.match(l, /location\.hash\.slice\(1\)/);
  assert.match(l, /auth\.signUp\(/);
});
test("adressePruefen normalisiert und prüft das Format", () => {
  assert.equal(adressePruefen("  Freund@Example.COM "), "freund@example.com");
  for (const x of ["", "freund", "freund@", "@example.com", "a b@example.com", "freund@example", `${"x".repeat(250)}@example.com`])
    assert.equal(adressePruefen(x), null);
});
test("adressZeilen: sortiert, Berliner Datum, Status unabhängig von Groß/Klein", () => {
  const z = adressZeilen(
    [{ email: "b@example.com", erlaubt_am: "2026-12-06T10:00:00Z" }, { email: "a@example.com", erlaubt_am: "2026-12-05T23:30:00Z" }],
    [{ id: "1", email: "A@Example.com", created_at: "2026-12-06T08:00:00Z" }],
  );
  assert.deepEqual(z.map((r) => r.email), ["a@example.com", "b@example.com"]);
  assert.equal(z[0].erlaubtAm, "06.12.2026");
  assert.equal(z[0].status, "angemeldet am 06.12.2026");
  assert.equal(z[1].status, "noch nicht angemeldet");
});
test("Admin-Actions: Admin zuerst, Prüfung, keine Adresse in Logs oder URLs", () => {
  const a = lies("../app/admin/nutzer/actions.ts");
  for (const f of ["adresseErlauben", "adresseEntfernen"]) {
    const teil = a.split(`export async function ${f}`)[1].split("export async function")[0];
    assert.match(teil, /if \(!n\?\.admin\) notFound\(\);/);
    assert.ok(teil.indexOf("aktuellerNutzer()") < teil.indexOf("createAdminClient()"));
    assert.match(teil, /adressePruefen\(/);
    assert.doesNotMatch(teil, /console\.\w+\([^)]*email/);
    assert.doesNotMatch(teil, /zurueck\(`/);
  }
  assert.match(a, /"23505"/);
});
test("Admin-Seite: Abschnitt, Hinweise, Statuszeile", () => {
  const p = lies("../app/admin/nutzer/page.tsx");
  for (const t of ["Erlaubte Adressen – wer sich neu anmelden darf", "E-Mail-Adresse des Google-Kontos", "sperrt nur künftige Neuanmeldungen", "Neuanmeldung: nur erlaubte Adressen", "Neuanmeldung: offen für alle"])
    assert.ok(p.includes(t), t);
  assert.match(p, /rpc\("registrierung_offen"\)/);
  assert.match(p, /from\("erlaubte_adressen"\)/);
});
