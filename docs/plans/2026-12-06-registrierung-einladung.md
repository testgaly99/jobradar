# Registrierung nur auf Einladung – Implementierungsplan (06.12.2026)

> **ABGELÖST 06.12.2026 (Q613–Q615):** ersetzt durch Design docs/superpowers/specs/2026-12-06-erlaubte-adressen-design.md (Zweig erlaubte-adressen). Nicht umsetzen.

> **Für ausführende Agenten:** Pflicht-Skill `superpowers:subagent-driven-development` (empfohlen) oder `superpowers:executing-plans`. Schritte mit Checkbox (`- [ ]`).
> **Status: Entwurf zur Freigabe (CLAUDE.md 7, Schritt 3). Noch kein Code.** Auftrag: Nutzerentscheidung Q600 „Nur auf Einladung (Empfohlen)“.

**Ziel:** Neue Konten entstehen nur noch, wenn der Admin eine E-Mail-Adresse einlädt. Bestehende Konten (beide Admin-Konten und alle heutigen Nutzer) melden sich unverändert an. Begründung: Die Website ist privat; nur eingeladene Freunde sollen Konten anlegen können (CLAUDE.md 2: „Freunde bekommen später eigene Konten“).

**Architektur:** Die eigentliche Sperre ist der Supabase-Schalter „Allow new users to sign up“ (aus). Er wirkt im Login-Dienst selbst, also auch gegen direkte API-Aufrufe mit dem öffentlichen Schlüssel. Der Admin lädt auf `/admin/nutzer` per Server-Action ein. Die Action prüft die Admin-Rolle selbst und legt mit dem Service-Schlüssel (nur Server) ein bestätigtes Konto ohne Passwort an. Der Freund meldet sich wie heute mit Google an; Supabase verknüpft die Google-Anmeldung mit dem vorhandenen Konto gleicher Adresse.

**Technik:** Next.js 16 (Server-Actions, `proxy.ts`), `@supabase/supabase-js` 2.119 (`auth.admin.createUser`), Tests mit `node --test`, Klicktest in Python/Playwright (Skill webapp-testing).

## Ausgangslage (Code-Stand `entwurf-ui`, 06.12.)
- **Anmeldung** `web/app/login/page.tsx`: Google-OAuth (`signInWithOAuth`, Z. 32–35), E-Mail + Passwort (`signInWithPassword`, Z. 52), **Registrieren** (`signUp`, Z. 55–59; Knopf Z. 103), Passwort vergessen (`resetPasswordForEmail`, Z. 61). Kein Magic-Link oder OTP. `signUp` ist der einzige Registrierungsaufruf im Repo.
- **Rückkehr** `web/app/auth/callback/route.ts`: tauscht nur `code` gegen eine Sitzung (Z. 8–13); ohne `code` geht es zurück nach `/login`, ohne Meldung (Z. 15). `web/proxy.ts` lässt `/login` und `/auth/*` ohne Anmeldung durch.
- **Admin:** `web/lib/admin.ts` `istAdmin` über `ADMIN_EMAIL`; `web/lib/nutzer.ts` `aktuellerNutzer()`; Service-Schlüssel nur in `web/lib/supabase/admin.ts` (`server-only`). `web/app/admin/nutzer/page.tsx` Z. 58 nennt als heutigen Weg: Google-Testnutzer eintragen, Link schicken.
- **Mailversand:** kein eigener Mail-Dienst (ENTSCHEIDUNGEN 2026-11-08, „Mail-Paket“ im Backlog), also Supabase-Standard-SMTP.
- **Von Q600 abgelöst:** „Registrierung bleibt offen bis zum Mail-Paket“ (2026-11-08, Q296) und „ohne Einladungsliste“ (2026-11-08, anforderungen 4.6 „Zugang“). Der Backlog-Punkt „E-Mail-Registrierung absichern“ (anforderungen 6) ist damit erledigt.

