# Liste erlaubter Adressen für Neuanmeldungen – Design (06.12.2026)

> **Status: freigegeben (Q616 „Freigeben“, 06.12.2026 ~21:10 Berlin), Builder-Check eingearbeitet.** Entscheidungen des Nutzers: Q613 „Auf der Website“, Q614 „Passt so, aber mit der Möglichkeit, die Seite später auch öffentlich zu schalten ohne zu große Anpasssungen“, Q615 „Weg 1: Liste + Prüfung“. Löst den Planentwurf `docs/plans/2026-12-06-registrierung-einladung.md` (Q600, nie committet, Einladen-Knopf/Konto vorab anlegen) ab.

## Absicht und Warum

Heute kann jeder über „Registrieren“ auf `/login` ein Konto anlegen (offen seit der Entscheidung vom 08.11.). Angemeldete Nutzer sehen mehr als Gäste: welche Firmen aus Admin-Listen stammen (`companies.herkunft = 'admin'`, ohne Listennamen), Kategorien, „Rankings zum Stöbern“. Sie könnten außerdem bis zu 50 Zusatzfirmen in den Nachtlauf schieben, der ohnehin der Engpass ist, und Dokumente hochladen. Dafür trüge der Betreiber die Datenschutz-Verantwortung.

Der Nutzer will vorerst: **Neu anmelden darf sich nur, wessen Adresse der Admin auf der Website freigeschaltet hat.** Später soll sich die Anmeldung **ohne großen Umbau für alle öffnen** lassen.

Nutzerwortlaut (06.12.): „Können wir vorerst einfach eine Whitelist an gmail adressen machen, die sich registrieren dürfen“. Hinweis: „Whitelist“ meint in diesem Projekt sonst die Firmen-Whitelist (CLAUDE.md 2). Deshalb heißt die neue Liste in Code und Oberfläche **„Erlaubte Adressen“**.

## Ziele
1. Ein neues Konto entsteht nur, wenn die E-Mail-Adresse auf der Liste steht **und** die Anmeldung über Google kommt. E-Mail + Passwort legt bei geschlossener Anmeldung nie ein neues Konto an, auch nicht für gelistete Adressen und auch nicht über direkte Aufrufe des Login-Dienstes mit dem öffentlichen Schlüssel. *(Builder-Check: Wer eine gelistete Adresse kennt, könnte sie sonst vorab mit eigenem Passwort registrieren. Bei ausgeschalteter E-Mail-Bestätigung würde sich die spätere Google-Anmeldung des Freundes in dieses Konto einhängen (D4), und der Angreifer läse mit. Folgt aus Q614 und CLAUDE.md 4.6: Freunde nur mit Google.)*
2. Der Admin pflegt die Liste auf `/admin/nutzer` mit „Erlauben“ und „Entfernen“ und sieht je Adresse, ob schon ein Konto besteht.
3. Ein Abgewiesener sieht auf `/login` die Meldung: „Diese Adresse ist nicht freigeschaltet. Bitte frag den Betreiber.“
4. Bestehende Konten (beide Admins, alle heutigen Nutzer) melden sich unverändert an.
5. **Später öffnen = ein Wert:** `registrierung.offen = true` lässt alle Neuanmeldungen zu. Der Knopf „Registrieren“ erscheint dann automatisch wieder. Kein Code-Umbau. **Voraussetzung vor dem Öffnen** (README): „Confirm email“ in Supabase an (heute ungeprüft, STATUS P12), sonst gilt die Vorab-Registrierung aus Ziel 1 für jede Adresse.
6. **Löscht jemand sein Konto, verschwindet auch sein Listeneintrag.** Das hält das Versprechen der Datenschutzseite „Alles wird sofort entfernt“ (`web/app/datenschutz/page.tsx:49`). Wer zurückkommen will, braucht eine neue Freigabe. *(Claudes Entscheidung)*
7. **Die Liste ist nicht im täglichen privaten Backup** (`--exclude-table-data=public.erlaubte_adressen` in `jobradar-privat/.github/workflows/backup.yml`). So bleiben Adressen nicht dauerhaft in der Git-Historie, und der Satz in der Datenschutzseite stimmt. Nach einem Datenverlust trägt der Admin die wenigen Adressen neu ein; bestehende Konten sind im Backup. *(Claudes Entscheidung: Datensparsamkeit, CLAUDE.md 3.6)*

