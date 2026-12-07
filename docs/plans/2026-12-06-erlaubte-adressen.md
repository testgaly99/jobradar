# Liste erlaubter Adressen – Implementierungsplan

> **Für ausführende Agenten:** PFLICHT-SKILL: `superpowers:subagent-driven-development` (empfohlen) oder `superpowers:executing-plans`, Task für Task. Schritte mit Checkbox (`- [ ]`).
>
> **Status: Entwurf zur Freigabe (06.12.2026 ~22:00 Berlin, Claude). Kein Code vor der Freigabe.**

**Goal:** Neue Konten entstehen nur noch für Google-Anmeldungen, deren Adresse der Admin auf `/admin/nutzer` erlaubt hat; später öffnet ein einziger Wert die Anmeldung für alle.

**Architecture:** Migration 039 legt die Tabelle `erlaubte_adressen`, den Schalter `registrierung` und die Postgres-Funktion `hook_vor_neuem_konto` an, die Supabase als Hook „Before User Created“ vor jedem neuen Konto aufruft (im Zweifel: ablehnen). Die Website pflegt die Liste über den Service-Schlüssel, zeigt „Registrieren“ nur bei offener Anmeldung und übersetzt die Ablehnung in eine deutsche Meldung. Konto löschen entfernt auch den Listeneintrag.

**Tech Stack:** Supabase (Postgres, Auth-Hook), Next.js 16 (Server-Actions, Client-Komponente `/login`), `node --test`, pytest, lokales Wegwerf-PostgreSQL 16.2 (pgserver).

**Spec:** `docs/superpowers/specs/2026-12-06-erlaubte-adressen-design.md` (freigegeben Q616). Beide Dateien zusammen lesen.

**Abweichung vom Design (bei der Freigabe genannt):** Das Design sah vor, dass `/` ein `#`-Fehlerkennzeichen an `/login` weiterleitet. `/` ist aber ein Server-Redirect nach `/stellen` (`web/app/page.tsx`) und kann den `#`-Teil nie sehen. Da `redirectTo` = `/auth/callback` schon heute erlaubt ist (Google-Anmeldung funktioniert), landet die Ablehnung dort. **Keine eigene Behandlung auf `/`;** die Live-Probe P2 bestätigt den Weg. Falls Supabase doch auf die Site-URL ausweicht, sieht der Abgewiesene ohne Meldung die Stellenliste (kein Sicherheitsproblem, nur fehlender Hinweis) → dann Nachbesserung als eigener Punkt.

## Global Constraints