## Belegte Fakten (offizielle Doku, abgerufen 06.12.2026)
| # | Fakt | Quelle |
|---|---|---|
| D1 | „Allow new users to sign up … If this config is disabled, only existing users can sign in.“ | supabase.com/docs/guides/auth/general-configuration |
| D2 | `signup_disabled`: „Sign ups (new account creation) are disabled on the server.“ `email_address_not_authorized`: Versand an diese Adresse mit Standard-SMTP nicht erlaubt. `invite_not_found`: „Invite is expired or already used.“ | …/guides/auth/debugging/error-codes |
| D3 | Standard-SMTP liefert nur an Adressen des Projekt-Teams („Email address not authorized“). Grenze: 2 Mails pro Stunde, ohne Vorankündigung änderbar. „not meant for production use“. | …/guides/auth/auth-smtp |
| D4 | Eine OAuth-Anmeldung sucht ein vorhandenes Konto mit gleicher E-Mail und verknüpft die neue Identität damit. Dabei entfernt Supabase unbestätigte Identitäten dieses Kontos. | …/guides/auth/identities („How Auth links identities“) |
| D5 | Einladen ist eine Admin-Aktion (Server mit Secret-Key oder Dashboard). Eine Einladung an eine neue Adresse legt ein unbestätigtes Konto an; eine Einladung an ein bestätigtes Konto gibt einen Fehler. | …/guides/auth/users |
| D6 | `auth.admin.*` braucht den Secret-Key: nur auf einem vertrauenswürdigen Server, nie im Browser. | …/reference/javascript/admin-api |
| D7 | `generateLink` erzeugt Links und OTPs „to be sent via a custom email provider“, verschickt also selbst nichts. Bei `invite` legt es das Konto an und liefert `action_link` und `hashed_token`. `inviteUserByEmail` verschickt eine Mail und unterstützt kein PKCE. `createUser` verschickt keine Mail; `email_confirm: true` bestätigt die Adresse sofort. | …/reference/javascript/auth-admin-generatelink; Doku-Kommentare in `web/node_modules/@supabase/auth-js` 2.119.0 |
| D8 | Einladungs-, Bestätigungs- und Reset-Links gelten standardmäßig 1 Stunde („Email OTP expiration“ unter Authentication → Sign In / Providers → Email). Eine Änderung gilt für alle diese Link-Arten. | …/guides/auth/auth-email-passwordless |
| D9 | `shouldCreateUser: false` verhindert, dass ein OTP- oder Magic-Link-Login ein Konto anlegt. Betrifft Jobradar nicht, weil der Code kein OTP nutzt. | …/guides/auth/auth-email-passwordless |
| D10 | Server-Actions sind per direktem POST erreichbar. Anmeldung und Berechtigung muss jede Action selbst prüfen. | nextjs.org/docs/app/guides/data-security |
| D11 | Fehler bei Weiterleitungen kommen als `error_code`/`error_description` in der URL (das Beispiel liest den `#`-Teil). | …/guides/auth/redirect-urls |

**Nicht durch Doku belegt (daher Prüfpunkte):**
- **P-a:** `auth.admin.createUser` funktioniert auch bei ausgeschaltetem Schalter. Task 1 prüft das.
- **P-b:** Die Verknüpfung Google ↔ eingeladenes Konto klappt bei ausgeschaltetem Schalter. D1 und D4 sprechen dafür; prüfbar erst mit einem echten Google-Konto (Nutzer-To-do 3 oder 4).
- **P-c:** Ob der OAuth-Fehler im PKCE-Ablauf (PKCE = Login-Verfahren mit Einmal-Code statt Token in der Adresse) im `?`- oder im `#`-Teil ankommt. Der Code behandelt beides.
- **P-d:** Genaue Beschriftung des Schalter-Abschnitts im Dashboard.