## Nicht-Ziele
- Einladungsmails, Einladungslinks, Konten vorab anlegen (verworfener Weg 2).
- Ein Schalter „für alle öffnen“ auf der Website. Der Wert wird in Supabase geändert (README-Anleitung); die Seite zeigt nur den aktuellen Stand. *(Claudes Entscheidung: Ein Fehlklick würde die Tür für alle öffnen.)*
- Voraussetzungen fürs Öffnen bauen: Admin-Listen-Herkunft, Admin-Kategorien und Stöber-Rankings für normale Nutzer ausblenden; Google-App veröffentlichen. Beides kommt als Voraussetzung in README/STATUS, nicht in dieses Paket.
- Bestehende Konten ändern, sperren oder löschen.
- E-Mail + Passwort für Freunde (CLAUDE.md 4.6: Freunde nur mit Google).

## Anti-Ziele (wäre ein Fehlschlag, auch wenn es technisch läuft)
- Adressen von Freunden im öffentlichen Repo, in Commits, Logs, URLs oder Fehlermeldungen.
- Admin oder Bestandsnutzer ausgesperrt.
- Sperre nur in der Oberfläche (Knopf weg), während `signUp` mit dem öffentlichen Schlüssel weiter Konten anlegt.
- Ein Ausfall der Prüfung (Fehler, Zeitüberschreitung) führt dazu, dass Fremde durchkommen. Die Prüfung muss im Zweifel ablehnen.

## Rahmenbedingungen
- Kostenlos: Der Hook „Before User Created“ steht im Gratis-Tarif zur Verfügung (Belege unten). Kein neues Paket, kein neuer Dienst, kein Mailversand.
- Migration **039** (038 = Google-Paket). Live nur nach Klick-OK; der Nutzer spielt sie wie gewohnt ein.
- **Codex arbeitet parallel** im Hauptordner auf `entwurf-ui` (Google-Paket, uncommittet, u. a. `web/app/datenschutz/page.tsx`, `web/app/konto/page.tsx`, `README.md`, Doku-Dateien). Deshalb Bau im Worktree `.pruefung/wt-adressen`, Zweig `erlaubte-adressen` von `origin/main`. Nur absolute Pfade oder `git -C`. Konflikte beim späteren Zusammenführen mit `entwurf-ui` sind einzuplanen: Ergänzungen in eigene Absätze schreiben.
- Vor UI-Änderungen: Graphify-Abfrage (`docs/graphify.md`) und Modern Web Guidance zu Formularen (`node werkzeuge/modern_web_guidance.mjs`).
- Kein Live-Zugriff ohne 🛑-Freigabe; `.env*` nie öffnen.

## Ansätze (gewählt: 1, Q615)
1. **Liste + Prüfung in Supabase (gewählt).** Tabelle `erlaubte_adressen` plus Postgres-Funktion als Hook „Before User Created“. Das Konto entsteht erst bei der ersten Anmeldung. Öffnen = ein Wert. Kosten: eine Migration und einmal den Hook im Dashboard einschalten.
2. **Konto sofort anlegen** (`auth.admin.createUser`, Schalter „Allow new users to sign up“ aus). Keine Migration, aber Liste und Konten wären dasselbe („Entfernen“ = Konto löschen), das Konto entstünde vor der Zustimmung des Freundes, und ungeprüft ist, ob die Google-Verknüpfung bei gesperrten Neuanmeldungen klappt. Verworfen.
3. **Nur die Google-Testnutzerliste:** Sie entfällt, sobald die Google-App veröffentlicht wird, und deckt E-Mail + Passwort nicht ab. Verworfen.
4. **Hook als Edge Function (HTTP):** braucht Bereitstellung von Edge Functions und ein weiteres Geheimnis. Verworfen.

