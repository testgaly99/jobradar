# jobradar

jobradar holt jeden Tag die offenen Stellen von ausgewählten Unternehmen und zeigt sie auf einer privaten Website. Dort behältst du auch deine Bewerbungen im Blick.

**Kurz erklärt:** *GitHub* ist die Seite, auf der die Dateien dieses Projekts liegen (das *Repo*). *GitHub Actions* startet dort jeden Tag das Programm. *Supabase* ist die Datenbank mit Login. *Vercel* zeigt die Website im Netz.

## Was die Website kann

- **Stellen:** Alle offenen Stellen der Firmen aus `data/companies.csv`, mit Filtern und Suche. Jede Stelle hat eine Detailseite mit Steckbrief und der ganzen Anzeige.
- **Bewerbungen:** Du legst Bewerbungen aus einer Stelle an, per Link oder von Hand, und setzt den Stand (gemerkt, beworben, Gespräch …).
- **Board:** Unter „Bewerbungen“ ziehst du Karten zwischen den Spalten (Maus, Finger oder Tastatur über den Griff an der Karte). Nach jedem Verschieben kannst du es 8 Sekunden lang rückgängig machen. Ziehst du eine Karte auf die Archiv-Fläche, fragt ein Fenster nach dem Ergebnis (Zusage, Absage, Abgebrochen, Angebot abgelehnt); „Archiv anzeigen“ blendet sie wieder ein. Gespräche zählst du als Runde (R1–R4, „+ Runde“), dazu gibt es einen Kurzkommentar (bis 140 Zeichen). Die Karte zeigt Gehalt, Tage seit dem letzten Schritt, den nächsten Termin, Sterne und das Firmenlogo (oder den Anfangsbuchstaben).
- **Seitenfenster:** Ein Klick auf eine Karte öffnet die Bewerbung in einem Fenster neben dem Board. Schließen mit Esc, „Schließen“ oder Klick daneben. Ein direkter Link zeigt dieselbe Bewerbung als ganze Seite.
- **Diese Woche:** Ein Kasten mit den Terminen der Woche; erledigte Punkte hakst du ab.
- **Auswertung:** Ein eigener Reiter zeigt Gesprächsquote, Angebotsquote, Antwortzeit und Bewerbungen pro Woche. Bei weniger als 5 Bewerbungen steht dort „Noch zu wenig Daten“.
- **Filter ohne Knopf:** Auf „Stellen“ und „Bewerbungen“ wirken Filter sofort beim Auswählen. Nur Suche und Firma warten auf Enter oder „Suchen“. Die Stellen sortierst du nach Online seit, Firma, Titel oder Größe (im aktuellen Entwurf sortiert „Größe“ über alle Seiten und braucht dafür Migration `010_rankings.sql`).
- **Dokumente:** Lebenslauf und Anschreiben hochladen, jede Bewerbung merkt sich die benutzte Version.
- **Konto:** Deine Daten, deine Bewerbungen nach Stand, „Wichtige Punkte“ und Einstellungen für die Stellenliste.

## Stellenliste und Detailseite

- **Begriffe:** *Branche* ist die Art der Firma (z. B. Tech). *Funktion* ist die Rolle der Stelle (z. B. Engineering). *Online seit* filtert nach dem Tag, an dem die Stelle zum ersten Mal bei uns aufgetaucht ist. „Neu“ steht an Stellen, die höchstens 3 Tage alt sind. Die Größe ist nach Mitarbeitenden sortiert, das Level nennt die Jahre (z. B. „Junior (0–2 Jahre)“). Den Land-Filter gibt es erst nach Migration 005.
- **Merken:** Der Knopf „Merken“ legt aus einer Stelle direkt eine Bewerbung im Stand „gemerkt“ an, in der Liste und auf der Detailseite.
- **Steckbrief:** Oben auf der Detailseite stehen Erfahrung, Gehalt, Sprachen und Sicherheitsüberprüfung. Sie werden mit festen Regeln aus dem Anzeigentext gelesen, ohne KI, und können daher auch mal fehlen. Darunter folgt „Ganze Anzeige lesen“ in Abschnitten, dazu „Original-Anzeige“ und „Ich habe mich beworben“.
- **Kurzbeschreibung:** Die Zeile unter jeder Stelle in der Liste zeigt Angaben aus dem Steckbrief. Unter „Konto“ setzt du Häkchen, welche Angaben das sind (Sprachen sind standardmäßig aus).
- **Wichtige Punkte:** Unter „Konto“ trägst du bis zu 50 Begriffe ein. Sie werden in allen Anzeigen gelb markiert (ganze Wörter und Wortanfänge). *Warum:* So siehst du Dinge, die dir wichtig sind, sofort. Bei Bewerbungen bleibt die Anzeige gegliedert als Kopie erhalten, auch wenn die Stelle schließt.