## Varianten (Entscheidung F1)
- **A – Gästeliste (Empfehlung):** `createUser({ email, email_confirm: true })` ohne Passwort. Keine Mail, kein Link, kein Ablaufdatum, kein neuer Pfad. Der Freund meldet sich mit Google an (4.6: Freunde nur mit Google). Einladung zurücknehmen = „Entfernen“.
- **B – Einladungslink per Messenger:** `generateLink({ type: "invite", email })`. Die Website zeigt dem Admin einmalig einen Link `/auth/einladung?token_hash=…&type=invite`; eine neue Route prüft ihn per `verifyOtp` und meldet an. Gültig 1 Stunde und nur einmal (D2, D8). Für spätere Anmeldungen braucht der Freund trotzdem Google. Das ist mehr Code ohne Mehrwert, solange Freunde nur Google nutzen.
- **C – Einladungsmail (`inviteUserByEmail`):** heute unbrauchbar, denn Standard-SMTP liefert nur an Team-Adressen, höchstens 2 pro Stunde (D3). Erst mit dem Mail-Paket. Nicht-Ziel.
- **Verworfen:**
  - Nur den Knopf ausblenden. Der öffentliche Schlüssel steht im Browser, `signUp` bliebe also direkt aufrufbar.
  - „Before User Created“-Hook mit eigener Gästeliste-Tabelle: braucht Migration und SQL-Funktion; ob er im Gratis-Tarif verfügbar ist, sagt die Doku-Seite nicht. Nur Ausweichweg, falls P-a oder P-b scheitern.

## Missbrauchsschutz
- Die Sperre sitzt im Login-Dienst (Schalter), nicht nur in der Oberfläche.
- `nutzerEinladen` prüft `aktuellerNutzer().admin` als Erstes in der Action (D10). Für Nicht-Admins gibt die Seite 404 zurück (bestehendes Muster).
- Der Service-Schlüssel wird nur über `createAdminClient()` im Server-Code benutzt (D6).
- Die Eingabe wird geprüft; eine Adresse pro Klick. Es gibt keinen Mailversand, also keine Kontingent- oder Spamgefahr.
- Keine E-Mail-Adresse in URLs, Logs oder Commits; Fehlertexte bleiben allgemein.
- Tippfehler: Es entsteht ein ungenutztes Konto, das der Admin per „Entfernen“ löscht. Wer die falsch getippte Adresse besitzt, käme nur über Google hinein und, solange die Google-App im Testmodus ist, nur als eingetragener Testnutzer.
- Nur Variante B: Der Link ist eine Anmeldung. Er gilt einmal und 1 Stunde, wird nur einmal angezeigt und nie gespeichert oder geloggt.

## Global Constraints
- Eigener Zweig `registrierung-einladung` von `entwurf-ui` in einem eigenen Worktree (Skill `superpowers:using-git-worktrees`). Nur absolute Pfade oder `git -C`, nie `cd` in `.pruefung/wt-*`.
- Uncommittete Dateien anderer Agenten nicht anfassen (u. a. `web/app/konto/page.tsx`, `docs/STATUS.md`, `docs/ENTSCHEIDUNGEN.md`). Doku-Änderungen an diesen Dateien erst, wenn deren Paket committet ist.
- Keine neuen Pakete, Dienste, Migrationen oder Konten bei Dritten; kein Mailversand. Die Website-Adresse steht nie im Code (4.6).
- Vor UI-Änderungen: Graphify-Abfrage (`docs/graphify.md`) und `node werkzeuge/modern_web_guidance.mjs` zu Formularen.
- Kein Live-Zugriff ohne 🛑-Freigabe. `.env*` nie öffnen; Skripte laden Zugangsdaten selbst wie `tests/klick/cv_browser.py`.
- Kleine deutsche Commits; Push nur nach Klick-OK.

## Tasks

### Task 0: Freigabe 🛑
- [ ] Der Nutzer gibt den Plan frei und beantwortet F1–F6 (F7 nur bei B), jede als einzelne Klickfrage. Antworten im Wortlaut in `docs/fragen-und-antworten.md`.

### Task 1: Schalter umlegen und Sperre prüfen 🛑 (Nutzer + Klick-OK für die Live-Probe)
Datei: neu `tests/klick/einladung_probe.py`. Zeitpunkt nach F4.
- [ ] Probe schreiben. Ausgabe nur OK/FEHL, keine Schlüssel:
  1. `POST /auth/v1/signup` mit `probe-fremd-<ts>@example.com` und öffentlichem Schlüssel → erwartet `signup_disabled`. Wird doch ein Konto angelegt: sofort löschen, FEHL melden.
  2. `POST /auth/v1/admin/users` mit `probe-gast-<ts>@example.com`, `email_confirm: true`, ohne Passwort → erwartet Erfolg (P-a).
  3. Gast löschen; danach enthält die Nutzerliste keine `probe-`-Adressen mehr.