- Arbeitsort: Worktree `W="/c/Users/markg/Documents/Claude Projekte/Jobsuche Website/jobradar-entwurf/.pruefung/wt-adressen"`, Zweig `erlaubte-adressen`. **Nie `cd` in den Worktree**; immer `git -C "$W"` und absolute Pfade. Python: `PY="/c/Users/markg/AppData/Local/Programs/Python/Python312/python.exe"`.
- Kostenlos: kein neues Paket, kein neuer Dienst, kein Mailversand.
- Migration heißt `supabase/migrations/039_erlaubte_adressen.sql`, idempotent (zweimal hintereinander fehlerfrei). Live einspielen nur der Nutzer, nach Klick-OK.
- Ablehnungstext des Hooks exakt: `Diese Adresse ist nicht freigeschaltet.` — Meldung auf `/login` exakt: `Diese Adresse ist nicht freigeschaltet. Bitte frag den Betreiber.`
- Name in Code und Oberfläche: „Erlaubte Adressen“ / `erlaubte_adressen`, nie „Whitelist“ (das ist die Firmen-Whitelist).
- Fail closed: Fehler, fehlende Migration, fehlende Zeile, unbekannter Anbieter → ablehnen bzw. „Registrieren“ verborgen.
- Keine echten Adressen in Code, Tests, Commits, Logs, URLs, Fehlermeldungen. Testadressen nur `@example.com`.
- Ergänzungen in Datenschutz, README und Doku als **eigene Absätze** (Codex hat dieselben Dateien auf `entwurf-ui` geändert; Konflikte beim Zusammenführen klein halten).
- Kein Live-Zugriff (Supabase, Google, Workflows). `.env*` nie öffnen. Python-Tests nur über den Offline-Schutz `-B -m pruefe_offline` (sperrt Netz/Prozesse, lässt die Live-Tests `test_rls.py`/`test_konto_loeschen.py` aus), nie nacktes `pytest` (Prüfvermerk 06.12.).
- **Node.js fehlt lokal (STATUS P69):** `node --test`, `tsc` und `node werkzeuge/modern_web_guidance.mjs` laufen lokal nicht. Website-Tests werden geschrieben, aber erst in CI nach dem Push ausgeführt; jede Task nennt das als „lokal nicht geprüft“. Ist Node bis zum Bau neu installiert, lokal mit `npm --prefix "$W/web" test` ausführen.
- Commits: kleine deutsche Nachricht, Schluss `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Kein Push ohne Klick-OK.

## Review Focus

1. **Hook sieht die Liste unter der echten Supabase-Rolle nicht** (RLS ohne Policy für `supabase_auth_admin`) → jede Neuanmeldung, auch gelisteter Freunde, wird abgelehnt. Erwartet: gelistete Google-Adresse kommt durch. → Task 1: SQL-Probe läuft als `supabase_auth_admin` ohne `bypassrls`, plus Gegenprobe ohne Policy muss rot werden.
2. **Supabase-Standardrechte für neue Tabellen** (`anon`/`authenticated` bekommen per Default-Privileges alles) → Gäste lesen die Adressliste über die öffentliche API. Erwartet: Zugriff verweigert. → Task 1: `revoke` im Offline-Vertrag, Zugriffsversuch als `anon`/`authenticated` in der SQL-Probe, Gerüst bildet die Default-Privileges nach.
3. **Adresse landet in Log oder URL** (`console.error(email)`, `?fehler=` mit Template-String). Erwartet: nur feste Texte und Fehlercodes. → Task 3: Quelltext-Vertrag.
4. **Konto löschen, bevor 039 live ist** (Tabelle fehlt, PostgREST `PGRST205`/`42P01`) → Löschen schlägt fehl, obwohl nichts zu entfernen ist. Erwartet: Konto wird gelöscht. → Task 4: Test mit beiden Codes.
5. **Schreibweise** („ Freund@Example.COM “ im Formular, Google meldet `freund@example.com`) → Freund wird abgewiesen. Erwartet: Vergleich in Kleinbuchstaben ohne Leerzeichen. → Task 1 (Hook mit gemischter Schreibweise) und Task 3 (`adressePruefen`).

---

### Task 1: Datenbank – Migration 039 mit Offline-Vertrag und lokaler SQL-Probe

**Files:**
- Create: `supabase/migrations/039_erlaubte_adressen.sql`
- Create: `tests/test_migration_039.py` (Muster `tests/test_migration_033.py`)
- Create: `tests/sql/erlaubte_adressen.sql` (Muster Kopf von `tests/sql/sicherheitsgrenzen.sql`)
- Modify: `tests/sql/README.md` (neuer Abschnitt ganz oben)
- Create (nicht committet, `.pruefung/` ist ignoriert): `jobradar-entwurf/.pruefung/adressen_pg_review.py` (Vorlage `.pruefung/security_pg_review.py`)

**Interfaces:**
- Produces: Tabelle `public.erlaubte_adressen(email text primary key check (email = lower(btrim(email)) and email like '%_@_%'), erlaubt_am timestamptz not null default now())`; Tabelle `public.registrierung(id boolean primary key default true check (id), offen boolean not null default false)` mit genau einer Zeile; `public.registrierung_offen() returns boolean` (`select coalesce((select offen from public.registrierung), false)`, für `anon`, `authenticated` ausführbar); `public.hook_vor_neuem_konto(event jsonb) returns jsonb` (nur `supabase_auth_admin`). `service_role` darf `erlaubte_adressen` lesen, einfügen, löschen.

- [ ] **Step 1: Offline-Vertrag schreiben** (`tests/test_migration_039.py`; `SQL` = Dateitext, `CODE` = ohne `--`-Kommentare, kleingeschrieben, wie in 033)

```python
def test_rls_und_rechte():
    for t in ('erlaubte_adressen', 'registrierung'):
        assert f'alter table public.{t} enable row level security' in CODE
        assert re.search(rf'create policy \w+ on public\.{t} for select to supabase_auth_admin using \(true\)', CODE)
    assert 'revoke all on public.erlaubte_adressen, public.registrierung from public, anon, authenticated' in CODE
    assert 'grant select on public.erlaubte_adressen, public.registrierung to supabase_auth_admin' in CODE
    assert 'grant usage on schema public to supabase_auth_admin' in CODE
    assert 'revoke execute on function public.hook_vor_neuem_konto(jsonb) from authenticated, anon, public' in CODE
    assert 'grant execute on function public.hook_vor_neuem_konto(jsonb) to supabase_auth_admin' in CODE