## Login

Du meldest dich mit Google oder mit E-Mail und Passwort an. *Warum:* Deine Bewerbungen sind privat. Jeder Nutzer sieht nur seine eigenen Daten (das erzwingt die Datenbank selbst).

## Link einfügen

Klicke auf „Bewerbung anlegen“ und füge den Link einer Stellenanzeige ein. Die Seite erkennt Firma und Titel allein aus dem Link. Seiten wie LinkedIn oder Stepstone werden nie abgerufen (das wäre gegen deren Regeln). Wird nichts erkannt, trägst du Firma und Titel in zwei Feldern selbst ein.

Ins Feld „Anzeigentext (optional)“ kannst du den Text der Anzeige einfügen, z. B. am Handy. Er wird mit der Bewerbung gespeichert (höchstens 50.000 Zeichen). Das geht auch unter „Manuell anlegen“.

**LinkedIn:** Dort darf Jobradar die Anzeige nicht selbst abrufen. Drücke auf der LinkedIn-Anzeige Strg+A (alles markieren) und Strg+C (kopieren). Füge in Jobradar den Link ein und den kopierten Text in das Feld „Anzeigentext (optional)“. Trage Firma und Titel ein, wenn danach gefragt wird.

## Dokumente und Export

- Unter „Dokumente“ lädst du PDFs hoch. Sie liegen in Supabase Storage.
- Der Export-Knopf lädt alle deine Bewerbungen als eine CSV-Tabelle herunter, mit Kontakten und Interviews in der jeweiligen Zeile und klickbaren Links. Excel öffnet sie direkt. *Warum:* So hast du jederzeit eine eigene Kopie, ohne ein Programm zu brauchen.

## Gmail und Kalender (nur Admin, Einrichtung noch erforderlich)

Die Verbindung ergänzt Bewerbungsmails, Statuswechsel, Termine und nächste Schritte automatisch. Jede Änderung zeigt ihre Herkunft und kann rückgängig gemacht werden, solange du den Wert nicht selbst geändert hast. Ein eigener Kalender „Jobradar“ enthält Interviews und Aufgabenfristen; erkannt werden zusätzlich passende Termine im Hauptkalender. Vor einem Interview kommt ein Telegram-Link zur Vorbereitung. Die beiden Admin-Konten bleiben vollständig getrennt.

**Einrichtung erst nach Prüfung und Veröffentlichung des Google-Pakets:**