- [ ] 🛑 Der Nutzer legt den Schalter um (Nutzer-To-do 1). Danach Klick-OK für `py "<R>/tests/klick/einladung_probe.py"`.
  - Risiko-Check (CLAUDE.md 3.8): nur das eigene Supabase-Projekt, keine Mail, keine fremde Seite, keine Kosten.
- [ ] Alles OK → weiter. FEHL bei 2 → Schalter wieder an, Stopp; der Ausweichweg (Hook) wird zu einer neuen Frage.

### Task 2: Prüffunktion für die Einladungsadresse (TDD)
Dateien: `web/lib/nutzerliste.ts`, `web/tests/nutzerliste.test.ts`.
- [ ] Failing Test schreiben: `einladungPruefen(" Anna@Example.com ")` → `"anna@example.com"`; `null` für `""`, `"anna"`, `"a b@x.de"`, `"a@x"`, `"a@@x.de"` und für mehr als 254 Zeichen.
- [ ] `npm --prefix "<R>/web" test` → rot. Minimal umsetzen (trim, lowercase, `^[^\s@]+@[^\s@]+\.[^\s@]+$`, Länge ≤ 254) → grün. Commit „Einladung: Adresse prüfen“.

### Task 3: Einladen auf /admin/nutzer
Dateien: `web/app/admin/nutzer/actions.ts`, `web/app/admin/nutzer/page.tsx`, neu `web/tests/einladung.test.ts`.
- [ ] Failing Quelltext-Test (Muster `web/tests/sicherheitskorrekturen.test.ts`) schreiben. Er prüft:
  - `nutzerEinladen` prüft `aktuellerNutzer()`/`.admin` mit `notFound()`, **bevor** `createAdminClient` vorkommt.
  - `createUser` wird mit `email_confirm: true` und ohne `password` aufgerufen.
  - Kein `email` im Redirect.
  - Die Seite enthält ein Formular mit `action={nutzerEinladen}` und nicht mehr den alten Satz aus Z. 58.
- [ ] Umsetzen (Redirect außerhalb von `try`, wie bei `nutzerEntfernen`):
```ts
export async function nutzerEinladen(form: FormData) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const email = einladungPruefen(String(form.get("email") ?? ""));
  if (!email) zurueck("Bitte eine gültige E-Mail-Adresse eingeben.");
  let fehler = "";
  try {
    const { error } = await createAdminClient().auth.admin.createUser({ email, email_confirm: true });
    if (error) fehler = ["email_exists", "user_already_exists"].includes(error.code ?? "")
      ? "Für diese Adresse gibt es schon ein Konto." : "Einladen fehlgeschlagen. Bitte später erneut versuchen.";
  } catch (e) { console.error("nutzerEinladen", e); fehler = "Einladen fehlgeschlagen. Bitte später erneut versuchen."; }
  if (fehler) zurueck(fehler);
  redirect("/admin/nutzer?hinweis=eingeladen");
}
```
- [ ] Seite anpassen:
  - Neuer Kasten „Freund einladen“ über der Tabelle: Feld „E-Mail-Adresse (Google-Konto des Freundes)“ und Knopf „Einladen“.
  - Erfolgsmeldung: „Eingeladen. Schick deinem Freund jetzt den Link zur Website; er meldet sich mit Google an.“
  - Z. 58 wird zu: „Neue Freunde: 1. In der Google Cloud Console als Testnutzer eintragen. 2. Hier einladen. 3. Link zur Website schicken.“
  - Offene Einladungen erkennt man an „Letzte Anmeldung: nie“; das gibt es schon.
- [ ] Tests grün, Commit.

### Task 4: /login ohne Registrieren, Meldung ohne Einladung
Dateien: `web/app/login/page.tsx`, `web/app/auth/callback/route.ts`, `web/lib/fehler.ts`, `web/tests/einladung.test.ts`.
- [ ] Failing Tests schreiben:
  - `login/page.tsx` enthält weder `signUp(` noch `"registrieren"`, aber den Hinweis aus F2.
  - `fehlerText({ code: "signup_disabled" })` liefert den Text aus F3.
  - Die reine Funktion `anmeldeFehler(search, hash)` liefert den F3-Text, wenn `error_code=signup_disabled` im `?`- oder `#`-Teil steht, sonst `""` (P-c).