def test_hook_prueft_google_und_liste_ohne_security_definer():
    hook = CODE.split('function public.hook_vor_neuem_konto', 1)[1].split('$$;', 1)[0]
    assert 'security definer' not in hook and 'exception' not in hook  # H3; fängt keine Fehler ab
    assert "->>'provider' = 'google'" in hook and "lower(btrim(event->'user'->>'email'))" in hook
    assert "'http_code', 403" in hook
    assert "'Diese Adresse ist nicht freigeschaltet.'" in SQL

def test_registrierung_startet_geschlossen_und_ist_abfragbar():
    assert 'offen boolean not null default false' in CODE
    kopf = CODE.split('function public.registrierung_offen()', 1)[1][:300]
    assert 'security definer' in kopf and "set search_path = ''" in kopf
    assert 'grant execute on function public.registrierung_offen() to anon, authenticated' in CODE
    assert "check (email = lower(btrim(email)) and email like '%_@_%')" in CODE
```

- [ ] **Step 2: Ausführen, muss scheitern**
Run: `PYTHONPATH="$W" "$PY" -B -m pruefe_offline "$W/tests/test_migration_039.py"`
Expected: FAIL (`FileNotFoundError` für 039).

- [ ] **Step 3: Migration schreiben.** Idempotent wie 034 (`create table if not exists`, `drop policy if exists` + `create policy`, `create or replace function`, `insert into public.registrierung default values on conflict do nothing`). Rechte genau wie im Vertrag; dazu `revoke all … from service_role` und `grant select, insert, delete on public.erlaubte_adressen to service_role`, `grant select on public.registrierung to service_role`. Kommentar am Hook: „Rückgängig: Hook im Dashboard ausschalten.“ Den Hook-Körper sicherheitsrelevant genau so:

```sql
create or replace function public.hook_vor_neuem_konto(event jsonb) returns jsonb
language plpgsql stable set search_path = '' as $$
begin
  if (select offen from public.registrierung) then return '{}'::jsonb; end if;  -- keine Zeile/unsichtbar = null = geschlossen
  if event->'user'->'app_metadata'->>'provider' = 'google'
     and exists (select 1 from public.erlaubte_adressen where email = lower(btrim(event->'user'->>'email'))) then
    return '{}'::jsonb;
  end if;
  return jsonb_build_object('error', jsonb_build_object('http_code', 403, 'message', 'Diese Adresse ist nicht freigeschaltet.'));