1. Claude prüft vorab Google-/Anthropic-Bedingungen, deaktivierte Claude-Modellverbesserung, Frankfurt als Funktionsregion und die Backup-Ausschlüsse. Mailtexte, Verbindungsdaten und Briefings dürfen nicht in das private Backup gelangen. Erst danach Migration **038** aus dem geprüften Stand im Supabase-SQL-Editor ausführen. **Warum:** Darin liegen die geschützten Maildaten und atomaren Änderungen. **Erfolg:** Die Migration läuft fehlerfrei; Claude prüft die Besitzertrennung mit künstlichen Konten.
2. Ein separates Google-Cloud-Projekt für Gmail und Kalender einrichten; Gmail API und Google Calendar API aktivieren. OAuth-Client „Webanwendung“, Rücksprungadresse `<Website-Adresse>/api/google/zurueck`, lokal nur `http://localhost:3002/api/google/zurueck`. Zustimmung „External“, gemäß aktueller Prüfung „In production“; die App bleibt unverifiziert. Nur diese Rechte: `openid`, `email`, `gmail.readonly`, `calendar.events.owned.readonly`, `calendar.app.created` (die drei API-Rechte mit Präfix `https://www.googleapis.com/auth/`). **Warum:** Das Login-Projekt bleibt getrennt; keine Kalenderlisten- oder Gmail-Schreibrechte. **Erfolg:** Die exakten Rücksprungadressen und fünf Rechte stehen beim Client.
3. Claude erstellt das RSA3072-Schlüsselpaar außerhalb des Repos und nennt die sicheren Eintragsorte. Vercel bekommt `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_TOKEN_PUBLIC_KEY` und einen zufälligen `GOOGLE_STATE_SECRET` (mindestens 32 Zeichen). Der private GitHub-Lauf bekommt ausschließlich dort den privaten Schlüssel `GOOGLE_TOKEN_PRIVATE_KEY`, dazu Client-ID/Secret und die bestehenden Supabase-/Claude-/Telegram-Einstellungen sowie `APP_URL`. Keine Schlüssel in Chat oder Git kopieren. **Warum:** Die Website kann gespeicherte Tokens nur verschließen. **Erfolg:** Alle Werte sind an ihren vorgesehenen Orten hinterlegt; kein privater Schlüssel liegt auf Vercel.
4. Claude richtet im privaten Repo `google.yml` mit Zeitplan `7 * * * *` ein, ohne überlappende Läufe. Der Vorlauf `python -m scraper.google_lauf --braucht-claude` liefert nur `0` oder `1`; Claude Code wird nur bei `1` installiert. **Warum:** Das spart private Actions-Minuten. **Erfolg:** Der genehmigte künstliche Handlauf enthält nur Zahlen im Protokoll und schickt die erwartete Nachricht an das richtige Konto. GitHub-Zeitpläne können sich verspäten.
5. Unter „Konto → Google (Gmail und Kalender)“ auf „Google verbinden“ klicken und das gewünschte Bewerbungspostfach auswählen. Bei der unverifizierten eigenen App zeigt Google gegebenenfalls „Erweitert → Weiter zu jobradar“. **Warum:** Dieser Schritt erteilt den Zugriff; das Leserecht gilt technisch für das ganze Postfach. **Erfolg:** Konto zeigt die richtige Adresse und nach dem privaten Lauf den letzten Abgleich; Testtermin und Telegram stimmen.

„Trennen“ lässt gespeicherte Mails erhalten; der nächste Lauf widerruft den Zugriff. Sofortiger Widerruf ist unter Google-Konto → Sicherheit → Verbindungen möglich. „Gespeicherte Mails löschen“ löscht nur die Kopien in Jobradar und verhindert deren erneutes Einlesen. Unter „Meine Daten exportieren → Google-Mails und Automatik exportieren“ erhältst du eine vollständige JSON-Datei, auch mit noch unzugeordneten Mails. Die normale Excel-Tabelle bleibt der Bewerbungsüberblick.

## Der tägliche Lauf

Jeden Tag um 04:00 UTC (5 Uhr im Winter, 6 Uhr im Sommer) startet in GitHub Actions „Täglicher Lauf“. Er ruft die Stellen ab, schreibt sie in Supabase und legt `data/bericht.md` ab (pro Firma: gefunden, gefiltert, neu, geschlossen, Fehler). Dieser tägliche Bericht-Commit hält das Repo aktiv, sonst schaltet GitHub nach 60 Tagen den Zeitplan ab.

Zeitbudget (Q448): Nach 75 Minuten startet der Lauf keine weitere Firma mehr, damit die gemeinsamen Schritte (KI, Nachrüsten, Bericht) sicher vor der 180-Minuten-Grenze laufen. Verschobene Firmen stehen nur als Anzahl im Bericht („Zeitbudget: N Firmen auf den nächsten Lauf verschoben“) und werden nicht geschlossen; die Startfirma wechselt täglich.

Von Hand starten: GitHub → Reiter „Actions“ → „Täglicher Lauf“ → „Run workflow“. Erfolg: nach ein paar Minuten steht ein grüner Haken da.