- [ ] Umsetzen:
  - Modus `registrieren` und den Knopf entfernen. Es bleiben Anmelden, Passwort vergessen und Google.
  - Hinweis F2 unter das Formular.
  - Ein `useEffect` zeigt `anmeldeFehler(location.search, location.hash)` an.
  - Callback: ohne `code`, aber mit erlaubtem `error_code` → `/login?error_code=<Wert aus fester Liste>`. Nie Freitext übernehmen.
- [ ] Tests grün, Commit.

### Task 5: Texte und Doku
Dateien:
- `web/app/datenschutz/page.tsx` (nur bei F5 = ja)
- `README.md` („Freunde einladen“)
- `docs/anforderungen.md` 4.6 „Zugang“ und Backlog „Mail-Paket“/„E-Mail-Registrierung absichern“ (nur bei F6 = ja)
- `docs/ENTSCHEIDUNGEN.md` (neue Zeile Q600; löst die beiden Zeilen vom 2026-11-08 ab)
- `docs/STATUS.md` (P-Punkte P-b, P-c als „nicht geprüft“)
- `HANDOFF.md`, `docs/agenten-protokoll.md` (Testzahlen)

Schritte:
- [ ] README-Ablauf: Testnutzer eintragen → Einladen → Link schicken → Freund erscheint mit Name.
- [ ] `py -m pytest "<R>/tests/test_doku_budget.py"` grün. Commit.

### Task 6: Klicktest mit Wegwerf-Konten 🛑 (Klick-OK, Live-Supabase)
Datei: neu `tests/klick/einladung.py` (Skill webapp-testing, Chrome `channel="chrome"`, Screenshots nur bei FEHL).

Vorbereitung:
- Dev-Server lokal auf localhost:3003, gestartet mit `ADMIN_EMAIL=klicktest-einl-admin-<ts>@example.com`. Das überschreibt die Einstellung nur für diesen lokalen Server.
- Ein Admin-Testkonto und ein normales Testkonto per Admin-API anlegen (mit Passwort, `email_confirm`).

Prüfungen:
1. `/login` zeigt kein „Registrieren“, aber den Hinweis F2.
2. Das Admin-Testkonto meldet sich mit Passwort an (Anmeldung eines Bestandskontos).
3. `/admin/nutzer`: `klicktest-einl-gast-<ts>@example.com` einladen → Meldung „Eingeladen“. Per Admin-API prüfen: Konto existiert, ist bestätigt, hat kein Passwort; Zeile zeigt „nie“.
4. Dieselbe Adresse noch einmal → „schon ein Konto“; es entsteht kein zweites Konto.
5. Eingabe „keine-adresse“ → Fehlermeldung, nichts angelegt.
6. Mit dem normalen Testkonto: `/admin/nutzer` → 404.
7. `/login?error_code=signup_disabled` und `/login#error_code=signup_disabled` zeigen den Text F3.
8. Öffentlicher `signUp`-Aufruf → `signup_disabled`. Nur wenn der Schalter schon aus ist (F4).

Aufräumen in `finally`: alle `klicktest-einl-`-Konten löschen; danach darf die Liste keinen Treffer mehr enthalten.
- [ ] 🛑 Klick-OK, dann ausführen. Ergebnis ins Agentenprotokoll.

### Task 7: Prüfen und veröffentlichen 🛑
- [ ] Prüfen:
  - `npm --prefix "<R>/web" test`
  - Typprüfung und `npm --prefix "<R>/web" run build`
  - Python-Suite
  - `/ponytail-review`
  - Kontrollfrage „Ist alles geklärt?“ erneut stellen.
- [ ] 🛑 Klick-OK für Push und PR; 🛑 eigener Klick-OK für den Merge (Q449: Claude merged dann mit `gh`). Danach den Vercel-Deploy abwarten.
- [ ] Nutzer-To-dos 2–3. P-b bleibt in STATUS offen, bis der erste Freund angemeldet ist.

