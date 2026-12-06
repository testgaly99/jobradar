import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { NICHT_FREIGESCHALTET, fehlerText, nichtFreigeschaltet } from "../lib/fehler.ts";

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