Stellen, die nicht mehr online sind, werden „geschlossen“. Gibt es dazu keine Bewerbung, wird der Text gelöscht und die Stelle ausgeblendet (es bleibt eine Mini-Notiz mit dem Erstdatum).

## Ein Unternehmen hinzufügen

Die Liste steht in `data/companies.csv` (eine Tabelle als Textdatei). Bearbeite sie nur direkt auf GitHub (Stift-Symbol), nicht in Excel: Excel macht aus dem Trennzeichen ein `;` und zerstört die Datei.

1. Öffne `data/companies.csv` auf GitHub und klicke auf das Stift-Symbol.
2. Kopiere eine Zeile, hänge sie unten an, ändere die Werte.
3. „Commit changes“. Der Eintrag gilt ab dem nächsten Lauf.

| Spalte | Bedeutung |
|---|---|
| `name` | Name des Unternehmens |
| `careers_url` | Link zur Karriereseite |
| `ats_typ` | Bewerbungssystem: `greenhouse`, `ashby`, `personio`, `recruitee` oder `sitemap`. Alles andere: `aktiv` auf `nein` setzen und Claude um einen Adapter bitten. |
| `ats_id` | Letzter Teil der Stellenseiten-Adresse, z. B. `helsing` bei `boards.greenhouse.io/helsing`. Bei `personio` der Teil vor `.jobs.personio.de` (z. B. `platoapp`), bei `recruitee` die ganze Adresse der Karriereseite ohne `https://` (z. B. `career.quantum-systems.com`), bei `sitemap` die Adresse der Sitemap, optional mit `#` und dem Pfad der Stellenseiten (z. B. `https://jobs.neura-robotics.com/sitemap.xml#/offer/`). `sitemap` ist für Firmen mit eigener Karriereseite ohne ATS: der Abruf liest die Sitemap und dann jede Stellenseite einzeln. |
| `groesse_klasse` | `<50`, `50–249`, `250–999` oder `1.000+` |
| `mitarbeitende_ca` | Ungefähre Zahl der Mitarbeitenden |
| `kategorie` | Kategorien aus `data/kategorien.md`, getrennt durch `;` |
| `hauptsitz` | Stadt |
| `aktiv` | `ja` = wird abgerufen, `nein` = übersprungen |
| `notiz` | Freitext |
| `website` | Startseite der Firma (optional) |
| `wikidata_id` | Wikidata-Kennung, z. B. `Q162222`. **Beim Kopieren einer Zeile leeren**: jede Kennung darf nur einmal vorkommen. |
| `quellen` | Herkunft, getrennt durch `;`. Von Hand eingetragene Firmen: `bestand`. |
| `status` | `aktiv`, wenn die Firma abgerufen werden soll |
| `status_grund` | Freitext, meist leer |

### Quelle der Karriereadressen aus der Mandantenliste