end $$;
```

- [ ] **Step 4: Offline-Vertrag grün.** Gleicher Befehl wie Step 2. Expected: `3 passed`.

- [ ] **Step 5: SQL-Probe schreiben** (`tests/sql/erlaubte_adressen.sql`, Kennung `adressen`, alles in `begin; … rollback;`, Kopf-Prüfung wie `sicherheitsgrenzen.sql` mit `'adressen'`). Prüfungen, jede als `do $$ … raise exception '<Grund>' … $$`:
  - Als Besitzer: `insert … values ('freund@example.com')`; `insert … values ('Gross@Example.com')` scheitert mit `check_violation`; zweite Zeile in `registrierung` scheitert.
  - `set local role supabase_auth_admin;` dann `hook(...)` mit `nein := '{"error":{"http_code":403,"message":"Diese Adresse ist nicht freigeschaltet."}}'::jsonb`:
    - `{"user":{"email":" Freund@Example.com","app_metadata":{"provider":"google"}}}` = `'{}'`
    - `{"user":{"email":"fremd@example.com","app_metadata":{"provider":"google"}}}` = `nein`
    - `{"user":{"email":"freund@example.com","app_metadata":{"provider":"email"}}}` = `nein`
    - `{"user":{"app_metadata":{"provider":"google"}}}` = `nein`
    - `{"user":{"email":"freund@example.com"}}` = `nein`
  - `reset role; update public.registrierung set offen = true;` dann als `supabase_auth_admin`: E-Mail-Anbieter + ungelistet = `'{}'`.
  - Als `anon` und als `authenticated`: `select` auf beide Tabellen und `hook_vor_neuem_konto('{}')` werfen `insufficient_privilege` (Muster mit `errcode='P0002'` aus `sicherheitsgrenzen.sql`); `registrierung_offen()` liefert `true`.

- [ ] **Step 6: Lokaler Prüfeinstieg** `.pruefung/adressen_pg_review.py`: von `security_pg_review.py` übernehmen (gleiche `BIN`, Startbedingungen, libpq ohne geerbte Einstellungen), aber **Port 55443**, `ROOT` = Worktree, Log `.pruefung/adressen-pg-review.log`. Gerüst: Rollen `anon`, `authenticated` (nologin), `service_role` (`bypassrls`), `supabase_auth_admin` (nologin, **ohne** `bypassrls`); `alter default privileges in schema public grant all on tables to anon, authenticated, service_role` (Supabase-Vorgabe, Review Focus 2). Keine Migrationen 001–038. Ablauf: 039 zweimal → Probe mit `jobradar.offline_test='adressen'` muss grün sein → **Gegenprobe:** `drop policy` für `supabase_auth_admin` auf `erlaubte_adressen`, Probe erneut → muss mit „google+gelistet abgelehnt“ scheitern → Server stoppen. Vorher prüfen, dass `BIN/postgres.exe` existiert; fehlt es, abbrechen und melden (nichts installieren).

- [ ] **Step 7: Probe ausführen.**
Run: `"$PY" -I "/c/Users/markg/Documents/Claude Projekte/Jobsuche Website/jobradar-entwurf/.pruefung/adressen_pg_review.py"`
Expected: Log enthält „039 zweimal OK“, „Probe grün“, „Gegenprobe rot wie erwartet“, „Server gestoppt“; Exit 0.

- [ ] **Step 8: README-Abschnitt** in `tests/sql/README.md` oben: „Migration 039 – Erlaubte Adressen (06.12.2026): lokal ausgeführt“, was die Probe prüft, Minimal-Gerüst, Gegenprobe, „Nicht geprüft: echte Supabase-Rolle `supabase_auth_admin` (RLS-Verhalten), echter Hook-Aufruf (Live-Probe P1–P5)“.

- [ ] **Step 9: Commit**
```bash
git -C "$W" add supabase/migrations/039_erlaubte_adressen.sql tests/test_migration_039.py tests/sql/erlaubte_adressen.sql tests/sql/README.md
git -C "$W" commit -m "Migration 039: Liste erlaubter Adressen und Hook vor neuem Konto (lokal geprüft)"
```

---

### Task 2: Anmeldung – Ablehnung erkennen, „Registrieren“ nur bei offener Anmeldung

**Files:**
- Modify: `web/lib/fehler.ts`
- Modify: `web/app/login/page.tsx` (`useEffect` Z. 18–20, Knopf Z. 103)
- Modify: `web/app/auth/callback/route.ts`
- Create: `web/tests/erlaubte-adressen.test.ts`

**Interfaces:**
- Consumes: `registrierung_offen()` aus Task 1 (per `createClient().rpc`).
- Produces: in `web/lib/fehler.ts`: `export const NICHT_FREIGESCHALTET: string` (Text siehe Global Constraints); `export function nichtFreigeschaltet(p: URLSearchParams): boolean`; `fehlerText` erkennt die Ablehnung. Das URL-Kennzeichen heißt `fehler=nicht_freigeschaltet`.

- [ ] **Step 1: Graphify-Abfrage** zu `login/page.tsx`, `auth/callback/route.ts`, `fehler.ts` laut `docs/graphify.md` (Abfragebefehl): wer importiert `fehlerText`, wer verlinkt `/login?…`. Ergebnis im Commit-Text nicht nötig, aber Abweichungen melden. Modern Web Guidance: lokal ohne Node nicht ausführbar → als Lücke im Abschlussbericht nennen (keine neue Formularlogik, nur ein verborgener Knopf).

- [ ] **Step 2: Tests schreiben** (`web/tests/erlaubte-adressen.test.ts`; `lies = (p) => readFileSync(new URL(p, import.meta.url), "utf8")`)

```ts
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
```

- [ ] **Step 3: Lokal nicht ausführbar (Node fehlt).** Statt „muss scheitern“: per Lesen bestätigen, dass `fehler.ts` die drei Namen noch nicht exportiert. Mit Node: `npm --prefix "$W/web" test` → FAIL.

- [ ] **Step 4: `fehler.ts`.** `NICHT_FREIGESCHALTET` exportieren; in `fehlerText` **vor** dem `switch`: enthält die kleingeschriebene Meldung „nicht freigeschaltet“ → `NICHT_FREIGESCHALTET`. `nichtFreigeschaltet(p)`: `p.get("fehler") === "nicht_freigeschaltet"` oder `error_description` (kleingeschrieben) enthält „nicht freigeschaltet“. Kopfkommentar: Erkennung über den eigenen Meldungstext, bis die Live-Probe P2 einen festen Fehlercode zeigt.

- [ ] **Step 5: Callback.** Vor dem `if (code)`-Block: `if (!code && nichtFreigeschaltet(searchParams)) return NextResponse.redirect(\`${origin}/login?fehler=nicht_freigeschaltet\`);`. Alle anderen Fälle unverändert.

- [ ] **Step 6: Login-Seite.** Neuer Zustand `const [offen, setOffen] = useState(false);`. Im bestehenden `useEffect`: Meldung setzen, wenn `nichtFreigeschaltet(new URLSearchParams(location.search)) || nichtFreigeschaltet(new URLSearchParams(location.hash.slice(1)))`; dann `createClient().rpc("registrierung_offen").then(({ data }) => setOffen(data === true), () => {})` (Fehler = verborgen). Knopf genau als `{offen && <button type="button" className="link" onClick={() => wechsle("registrieren")}>Registrieren</button>}`. `signUp`-Zweig unverändert (Ablehnung kommt über `fehlerText`).

- [ ] **Step 7: Prüfen.** Mit Node: `npm --prefix "$W/web" test` → alle grün, und `npx --prefix "$W/web" tsc --noEmit -p "$W/web"` ohne Fehler. Ohne Node: Diff gegen die Testmuster lesen; „lokal nicht geprüft, CI nach Push“ notieren.

- [ ] **Step 8: Commit**
```bash
git -C "$W" add web/lib/fehler.ts web/app/login/page.tsx web/app/auth/callback/route.ts web/tests/erlaubte-adressen.test.ts
git -C "$W" commit -m "Anmeldung: Registrieren nur bei offener Anmeldung, Meldung für nicht freigeschaltete Adressen"
```

---

### Task 3: Admin-Seite – Liste erlaubter Adressen pflegen

**Files:**
- Modify: `web/lib/nutzerliste.ts` (neben `begriffPruefen`)
- Modify: `web/app/admin/nutzer/actions.ts`
- Modify: `web/app/admin/nutzer/page.tsx` (Hinweis Z. 58; neuer Abschnitt davor)
- Modify: `web/tests/erlaubte-adressen.test.ts`

**Interfaces:**
- Consumes: Tabelle `erlaubte_adressen` und `registrierung_offen()` aus Task 1; Typ `U` und Formatierer `datum` aus `nutzerliste.ts`.
- Produces: `adressePruefen(roh: string): string | null`; `adressZeilen(liste: { email: string; erlaubt_am: string }[], users: U[]): { email: string; erlaubtAm: string; status: string }[]`; Server-Actions `adresseErlauben(form: FormData): Promise<void>` und `adresseEntfernen(email: string): Promise<void>`.

- [ ] **Step 1: Tests ergänzen**

```ts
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
```

- [ ] **Step 2: Lokal nicht ausführbar (Node fehlt)**; mit Node: `npm --prefix "$W/web" test` → FAIL (Exporte fehlen).

- [ ] **Step 3: `nutzerliste.ts`.** `adressePruefen`: `trim().toLowerCase()`, höchstens 254 Zeichen, Muster `/^[^\s@]+@[^\s@]+\.[^\s@]+$/`, sonst `null`. `adressZeilen`: nach `erlaubt_am` aufsteigend; `erlaubtAm` mit dem vorhandenen `datum`; Status „angemeldet am <datum(created_at)>“, wenn ein Nutzer mit gleicher Adresse (kleingeschrieben) existiert, sonst „noch nicht angemeldet“. Keine Gmail-Sonderregeln (Punkte, `+`).

- [ ] **Step 4: Actions** in `actions.ts` nach dem Muster `nutzerEntfernen`: zuerst `const n = await aktuellerNutzer(); if (!n?.admin) notFound();`, dann `adressePruefen` (ungültig → `zurueck("Bitte eine gültige E-Mail-Adresse eingeben.")`), dann `createAdminClient()`. `adresseErlauben`: `insert({ email })`; Fehlercode `"23505"` → `zurueck("Diese Adresse ist schon erlaubt.")`; anderer Fehler → `console.error("adresseErlauben", error.code)` und `zurueck("Speichern fehlgeschlagen. Bitte später erneut versuchen.")`. `adresseEntfernen(email)`: `delete().eq("email", geprüfte Adresse)`; Fehler analog „Entfernen fehlgeschlagen. …“. Erfolg: `redirect("/admin/nutzer")`. Nur feste Texte in `zurueck`.

- [ ] **Step 5: Seite.** Neuer Abschnitt **über** dem Hinweis „Neue Freunde“: Überschrift „Erlaubte Adressen – wer sich neu anmelden darf“; Statuszeile per `sb.rpc("registrierung_offen")`: `true` → „Neuanmeldung: offen für alle“, `false` → „Neuanmeldung: nur erlaubte Adressen“, Fehler → „Neuanmeldung: unbekannt (Migration 039 fehlt?)“. Formular (`action={adresseErlauben}`) mit `<label>E-Mail-Adresse des Google-Kontos <input type="email" name="email" required autoComplete="off" /></label>` und Knopf „Erlauben“. Liste aus `sb.from("erlaubte_adressen").select("email, erlaubt_am")` durch `adressZeilen(daten, users)` als Tabelle (Adresse, erlaubt am, Status, `LoeschForm` mit `adresseEntfernen.bind(null, z.email)`, Frage „<Adresse> aus der Liste entfernen?“, Text „Entfernen“). Abfragefehler → `<p className="gedaempft">Liste nach Migration 039</p>`. Hinweis darunter: „„Entfernen“ sperrt nur künftige Neuanmeldungen; ein bestehendes Konto bleibt. Konten löschst du unten in der Nutzertabelle.“ Bestehenden Hinweis Z. 58 ersetzen durch: „Neue Freunde: 1. Adresse oben erlauben. 2. In der Google Cloud Console als Testnutzer eintragen. 3. Den Link zur Website schicken.“ Nur vorhandene Hausklassen (`tabelle`, `formular`, `knopf`, `gedaempft`, `menue`).

- [ ] **Step 6: Prüfen** wie Task 2 Step 7.

- [ ] **Step 7: Commit**
```bash
git -C "$W" add web/lib/nutzerliste.ts web/app/admin/nutzer/actions.ts web/app/admin/nutzer/page.tsx web/tests/erlaubte-adressen.test.ts
git -C "$W" commit -m "Admin: Liste erlaubter Adressen auf /admin/nutzer pflegen"
```

---

### Task 4: Konto löschen entfernt auch den Listeneintrag

**Files:**
- Modify: `web/lib/nutzer-loeschen-kern.ts` (`loescheNutzerMit`, Anfang der Funktion)
- Modify: `web/tests/erlaubte-adressen.test.ts`

**Interfaces:**
- Consumes: Tabelle `erlaubte_adressen` (Task 1). Aufrufer unverändert (`loescheNutzer` für Admin-Entfernen und Selbstlöschen).
- Produces: `loescheNutzerMit(sb, uid)` mit gleicher Signatur; löscht zuerst den Listeneintrag der Kontoadresse.

- [ ] **Step 1: Tests ergänzen.** Attrappe `fakeSb({ user?, userFehler?, listeFehler? })` mit `auth.admin.getUserById`, `auth.admin.deleteUser` (protokolliert „deleteUser“), `from(t).delete().eq(c, v)` (protokolliert `${t}:${v}`, liefert für `erlaubte_adressen` ggf. `{ code: listeFehler }`), `storage.from().list/remove` leer.

```ts
test("Konto löschen entfernt zuerst den Listeneintrag (kleingeschrieben)", async () => {
  const { sb, log } = fakeSb({ user: { email: "Freund@Example.com" } });
  await loescheNutzerMit(sb, "u1");
  assert.deepEqual(log, ["erlaubte_adressen:freund@example.com", "applications:u1", "documents:u1", "deleteUser"]);
});
test("Konto löschen: fehlende Tabelle (039 noch nicht live) ist kein Fehler", async () => {
  for (const code of ["PGRST205", "42P01"]) {
    const { sb, log } = fakeSb({ user: { email: "a@example.com" }, listeFehler: code });
    await loescheNutzerMit(sb, "u1");
    assert.equal(log.at(-1), "deleteUser");
  }
});
test("Konto löschen: anderer Listenfehler oder unlesbarer Nutzer bricht vor dem Löschen ab", async () => {
  const a = fakeSb({ user: { email: "a@example.com" }, listeFehler: "42501" });
  await assert.rejects(loescheNutzerMit(a.sb, "u1"));
  assert.deepEqual(a.log, ["erlaubte_adressen:a@example.com"]);
  const b = fakeSb({ userFehler: true });
  await assert.rejects(loescheNutzerMit(b.sb, "u1"));
  assert.deepEqual(b.log, []);
});
test("Konto ohne E-Mail: kein Listeneintrag zu löschen", async () => {
  const { sb, log } = fakeSb({ user: {} });
  await loescheNutzerMit(sb, "u1");
  assert.deepEqual(log, ["applications:u1", "documents:u1", "deleteUser"]);
});
```

- [ ] **Step 2: Lokal nicht ausführbar (Node fehlt)**; mit Node → FAIL (Reihenfolge stimmt nicht).

- [ ] **Step 3: Umsetzen.** Am Anfang von `loescheNutzerMit`: `getUserById(uid)`; Fehler → `throw new Error("Das Konto konnte nicht gelesen werden.")`. Hat der Nutzer eine E-Mail: `from("erlaubte_adressen").delete().eq("email", email.trim().toLowerCase())`; Fehlercode `PGRST205` oder `42P01` → weiter, anderer Fehler → `throw new Error("Die Freigabe konnte nicht gelöscht werden.")`. Kommentar: warum zuerst (Abbruch vor jedem Datenverlust; Ziel 6 des Designs). Rest unverändert.

- [ ] **Step 4: Prüfen** wie Task 2 Step 7.

- [ ] **Step 5: Commit**
```bash
git -C "$W" add web/lib/nutzer-loeschen-kern.ts web/tests/erlaubte-adressen.test.ts
git -C "$W" commit -m "Konto löschen entfernt auch die Freigabe in der Liste erlaubter Adressen"
```

---

### Task 5: Datenschutz und Doku

**Files:**
- Modify: `web/app/datenschutz/page.tsx` (neuer Absatz unter „Löschen“, `Stand:` auf 2026-12-06)
- Modify: `web/tests/erlaubte-adressen.test.ts`
- Modify: `docs/anforderungen.md` (4.6 „Zugang“ Z. 161–162; Backlog Z. 344)
- Modify: `docs/ENTSCHEIDUNGEN.md`, `README.md` (Abschnitt „Freunde einladen“ Z. 125–131 + neuer Abschnitt), `docs/fragen-und-antworten.md`, `docs/STATUS.md`

- [ ] **Step 1: Test ergänzen**
```ts
test("Datenschutz nennt die Liste erlaubter Adressen und ihre Löschung", () => {
  const d = lies("../app/datenschutz/page.tsx");
  assert.ok(d.includes("Damit sich jemand neu anmelden kann, trägt der Betreiber vorher die E-Mail-Adresse in eine Liste erlaubter Adressen ein."));
  assert.ok(d.includes("und ist nicht im Backup."));
});
```

- [ ] **Step 2: Datenschutz-Absatz** wortgleich aus dem Design („Damit sich jemand neu anmelden kann, … und ist nicht im Backup.“) als eigener `<p>` direkt nach dem Absatz unter „Löschen“.

- [ ] **Step 3: Doku.**
  - `anforderungen.md` 4.6: Satz „Es gibt keine Einladungsliste.“ ersetzen durch „Neu anmelden kann sich nur, wessen Google-Adresse der Admin auf `/admin/nutzer` erlaubt hat (Liste erlaubter Adressen, Q613–Q616); später für alle öffenbar über einen Wert in Supabase.“ Backlog-Punkt „E-Mail-Registrierung absichern“ als erledigt markieren (Verweis 039).
  - `ENTSCHEIDUNGEN.md`: ein Eintrag 2026-12-06 zu Q613–Q616 plus die drei Claude-Entscheidungen des Designs (Ziel 6, Ziel 7, kein Öffnen-Schalter auf der Website), je ein Satz Begründung.
  - `README.md`: „Freunde einladen“ auf drei Schritte (Was/Warum/Erfolg wie bisher): 1. `/admin/nutzer` → „Erlaubte Adressen“ → Adresse → „Erlauben“, 2. Google-Testnutzer, 3. Link schicken. Einmalig vorab: Hook einschalten (Klickweg aus dem Design, Abschnitt „Einmalig im Dashboard“, mit „Rückgängig“). Neuer Abschnitt „Anmeldung für alle öffnen“: Supabase → Table Editor → `registrierung` → `offen` auf `true`; Voraussetzungen vorher: „Confirm email“ an (P12), Admin-Listen-Herkunft/Admin-Kategorien/Stöber-Rankings für normale Nutzer ausblenden, Google-App veröffentlichen.
  - `fragen-und-antworten.md`: Q600, Q611–Q616 neutral nachtragen (Kennung, Datum, Thema, Antwort kurz). Wortlaut steht im privaten Protokoll `jobradar-privat/docs-privat/datenschutz-pruefung-2026-12-06.md`; dorthin verweisen, keine Listennamen oder Adressen übernehmen.
  - `STATUS.md`: neue Prüfpunkte P1–P5 des Designs (als nächste freie P-Nummern), Nutzer-To-dos „Migration 039 einspielen“, „Hook einschalten“, Voraussetzungen fürs Öffnen.

- [ ] **Step 4: Budget prüfen.**
Run: `PYTHONPATH="$W" "$PY" -B -m pruefe_offline "$W/tests/test_doku_budget.py"`
Expected: PASS. Bei Überschreitung von STATUS (80.000) erledigte Blöcke **wortgleich** nach `docs/status-archiv.md` verschieben (neueste oben) und erneut prüfen.

- [ ] **Step 5: Commit**
```bash
git -C "$W" add web/app/datenschutz/page.tsx web/tests/erlaubte-adressen.test.ts docs/anforderungen.md docs/ENTSCHEIDUNGEN.md README.md docs/fragen-und-antworten.md docs/STATUS.md docs/status-archiv.md
git -C "$W" commit -m "Doku und Datenschutz: Liste erlaubter Adressen"
```

---

### Task 6: Privates Backup lässt die Liste aus

**Files:**
- Modify: `jobradar-privat/.github/workflows/backup.yml:28` (anderes Repo: `P="/c/Users/markg/Documents/Claude Projekte/Jobsuche Website/jobradar-privat"`)

- [ ] **Step 1:** Neben den vorhandenen `--exclude-table-data`-Angaben `--exclude-table-data=public.erlaubte_adressen` ergänzen (gleiche Schreibweise wie die Nachbarn).
- [ ] **Step 2: Prüfen.** Run: `grep -n "exclude-table-data" "$P/.github/workflows/backup.yml"` → neue Zeile sichtbar; YAML unverändert eingerückt. Vor 039 live schadet die Angabe nicht (pg_dump ignoriert ein fehlendes Muster bei `--exclude-table-data`) — **das per `pg_dump --help`/Doku belegen, sonst als „nicht geprüft“ melden.**
- [ ] **Step 3: Lokaler Commit nur dieser Datei** (`git -C "$P" add .github/workflows/backup.yml`; die untracked `pendelzeiten.yml` NICHT mitnehmen): „Backup: Liste erlaubter Adressen auslassen (Datensparsamkeit)“. 🛑 Push erst nach eigener Klickfrage, vorher `git -C "$P" pull --rebase` (privat ist vor- und nachlaufend).

---

### Task 7: Gesamtprüfung und PR-Vorbereitung

- [ ] **Step 1: Python-Suite.** Run: `PYTHONPATH="$W" "$PY" -B -m pruefe_offline "$W/tests"` → keine Fehler (Stand vorher 1846 passed, 5 skipped; jetzt +3).
- [ ] **Step 2: Website lokal** nur mit Node (`npm --prefix "$W/web" test`, `tsc`); sonst „lokal nicht geprüft, CI nach Push“.
- [ ] **Step 3: Geheimnisse/Adressen.** `git -C "$W" diff origin/main` nach Schlüsseln, Tokens und `@`-Adressen außer `@example.com` durchsuchen → keine.
- [ ] **Step 4: Sperrprüfung** (Änderungen vorher gestagt bzw. committet): `"$PY" -I "/c/Users/markg/Documents/Claude Projekte/Jobsuche Website/jobradar-privat/docs-privat/scan_pr.py" "$W" "/c/Users/markg/Documents/Claude Projekte/Jobsuche Website/jobradar-privat/docs-privat/sperrbegriffe.txt"` → 0 Treffer.
- [ ] **Step 5: Graphify sicher aktualisieren** mit dem in `docs/graphify.md` dokumentierten Code-Aktualisierungsbefehl.
- [ ] **Step 6: Reviews.** `/ponytail-review` über den Zweig-Diff; danach Gesamt-Review des Zweigs (opus). Befunde beheben, je eigener Commit.
- [ ] **Step 7: Kontrollfrage „Ist alles geklärt?“** (CLAUDE.md 7) gegen Design, `docs/anforderungen.md` 4.6, CLAUDE.md 3; offene Punkte als Klickfragen.
- [ ] **Step 8:** HANDOFF/STATUS aktualisieren. 🛑 Push + PR (Klick-OK), CI muss grün sein (dort laufen Website-Tests und `tsc`). 🛑 Merge (Klick-OK).

## Nach dem Merge (Nutzer und Claude, je Klick-OK)
1. Nutzer spielt 039 live ein; Claude liefert vorher eine reine Lese-Nachprüfabfrage (Tabellen, RLS an, Policies, Rechte, eine Zeile `offen = false`).
2. Nutzer schaltet den Hook ein (README-Klickweg).
3. 🛑 Live-Probe P1–P3 mit `@example.com`-Adressen (Design, Abschnitt Tests); Google-Erfolgsweg mit einer eigenen, noch nicht registrierten Google-Adresse durch den Nutzer (Pflicht vor dem ersten Freund, STATUS P82); Testeinträge danach löschen. Ergebnis von P2 (Fehlercode, Landeseite) in `fehler.ts`-Kommentar und STATUS nachtragen.