### Nur bei F1 = B: Zusatz „Einladungslink“
- [ ] Action: `generateLink({ type: "invite", email })` statt `createUser`.
  - Gibt über `useActionState` einmalig `${origin}/auth/einladung?token_hash=<hashed_token>&type=invite` zurück.
  - `origin` kommt aus dem Anfrage-Header, nie fest im Code. Der Link landet nicht in der URL und nicht im Log.
  - Knopf „Link kopieren“.
- [ ] Neu `web/app/auth/einladung/route.ts`: `verifyOtp({ type: "invite", token_hash })`.
  - Erfolg → `/`.
  - Fehler → `/login?error_code=invite_not_found` mit der Meldung „Einladungslink abgelaufen oder schon benutzt. Bitte frag nach einem neuen.“
- [ ] Tests: reine Funktion `einladungsLink(origin, hash)`, Quelltext-Test der Route. Klicktest: Link öffnen → angemeldet; zweites Öffnen → Meldung.

## Was ein Eingeladener erlebt (Variante A)
1. Er bekommt vom Admin (Messenger oder persönlich) den Link zur Website.
2. Auf `/login` klickt er „Mit Google anmelden“, wählt sein Google-Konto und landet angemeldet auf der Startseite mit eigenem, leerem Tracker. Solange die Google-App im Testmodus ist, kann Google vorher einen Hinweis zur ungeprüften App zeigen; das ist wie heute.
3. Ohne Einladung, oder mit einer anderen Google-Adresse als der eingeladenen, landet er wieder auf `/login` und sieht die Meldung F3.

## Bestehende Konten
- Nichts wird gelöscht oder umgestellt (D1).
- Unverändert bleiben: Anmeldung per Passwort, Anmeldung per Google, „Passwort vergessen“, Export und Konto löschen.
- Die Nutzerliste zeigt weiter alle Konten.

## Rückgängig machen
- **Schalter:** wieder einschalten. Wirkt sofort, ein Klick.
- **Code:** Revert-PR.
- **Eingeladene Konten:** bleiben normale Konten (bei Bedarf „Entfernen“).
- Keine Migration, nichts Unumkehrbares.

## Nutzer-To-dos
1. **Schalter umlegen** (Zeitpunkt nach F4):
   - **Was:** supabase.com → Projekt öffnen → linke Leiste „Authentication“ → „Sign In / Providers“ → Abschnitt zu „User Signups“ (Bezeichnung kann abweichen, P-d) → Schalter „Allow new users to sign up“ ausschalten → „Save changes“.
   - **Warum:** Erst damit ist die Sperre im Login-Dienst selbst; das Ausblenden des Knopfs allein ließe Direktaufrufe zu.
   - **Woran du erkennst, dass es geklappt hat:** Der Schalter ist aus, und die Probe in Task 1 meldet OK.
2. **Nach der Veröffentlichung:**
   - **Was:** einmal ganz normal mit deinem Konto anmelden.
   - **Warum:** So prüfst du, dass Bestandskonten weiter hineinkommen.
   - **Woran du erkennst, dass es geklappt hat:** Du bist wie gewohnt drin.
3. **Erster Freund:**
   - **Was:** Google-Testnutzer eintragen (README) → `/admin/nutzer` → „Einladen“ → Link zur Website schicken.
   - **Warum:** Das prüft P-b.
   - **Woran du erkennst, dass es geklappt hat:** Der Freund steht mit Name und Datum unter „Letzte Anmeldung“.
4. **Optional, P-b vorab prüfen:**
   - **Was:** eine eigene, noch nicht registrierte Google-Adresse wie einen Freund einladen, anmelden, danach „Entfernen“.
   - **Risiko:** nur dein eigenes Konto, keine Dritten.