## Belegte Fakten (offizielle Supabase-Doku, gelesen 06.12.2026)
| # | Fakt | Quelle |
|---|---|---|
| H1 | Tabelle der Hooks: „Before User Created“ – „Free, Pro“. | supabase.com/docs/guides/auth/auth-hooks |
| H2 | „This hook runs before a new user is created.“ Ein Beispiel blockt Neuanmeldungen über einen OAuth-Anbieter (Discord) und soll „allow sign-ins … only for users who already exist, while blocking new account creation“. | …/auth-hooks/before-user-created-hook |
| H3 | Als HTTP-Endpunkt oder Postgres-Funktion möglich. Rechte: `grant execute on function … to supabase_auth_admin;` `revoke execute on function … from authenticated, anon, public;` „The supabase_auth_admin role does not have permissions to the public schema“ → `grant usage on schema public to supabase_auth_admin;`. Empfehlung: kein `security definer`, sondern ausdrückliche Rechte. | beide Seiten |
| H4 | Eingabe: `metadata` (uuid, time, ip_address, name) und `user` in der Form von `auth.users` (u. a. `email`, `app_metadata.provider`). Der Nutzer existiert zum Zeitpunkt des Aufrufs noch nicht in Postgres. | …/before-user-created-hook |
| H5 | Erlauben: leeres Objekt. Ablehnen: `{"error": {"http_code": 4xx, "message": "…"}}` blockt und „propagates the error message to the client“. Ohne `http_code` gilt 500. Postgres-Hooks: 2 Sekunden Zeitlimit. | beide Seiten |
| D1 | „If this config is disabled, only existing users can sign in.“ (Schalter „Allow new users to sign up“, für Weg 1 nicht nötig) | …/guides/auth/general-configuration |
| D4 | Eine OAuth-Anmeldung verknüpft sich mit einem vorhandenen Konto gleicher E-Mail (keine Neuanlage). | …/guides/auth/identities |
| D11 | Fehler bei Weiterleitungen kommen als `error`/`error_code`/`error_description` in der URL (`?` oder `#`). | …/guides/auth/redirect-urls |

## Entwurf

### Datenbank (`supabase/migrations/039_erlaubte_adressen.sql`, idempotent wie die übrigen)
- `public.erlaubte_adressen(email text primary key, erlaubt_am timestamptz not null default now())`. Prüfung: `email = lower(btrim(email))`, enthält `@`. RLS an. Einzige Policy: `for select to supabase_auth_admin using (true)`. Diese Rolle umgeht RLS vermutlich nicht; ohne die Policy sähe der Hook keine Zeile und lehnte alle ab (Builder-Check, Muster aus Supabases Beispiel für rollenbasierte Rechte). Keine Policy für `anon`/`authenticated`; die Admin-Seite nutzt den Service-Schlüssel.
- `public.registrierung(id boolean primary key default true check (id), offen boolean not null default false)`, genau eine Zeile (`offen = false`). RLS an, dieselbe eine Policy für `supabase_auth_admin`.
- `public.registrierung_offen() returns boolean`: `stable`, `security definer`, `set search_path = ''`. Ausführbar für `anon` und `authenticated`, weil die Login-Seite entscheiden muss, ob sie „Registrieren“ zeigt. Gibt nur den einen Wahrheitswert preis.
- `public.hook_vor_neuem_konto(event jsonb) returns jsonb` (plpgsql, **ohne** `security definer`, H3). Ablauf: Ist `offen`, wird erlaubt. Sonst wird nur erlaubt, wenn `event->'user'->'app_metadata'->>'provider' = 'google'` **und** `lower(btrim(event->'user'->>'email'))` in der Liste steht. Alles andere wird abgelehnt mit `{"error":{"http_code":403,"message":"Diese Adresse ist nicht freigeschaltet."}}`, auch eine fehlende E-Mail (Telefon, anonym) und E-Mail + Passwort. Die Funktion selbst fängt keine Fehler ab. Annahme: Wirft sie einen Fehler, bricht Supabase die Neuanmeldung ab (Anti-Ziel 4; Prüfpunkt P5). Rechte nach H3, dazu `grant select on public.erlaubte_adressen, public.registrierung to supabase_auth_admin`.

### Einmalig im Dashboard (Nutzer-To-do, nach der Migration)
Authentication → Hooks (Bezeichnung kann abweichen) → „Before User Created“ → Typ Postgres → Schema `public`, Funktion `hook_vor_neuem_konto` → aktivieren. Erst danach wirkt die Liste. **Rückgängig:** Hook ausschalten, dann gilt alles wie heute.