Teile der Boards bei Greenhouse, Ashby, Personio und Recruitee stammen aus dem Abgleich mit der offenen Liste
„StoreSignal ATS job boards directory“ ([storesignalhq/ats-job-boards](https://github.com/storesignalhq/ats-job-boards), CC BY 4.0). Jede
solche Korrekturzeile in `data/firmen_korrekturen.csv` nennt Quelle, Lizenz und Abrufdatum in der Spalte `quelle`.

## Datenbank einrichten (Migrationen 001–006)

Die Dateien in `supabase/migrations/` bauen die Tabellen und den Zugriffsschutz auf: `001_schema.sql` (Tabellen und Schutz), `002_facetten.sql` (Filterwerte), `003_bewerbung_eindeutig.sql` (keine doppelten Bewerbungen), `004_dokumente.sql` (Dokumente und Storage), `005_abschnitte_land.sql` (gegliederte Anzeige, Steckbrief, Land, Wichtige Punkte, Listen-Einstellungen, Admin-Kennzahlen). Ohne 005 fehlen diese Teile. `006_tracker.sql` (Runde, Kommentar, Firmenlogo und Rückgängig im Tracker) ist optional: Ohne 006 laufen Tracker und Website weiter, nur Runden, Kommentare und Logos bleiben ausgeblendet und „Rückgängig“ kann den Verlauf nicht aufräumen. Die Logos holt der tägliche Lauf von der Seite der Firma selbst.

1. Öffne Supabase → dein Projekt → „SQL Editor“.
2. Öffne die Datei auf deinem Rechner, kopiere den ganzen Inhalt, füge ihn ein und klicke „Run“. Immer in der Reihenfolge 001, 002, 003, 004, 005, 006.
3. Erfolg: unten steht „Success“. Die Dateien lassen sich ohne Schaden mehrfach ausführen.

## Backup und Wiederherstellung

Eine tägliche Kopie aller Daten liegt im privaten Repo `jobradar-privat` (*warum privat:* die Kopie enthält deine persönlichen Daten, dieses Repo ist öffentlich). Einrichtung und Wiederherstellung stehen in dessen `README.md`. Dokumente (PDFs) sind nicht im Backup: Behalte die Originale deiner Dokumente bei dir: Weder Export noch Backup enthalten die Dateien selbst, nur ihre Namen.

Sicherungen vor Migration 031 enthalten `portal_hinweis` und `gehalt_aktuell_vergleich`; vor dem Einspielen die zwei Spalten wieder anlegen oder die Spalten aus der Sicherung entfernen.

## Lokal starten

```powershell
cd web
npm install
npm run dev
```

Dann öffne http://localhost:3000. Dafür braucht `web/.env.local` die Werte `NEXT_PUBLIC_SUPABASE_URL` und `NEXT_PUBLIC_SUPABASE_ANON_KEY` (Supabase → Project Settings → API). *Warum:* So weiß die Seite, mit welcher Datenbank sie spricht.

Scraper und Tests:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
py -m scraper.run      # braucht .env mit SUPABASE_URL und SUPABASE_SERVICE_KEY
py -B -m pruefe_offline
cd web; npm test
```

## Prüfen ohne Zugangsdaten

Für Entwickler und KI-Agenten; du musst nichts davon regelmäßig selbst starten. Alle drei Wege lesen keine `.env`-Dateien und rufen nichts im Internet auf.

1. **Python:** im Projektordner `py -B -m pruefe_offline`. *Warum:* `tests/test_rls.py` lädt Zugangsdaten schon beim Import, `test_konto_loeschen.py` importiert es; ein bloßes `-m "not supabase"` verhindert das nicht. Der Befehl schließt beide Live-Dateien vor dem Import aus und sperrt während des Laufs `*.env*`, Python-Netz (requests, Sockets, DNS) und Prozessstarts; geerbte pytest-Optionen und Plugins sind aus. Gezielt: `py -B -m pruefe_offline tests/test_rankings.py` (auch `::Testname`), `-k rankings`, `--collect-only`; andere Optionen, Pfade außerhalb `tests/` und die Live-Dateien (auch über Hardlinks) werden abgewiesen. Erfolg: Exit-Code 0. Ein gesperrter Zugriff ist ein Fehler zum Untersuchen, kein Grund, Netz oder Zugangsdaten freizugeben. Kein Schutz gegen absichtlich bösartigen Code; bisher nur unter Windows ausgeführt.
2. **Website-Logik und Typen:** in `web/` `npm.cmd test` und `.\node_modules\.bin\tsc.cmd --noEmit --incremental false` (`npm.cmd`, weil PowerShell `npm.ps1` sperrt). Erfolg: beide Exit-Code 0. Das belegt keine echte Anmeldung oder Datenbankabschirmung.
3. **Build und Browser:** in `web/` `npm.cmd run pruefe:build` bzw. `npm.cmd run pruefe:browser` (erkennt der Launcher Python nicht: `-- --python <Pfad>` anhängen; nichts nachinstallieren). *Warum:* Ein normaler Next.js-Build lädt `.env`-Dateien automatisch; dieser Weg baut eine bereinigte Kopie im ignorierten Ordner `.pruefung/` mit künstlichen Einstellungen und gesperrtem Netz und prüft mit Chrome auf `localhost:3002` (1280/390 Pixel) Stellen, Rankings, Tracker, Dokumente, CSV-Export, Konto und Import-API mit künstlichen Diensten. Ein laufender fremder Server wird nicht gestoppt. Erfolg: Exit-Code 0.

Ergebnisse immer mit Code-Stand, Datum, Befehlen und Grenzen ins Agentenprotokoll (`docs/agenten-protokoll.md`). Die echte Datenbankabnahme (PostgreSQL/PostgREST) ist vorbereitet, aber nicht ausgeführt: [tests/sql/README.md](tests/sql/README.md). Automatisch unter Linux läuft dasselbe als Workflow `.github/workflows/codepruefung.yml`, sobald der Zweig hochgeladen ist.

## Freunde einladen

Neu anmelden kann sich nur, wessen Google-Adresse auf der Liste erlaubter Adressen steht. Solange die Google-App im Testmodus ist, muss die Adresse zusätzlich bei Google als Testnutzer eingetragen sein.

Einmalig vorab (nach Migration 039): Supabase Dashboard → Authentication → Hooks (Bezeichnung kann abweichen) → „Before User Created“ → Typ Postgres → Schema `public`, Funktion `hook_vor_neuem_konto` → aktivieren. *Warum:* Erst dieser Hook lehnt Neuanmeldungen ab, die nicht auf der Liste stehen; ohne ihn bleibt alles offen wie bisher. Erfolg: Der Hook steht als aktiv in der Liste, und eine nicht erlaubte Adresse sieht auf `/login` „Diese Adresse ist nicht freigeschaltet. Bitte frag den Betreiber.“ **Rückgängig:** Hook ausschalten, dann gilt alles wie vor der Liste.

1. Website → `/admin/nutzer` → Abschnitt „Erlaubte Adressen“ → E-Mail-Adresse des Google-Kontos eintragen → „Erlauben“. *Warum:* Nur Adressen auf der Liste können ein neues Konto anlegen. Erfolg: Die Adresse steht in der Liste mit „noch nicht angemeldet“.
2. Google Cloud Console → APIs & Dienste → OAuth-Zustimmungsbildschirm → Zielgruppe → Testnutzer → „Add users“ → dieselbe Gmail-Adresse eintragen und speichern. *Warum:* Google lässt im Testmodus nur eingetragene Adressen durch. Erfolg: Die Adresse steht in der Testnutzer-Liste.
3. Schicke dem Freund den Link zur Website. *Warum:* Er meldet sich dort selbst mit Google an. Seine Daten sind für dich unsichtbar. Erfolg: In der Liste steht „angemeldet am …“, und er taucht in der Nutzertabelle auf `/admin/nutzer` auf. Dort kannst du ihn mit „Entfernen“ samt allen Daten löschen.

„Entfernen“ in der Liste erlaubter Adressen sperrt nur künftige Neuanmeldungen und löscht kein Konto. Jeder Nutzer kann sein Konto selbst unter „Konto“ löschen; dabei verschwindet auch sein Listeneintrag. Dasselbe gilt, wenn du ein Konto als Admin mit „Entfernen“ in der Nutzertabelle löschst: Die Freigabe in der Liste wird mitgelöscht (Q637); der Freund muss danach neu erlaubt werden. Das Admin-Konto kann nicht gelöscht werden, weder dort noch auf der Admin-Seite. Was gespeichert wird, steht auf `/datenschutz`.

## Anmeldung für alle öffnen

Voraussetzungen vorher (sonst nicht öffnen): (a) Supabase → Authentication → Providers → Email → „Confirm email“ ist an (offener Prüfpunkt P12). *Warum:* Sonst könnte jemand eine fremde Adresse vorab mit eigenem Passwort registrieren und später in das Konto des echten Besitzers schauen. (b) Admin-Listen-Herkunft, Admin-Kategorien und Stöber-Rankings sind für normale Nutzer ausgeblendet. *Warum:* Diese Ansichten sind nur für den Admin gedacht. (c) Die Google-App ist veröffentlicht (nicht mehr im Testmodus). *Warum:* Im Testmodus kommen nur eingetragene Testnutzer hinein.

1. Supabase → Table Editor → Tabelle `registrierung` → die eine Zeile öffnen → Spalte `offen` auf `true` setzen → Save. *Warum:* Der Hook lässt dann jede Neuanmeldung zu, und der Knopf „Registrieren“ erscheint auf `/login`. Erfolg: Eine neue, nicht gelistete Adresse kann ein Konto anlegen; `/admin/nutzer` zeigt „offen für alle“.
2. Wieder schließen: `offen` zurück auf `false`. *Warum:* Dann gilt wieder nur die Liste. Erfolg: Eine nicht gelistete Adresse bekommt wieder „Diese Adresse ist nicht freigeschaltet.“ Bestehende Konten sind in beiden Fällen nicht betroffen.

## Vercel einrichten

*Warum:* Vercel stellt die Website unter einer festen Adresse ins Netz.

1. Auf vercel.com anmelden, „Add New → Project“, dieses Repo importieren.
2. Bei „Root Directory“ `web` eintragen (die Website liegt im Unterordner).
3. Unter „Environment Variables“ `NEXT_PUBLIC_SUPABASE_URL` und `NEXT_PUBLIC_SUPABASE_ANON_KEY` eintragen. Trage außerdem Server-Variablen ein, beide **ohne** `NEXT_PUBLIC_` am Anfang:
   - `SUPABASE_SERVICE_KEY`: der Secret Key aus Supabase → Project Settings → API Keys. *Warum:* Nur damit kann die Website ein Konto samt Daten löschen. Ohne `NEXT_PUBLIC_` bleibt er auf dem Server und gelangt nie in den Browser.
   - `ADMIN_EMAIL`: deine E-Mail-Adresse (mehrere durch Komma getrennt). *Warum:* Wer hier steht, sieht die Admin-Seite „Nutzer“. Das Admin-Konto lässt sich nicht löschen.
   - `IMPRESSUM_NAME`, `IMPRESSUM_STRASSE`, `IMPRESSUM_ORT` (PLZ und Ort), `IMPRESSUM_EMAIL`: deine Impressumsangaben. *Warum:* Die Stellenliste ist ohne Anmeldung lesbar, dafür braucht die Seite ein Impressum; die Angaben gehören nicht ins öffentliche Repo. Fehlt einer, steht auf `/impressum` „noch nicht eingerichtet“.


   Dann „Deploy“. Erfolg: Vercel zeigt eine Adresse, die Seite lädt. Dieselben zwei Variablen brauchst du auch in `web/.env.local`, wenn du lokal arbeitest.
4. Supabase → Authentication → URL Configuration: die Vercel-Adresse als „Site URL“ eintragen und unter „Redirect URLs“ `https://<deine-adresse>/**` hinzufügen. *Warum:* Sonst schickt dich der Login auf die falsche Seite zurück.
5. Der Google-Login braucht normalerweise nichts Neues, denn Supabases Rückruf-Adresse bleibt gleich. Nur wenn Google meckert: in der Google Cloud Console beim OAuth-Client prüfen, ob die Supabase-Adresse als „Authorized redirect URI“ steht.

## Wenn etwas nicht klappt

- **Die Seite lädt nicht oder meldet Datenbankfehler:** Supabase Free pausiert Projekte nach 7 Tagen ohne Zugriff. Der tägliche Lauf verhindert das normalerweise. Ist es doch passiert: supabase.com → Projekt → „Restore project“.
- **Nach dem Login landest du auf der falschen Seite oder bekommst einen Fehler:** Die Adresse fehlt in Supabase → Authentication → URL Configuration (Site URL und Redirect URLs, siehe „Vercel einrichten“).
- **Der Lauf ist rot:** GitHub → Actions → den roten Lauf öffnen und die Fehlermeldung lesen. Steht bei einer Firma ein Fehler in `data/bericht.md`, ist meist deren Karriereseite umgezogen oder die `ats_id` falsch. Die anderen Firmen laufen trotzdem. Sind die Zugangsdaten abgelaufen, erneuere die Secrets `SUPABASE_URL` und `SUPABASE_SERVICE_KEY` (GitHub → Settings → Secrets and variables → Actions).
- **Der Lauf startet nicht mehr von selbst:** Nach 60 Tagen ohne Aktivität schaltet GitHub Zeitpläne ab. Actions → „Täglicher Lauf“ → „Enable workflow“.

Die Projektregeln stehen in [CLAUDE.md](CLAUDE.md).