## Offene Fragen an den Nutzer (je eine Klickfrage)
- **F1 Einladungsweg:** A Gästeliste, Freund meldet sich mit Google an (Empfohlen: am wenigsten Code, kein Ablauf, keine Mail) / B Einladungslink, den du per Messenger schickst / C kein neuer Code, Konten selbst im Supabase-Dashboard anlegen.
- **F2 Hinweis auf /login:** Satz „Jobradar ist privat. Neue Konten nur auf Einladung.“ (Empfohlen) / kein Hinweis, „Registrieren“ verschwindet nur.
- **F3 Meldung bei Anmeldung ohne Einladung:** „Für dieses Konto gibt es keine Einladung. Bitte frag den Betreiber.“ (Empfohlen) / neutral „Anmeldung nicht möglich.“
- **F4 Zeitpunkt des Schalters:** sofort, vor dem Code (Empfohlen: schließt die Lücke heute; bis zur Veröffentlichung meldet „Registrieren“ „ausgeschaltet“) / erst zusammen mit der Veröffentlichung.
- **F5 Datenschutzerklärung:** Satz ergänzen „Für eine Einladung legt der Betreiber deine E-Mail-Adresse an; nimmt er die Einladung zurück, wird sie gelöscht.“ (Empfohlen) / nicht ändern.
- **F6 anforderungen 4.6 und Backlog anpassen** („Einladung durch den Admin“ statt „keine Einladungsliste“; auch nach Veröffentlichung der Google-App nur Eingeladene): jetzt anpassen (Empfohlen) / erst nach dem ersten echten Freund.
- **F7 (nur bei F1 = B) Gültigkeit des Links:** 1 Stunde (Empfohlen: ändert nichts anderes) / 24 Stunden (gilt dann auch für Passwort-Reset- und Bestätigungslinks, D8).

## Ist alles geklärt? (CLAUDE.md 7)
| Quelle | Abgleich |
|---|---|
| 3.1 Kostenlos | Kein neuer Dienst, keine Mail, keine Kreditkarte; Supabase-Grenzen geprüft (D3, D8). |
| 3.2 KI | Keine KI beteiligt. |
| 3.3 Zuverlässig | Bestandskonten unberührt (D1); Einladungen laufen nicht ab (A); kein Datenverlust; Backup unverändert. |
| 3.4 / 3.5 | Kleine Änderung, kein Scraping. |
| 3.6 Datenschutz | Datentrennung (RLS) unverändert; kein Passwort gespeichert (`createUser` ohne Passwort); Export und Löschen unverändert; Hosting laut Datenschutzseite in Frankfurt. Neu: die E-Mail-Adresse liegt schon vor der ersten Anmeldung vor → F5. |
| 3.7 Geheimnisse | Service-Schlüssel nur im Server-Code; nichts Neues in `.env`; Einladungslink (B) nie gespeichert. |
| 3.8 Persönliches Risiko | Live-Proben nur gegen das eigene Projekt, ohne Mail; deine Google-Konten bleiben unberührt; P-b-Probe optional und nur mit eigenem Konto. |
| 4.6 Anmeldung | Freunde nur mit Google ✓; Admin mit E-Mail und Passwort ✓. |
| 4.6 Zugang | Geändert durch Q600 → F6. Ohne Konto lesbare Seiten unverändert (`proxy.ts` bleibt). Google-Testnutzer-Schritt bleibt. |
| 4.6 Rollen / Export / Löschen | „Nutzer“-Seite erweitert; „Entfernen“ nimmt auch Einladungen zurück; Export und Löschen unverändert. |
| 4.6 Domain | Keine Adresse im Code (bei B kommt sie aus der Anfrage). |
| Backlog „Live gehen“ (anforderungen 6) | Dessen Voraussetzungen vor dem ersten echten Freund bleiben bestehen; dieser Plan erfüllt sie nicht. |

**Nicht-Ziele:**
- Mail-Paket, eigener SMTP, Einladungsmails (C).
- E-Mail + Passwort für Freunde.
- Google-App veröffentlichen.
- Automatisches Eintragen als Google-Testnutzer.
- Ablaufdatum oder Erinnerungen für Einladungen.
- Bestehende Konten sperren oder löschen.
- Before-User-Created-Hook.
- Änderungen an RLS oder Migrationen.

**Rein technische Entscheidungen (keine Fragen):**
- Keine eigene Tabelle: die Supabase-Nutzerliste ist die Gästeliste.
- Prüffunktion in `nutzerliste.ts`.
- Quelltext-Tests nach dem bestehenden Muster.
- Fehlercodes werden nur aus einer festen Liste weitergereicht.