### Website
- **`/admin/nutzer`:** Neuer Abschnitt „Erlaubte Adressen – wer sich neu anmelden darf“ über der Nutzertabelle.
  - Feld „E-Mail-Adresse des Google-Kontos“ + Knopf „Erlauben“.
  - Liste: Adresse, „erlaubt am“, Status „noch nicht angemeldet“ / „angemeldet am …“ (Abgleich mit der schon geladenen Nutzerliste), „Entfernen“.
  - Zeile „Neuanmeldung: nur erlaubte Adressen“ bzw. „offen für alle“ (nur Anzeige).
  - Hinweis „Neue Freunde“ wird zu drei Schritten: 1. Adresse oben erlauben, 2. bei Google als Testnutzer eintragen, 3. Link zur Website schicken.
  - Server-Actions `adresseErlauben`/`adresseEntfernen` in `actions.ts`: zuerst `aktuellerNutzer().admin` (sonst `notFound()`), dann Prüfung, dann `createAdminClient()`. Doppelte Adresse = freundliche Meldung, kein Fehler. Prüffunktion (normalisieren, Format) rein und testbar in `web/lib/nutzerliste.ts`.
  - **„Entfernen“ in der Liste sperrt nur künftige Neuanmeldungen** und löscht kein Konto. Konten löscht der Admin wie heute in der Nutzertabelle.
- **`/login`:** „Registrieren“ nur, wenn `registrierung_offen()` `true` liefert. Liefert der Aufruf einen Fehler (z. B. Migration fehlt), bleibt der Knopf verborgen. Der `signUp`-Code bleibt, damit „öffnen“ ohne Codeänderung geht. Meldung aus Ziel 3, wenn `signUp` mit der Hook-Ablehnung scheitert oder die Seite mit dem Fehlerkennzeichen geöffnet wird.
- **`/auth/callback`:** Kommt Google mit einer Hook-Ablehnung zurück (H5, D11), wird auf `/login?fehler=nicht_freigeschaltet` weitergeleitet. Andere Fehler bleiben ohne Kennzeichen wie heute. Nur Kennzeichen aus einer festen Liste weiterreichen, nie Fehlertexte oder Adressen. Supabase setzt den Fehler laut Quellcode in `?` **und** `#` und leitet auf `redirectTo` um, ersatzweise auf die Site-URL `/`; dort entfernt `web/proxy.ts:30` den `?`-Teil. Die Login-Seite liest deshalb auch den `#`-Teil, und `/` leitet ein `#`-Fehlerkennzeichen an `/login` weiter (Builder-Check).
- **`/datenschutz`:** ein Satz in einem eigenen Absatz: „Damit sich jemand neu anmelden kann, trägt der Betreiber vorher die E-Mail-Adresse in eine Liste erlaubter Adressen ein. Sie wird gelöscht, wenn er sie aus der Liste entfernt oder du dein Konto löschst, und ist nicht im Backup.“
- **Konto löschen** (`web/lib/nutzer-loeschen.ts`, `loescheNutzerMit`): löscht zusätzlich den Listeneintrag der Kontoadresse (Ziel 6).

### Privates Backup (`jobradar-privat/.github/workflows/backup.yml`)
`--exclude-table-data=public.erlaubte_adressen` ergänzen (Ziel 7). Commit und Push im privaten Repo nur per Klick-OK, vorher `git pull --rebase` (privat ist lokal vor- und nachlaufend).

### Doku
- `docs/anforderungen.md` 4.6 „Zugang“: Liste erlaubter Adressen statt „ohne Einladungsliste“. Backlog „E-Mail-Registrierung absichern“ als erledigt markieren.
- `ENTSCHEIDUNGEN.md`: Eintrag zu Q613–Q615.
- `README.md` Abschnitt Freunde: drei Schritte. Neuer Abschnitt „Anmeldung für alle öffnen“ mit Klickweg zum Wert `offen` und den Voraussetzungen („Confirm email“ an, Herkunft/Admin-Kategorien für normale Nutzer ausblenden, Google-App veröffentlichen).
- `docs/fragen-und-antworten.md`: Q600, Q611–Q615 neutral nachtragen.
- `STATUS.md`: Prüfpunkte unten und die Voraussetzungen fürs Öffnen.

## Prüfpunkte (nicht durch Doku belegt)
- **P1 (laut Quellcode geklärt, live bestätigen):** `auth.admin.createUser` löst den Hook nicht aus (supabase/auth `internal/api/admin.go` ruft ihn nicht auf). Die Live-Skripte mit Wegwerf-Konten (`tests/klick/cv_browser.py:51`, `tests/test_rls.py:64`, `tests/test_konto_loeschen.py:41`) laufen also weiter. Falls die Live-Probe das widerlegt: Die Skripte tragen ihre Wegwerf-Adresse vorher ein und entfernen sie danach.
- **P2 (teilweise geklärt):** Fehlercode und Text der Hook-Ablehnung bei `signUp` und bei der Google-Rückkehr. Erkennung über einen festen Fehlercode, falls vorhanden, sonst über den eigenen Meldungstext; per Live-Probe festlegen.
- **P3 (laut Quellcode geklärt, live bestätigen):** Die Google-Anmeldung eines bestehenden Kontos verknüpft nur und löst den Hook nicht aus (`internal/api/external.go` ruft ihn nur bei `targetUser == nil && inviteToken == ""`).
- **P4:** Genaue Beschriftung des Hook-Bereichs im Dashboard.
- **P5:** Wirft die Hook-Funktion einen Fehler, lehnt Supabase die Neuanmeldung ab (nicht ausdrücklich dokumentiert; live mit einer absichtlich kaputten Testfunktion nur prüfen, wenn das risikolos geht, sonst als Annahme benennen).

## Tests
- **SQL** `tests/sql/erlaubte_adressen.sql` (Wegwerf-PostgreSQL wie bei den übrigen SQL-Tests; Rolle `supabase_auth_admin` anlegen, falls das Grundgerüst sie nicht hat): Der Hook, **ausgeführt als `supabase_auth_admin` unter RLS**, erlaubt Google + gelistete Adresse (auch in anderer Schreibweise), lehnt ab: Google + ungelistet, E-Mail-Anbieter + gelistet, fehlende E-Mail. Bei `offen` erlaubt er alles. `anon`/`authenticated` dürfen die Tabellen nicht lesen und den Hook nicht ausführen; `registrierung_offen()` ist für `anon` ausführbar.
- **Website** (`node --test`, bestehendes Muster): Prüffunktion; die Actions prüfen den Admin zuerst; die Login-Seite blendet „Registrieren“ abhängig von `registrierung_offen` ein; Zuordnung der Ablehnung zur Meldung (`?` und `#`); der Callback reicht nur feste Kennzeichen weiter; Konto löschen entfernt den Listeneintrag.
- **Klicktest live** 🛑 (Klick-OK, nach Migration und Hook): `signUp` mit einer gelisteten **und** einer ungelisteten `@example.com`-Adresse wird abgewiesen (E-Mail-Anbieter; die Ablehnung kommt vor dem Anlegen, also geht keine Bestätigungsmail raus); Wegwerf-Konto per Admin-API anlegen klappt (P1); Admin-Anmeldung klappt (P3). Den Google-Erfolgsweg prüft der Nutzer optional mit einer eigenen, noch nicht registrierten Google-Adresse (Nutzer-To-do; danach „Entfernen“). Testeinträge danach löschen.

## Reihenfolge beim Ausrollen
1. PR mit Code + Migration-Datei, Merge nach Klick-OK. Ohne Migration bleibt „Registrieren“ verborgen (fail closed), sonst ändert sich nichts.
2. Migration 039 live einspielen (Nutzer, Klick-OK, Nachprüf-Abfrage wie üblich).
3. Erste eigene Adressen erlauben (falls schon ein Freund geplant ist), dann den Hook einschalten.
4. Live-Probe (P1–P3).

## Dem Bauenden überlassen
Genaue Benennung von Hilfsfunktionen, Platzierung im Layout nach Hauskomponenten, Teststruktur, Wortlaut der Statuszeile. Gmail-Besonderheiten (Punkte, `+`-Zusätze) werden nicht umgeschrieben; verglichen wird die exakte Adresse in Kleinbuchstaben. *(Claudes Entscheidung: einfach und vorhersehbar; Google meldet die Hauptadresse.)*
