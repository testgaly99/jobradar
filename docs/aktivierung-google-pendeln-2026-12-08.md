# Google, Pendeln und Bewerbungsabnahme – 08.12.2026

## Stand und Grenzen

Auftrag: bestehende Google-Anbindung starten, Pendelzeiten aktivieren und Bewerbungsfunktionen praktisch abnehmen. Google-Projekt und Schlüssel sind laut Nutzer noch nicht eingerichtet. Claude-Modellverbesserung ist ausgeschaltet und Vercel-Funktionsregion Frankfurt laut Nutzer bestätigt. Codex liest keine echten Postfächer, Lebensläufe, Tokens oder Live-Datenbank. Echte Verarbeitung erfolgt im vorgesehenen privaten GitHub-Lauf über Claude; keine Bewerbung wird automatisch abgesendet.

Privat lokal vorbereitet: `.github/workflows/google.yml`, `.github/workflows/pendelzeiten.yml`, Backup-Ausschlüsse und `werkzeuge/test_aktivierung.py`. Beide neuen Abläufe sind zunächst nur von Hand startbar. Vor dem ersten echten Lauf müssen Veröffentlichung und die Voraussetzungen unten abgeschlossen sein. Ein erfolgreicher Offline-Test bestätigt keine erfolgte Live-Aktivierung.

## Google einrichten

### 1. Separates Projekt und APIs

1. [Google Cloud: Projekt erstellen](https://console.cloud.google.com/projectcreate) öffnen. Mit dem eigenen Google-Konto anmelden, als Projektname beispielsweise `Jobradar Gmail Kalender` eintragen und **Erstellen** wählen. Das bestehende Projekt für die Website-Anmeldung behalten.
2. Oben das neue Projekt auswählen. **APIs & Dienste → Bibliothek → Gmail API → Aktivieren**; danach ebenso **Google Calendar API → Aktivieren**.
3. Keine Abrechnung, Kreditkarte oder kostenpflichtige Zusatzdienste einschalten. Falls Google eine Abrechnung verlangt, den konkreten Dialog klären.

Warum: Die Verbindung zum Bewerbungspostfach bleibt von der Website-Anmeldung getrennt. Erfolg: Das neue Projekt ist ausgewählt und beide APIs stehen unter **Aktivierte APIs und Dienste**. [Offizielle Anleitung](https://developers.google.com/workspace/guides/create-project).

### 2. Zustimmung und die fünf Rechte

1. **Google Auth Platform** öffnen (gegebenenfalls über **APIs & Dienste → OAuth-Zustimmungsbildschirm**), **Jetzt starten/Get started**. App-Name `Jobradar`, eigene Support-/Kontaktadresse ausschließlich in Google eintragen, Zielgruppe **Extern/External**.
2. Unter **Branding** die eigene Website und deren `/datenschutz` hinterlegen, soweit der Assistent sie verlangt. Keine Website-Adresse oder Kontoadresse ins öffentliche Repository schreiben.
3. Unter **Datenzugriff/Data Access → Bereiche hinzufügen oder entfernen/Add or remove scopes** genau diese Rechte eintragen:

   - `openid`
   - `email` (Google kann dies als `https://www.googleapis.com/auth/userinfo.email` anzeigen)
   - `https://www.googleapis.com/auth/gmail.readonly`
   - `https://www.googleapis.com/auth/calendar.events.owned.readonly`
   - `https://www.googleapis.com/auth/calendar.app.created`

4. Zum Einrichten dürfen die beiden eigenen Konten zunächst als Testnutzer hinterlegt werden. Vor dauerhafter Nutzung unter **Zielgruppe/Audience → App veröffentlichen/Publish app** auf **In production** umstellen. Dies ist der Google-Nutzungsmodus, keine Freigabe für weitere Jobradar-Nutzer und keine abgeschlossene Google-Verifizierung.

Warum: Die Website liest Gmail und den Hauptkalender; sie schreibt ausschließlich in ihren eigenen Kalender. Im Google-Testmodus laufen Refresh-Tokens bei diesen Rechten regelmäßig nach sieben Tagen ab; die Ausnahme für reine Anmelde-Rechte greift hier nicht. Für die kleine persönliche Nutzung beschreibt Google eine Ausnahme von der Verifizierung, Richtlinien und Warnbildschirm bleiben dennoch relevant. Erfolg: Fünf Rechte, keine Gmail-Schreibrechte und keine zusätzliche Kalenderlisten-Berechtigung. [OAuth/Token](https://developers.google.com/identity/protocols/oauth2#expiration), [persönliche Nutzung](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification#personal-use).

### 3. Web-Client und geschützte Einstellungen

1. **Clients → Client erstellen/Create client → Webanwendung/Web application**. Unter **Autorisierte Weiterleitungs-URIs** die eigene Website-Adresse mit `/api/google/zurueck` sowie `http://localhost:3002/api/google/zurueck` hinterlegen. Die Adresse muss exakt passen.
2. Client-ID und Client-Secret ausschließlich in den jeweiligen geschützten Einstellungen hinterlegen. Claude erzeugt das vorgesehene RSA3072-Schlüsselpaar außerhalb von Git und trägt die Werte mit dem Nutzer ein; keine Schlüssel im Chat oder Repository.

| Einstellung | Vercel | Privates GitHub-Repo |
|---|---|---|
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Ja | Ja |
| `GOOGLE_TOKEN_PUBLIC_KEY` | Ja | Nein |
| `GOOGLE_TOKEN_PRIVATE_KEY` | Nein | Ja |
| `GOOGLE_STATE_SECRET` (zufällig, mindestens 32 Zeichen) | Ja | Nein |
| `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` | Bestehende Konfiguration | Bestehende Secrets |
| `CLAUDE_CODE_OAUTH_TOKEN`, `TELEGRAM_BOT_TOKEN` | Für diesen Lauf nicht erforderlich | Ja |
| `APP_URL` (eigene Website-Adresse) | Für diesen Lauf nicht erforderlich | Ja, als Secret |

GitHub: privates Repo → **Settings → Secrets and variables → Actions → New repository secret**. Vercel: Projekt → **Settings → Environment Variables**. Anschließend Vercel neu bereitstellen, damit neue Werte wirksam werden. Die Chat-Nummer gehört je Admin zum richtigen Datensatz `admins.telegram_chat_id`; keine gemeinsame Ersatzadresse verwenden.

Warum: Die Website kann gespeicherte Google-Tokens nur verschließen; der private Hintergrundlauf kann sie öffnen. Erfolg: Der private Schlüssel liegt ausschließlich im privaten GitHub-Secret und nicht auf Vercel. Die tatsächlichen Werte werden durch Codex nicht eingesehen.

### 4. Veröffentlichung, Datenbank und echte Google-Probe

1. Claude prüft den aktuellen Google-Paketstand einschließlich Restbefunden P81 und veröffentlicht den genehmigten öffentlichen Code. Privaten Backup-Workflow mit den drei Ausschlüssen **vor** Migration 038 hochladen. Privaten Google-Workflow mit deaktiviertem Zeitplan ebenfalls hochladen.
2. Erst danach die geprüfte `supabase/migrations/038_google.sql` aus dem veröffentlichten Stand im Supabase-SQL-Editor ausführen. Claude prüft Schema und Datentrennung mit künstlichen Konten. 038 nicht aus einem älteren Zweig kopieren.
3. Auf der Website **Konto → Google (Gmail und Kalender) → Google verbinden**. Mit dem richtigen Bewerbungspostfach verbinden; die Warnung einer unverifizierten eigenen App nur für den selbst angelegten Client bestätigen.
4. Claude führt im privaten GitHub-Repo **Actions → Google-Abgleich → Run workflow** aus. Zuerst eine künstliche Bewerbung mit einer eigenen zweiten Testadresse zuordnen und eine klar benannte Test-Mail/Test-Einladung verwenden. Keine fremden echten Bewerbungen prüfen. Konto A darf niemals Konto B ändern.
5. Nutzer prüft Kalender **Jobradar** und den zugehörigen Telegram-Chat; Claude prüft ausschließlich die vereinbarten künstlichen Daten und bereinigten Zahlen. Prüfen: richtige Uhrzeit, kein doppelter Termin beim zweiten Lauf, „Rückgängig“ erhält spätere eigene Änderungen, Trennen funktioniert.
6. Erst nach bestandener Probe im privaten `google.yml` den vorbereiteten Zeitplan `7 * * * *` aktivieren. Vorher gemessene Actions-Minuten gegen das verfügbare private Kontingent prüfen; ein Stundenlauf bedeutet ungefähr 720 Starts je 30 Tage. Haiku-Aufrufe belasten das bestehende Claude-Abo, keine zusätzliche KI-API wird eingerichtet.

Erfolg: Konto zeigt letzte Synchronisation, künstliche Mail/Termin sind richtig zugeordnet, Kalender und Telegram stimmen, Konten bleiben getrennt. Ein grüner Workflow allein reicht nicht: der Runner meldet Fehler als Zahl und liefert absichtlich Exitcode 0.

Aktuelle Richtlinien: Google erlaubt Datenweitergabe nur im vorgesehenen Rahmen nutzersichtbarer Funktionen und mit Einwilligung; Training allgemeiner Modelle mit Workspace-Daten ist ausgeschlossen. Die bestätigte Claude-Einstellung bleibt daher Voraussetzung. Die Quellenkontrolle ist keine rechtliche Gesamtfreigabe für jeden Speicher-/Weitergabefall. [Google-Datenrichtlinie](https://developers.google.com/workspace/workspace-api-user-data-developer-policy), [Claude-Datennutzung](https://code.claude.com/docs/en/data-usage).

## Pendelzeiten aktivieren

1. Migrationen 033/036 sind laut dokumentierter Nutzerbestätigung bereits live; nicht erneut anfordern. Öffentlichen Pendel-Code auf `main` und privaten Workflow vor Veröffentlichung nochmals gegeneinander prüfen.
2. Den geprüften privaten `pendelzeiten.yml` zunächst ohne Zeitplan hochladen. **Actions → Pendelzeiten → Run workflow** lädt den Fahrplan und füllt den Haltestellenkatalog. Abfragen laufen auf GitHub, nicht vom Nutzer-PC. Claude darf Laufzeit und Zahlen prüfen; Codex liest keine privaten Starts oder Firmen.
3. Website → **Konto → Pendeln**: Start-Haltestelle suchen, auswählen, Fußweg eintragen und speichern. Keine Wohnadresse angeben. Erfolg: Die Haltestelle bleibt nach Neuladen ausgewählt.
4. Pendelzeiten noch einmal von Hand ausführen. Claude prüft Laufzeit, Büro-Trefferquote und fünf Fahrzeiten gegen die öffentliche Fahrplanauskunft (Ziel ±10 Minuten), einschließlich einer S-/Regionalbahn-Verbindung. Feed-Abdeckung und Elternhaltestellen sind erst damit praktisch abgenommen; unbekannte Zeiten bleiben sichtbar.
5. Prüfen, dass `daten/pendeln/nominatim.sqlite` ausschließlich im privaten Repo dauerhaft gespeichert wird. Der Actions-Cache enthält nur Fahrplan/Download-Marker. Erst dann den vorbereiteten täglichen Zeitplan `30 10 * * *` aktivieren.

Der öffentliche Nominatim-Dienst ist begrenzt: periodische Abfragen höchstens vier pro Minute, einzeln und auf einer Maschine, Ergebnisse dauerhaft merken, Betreiber wechselbar. Der Code hält 15 Sekunden Abstand; der private Cache verhindert wiederholte identische Abfragen. Dies ersetzt nicht die Abnahme des tatsächlichen Umfangs. [Nominatim-Nutzungsregeln](https://operations.osmfoundation.org/policies/nominatim/).

Quellenprüfung 08.12.: gtfs.de nennt für `nv_free` rund 339 MB, DELFI als Grundlage, CC BY 4.0; die kostenlosen Feeds decken jeweils die nächsten 30 Tage ab. Kein großes ZIP auf den Nutzer-PC geladen; echte Downloadbarkeit, tatsächliche Fahrplangültigkeit und Linienabdeckung bleiben im ersten GitHub-Lauf zu prüfen. [Feed](https://gtfs.de/de/feeds/de_nv/), [Abdeckung](https://gtfs.de/de/feeds/), [Lizenz](https://creativecommons.org/licenses/by/4.0/).

## Praktische Bewerbungsabnahme

Lokal geprüft wird die echte Weboberfläche im Produktionsbau mit vollständig künstlichen Antworten, bei Desktop-/Handybreite. Dazu gehören Vorbereitung und Dateien, Konto-Merker, Status und Verlauf, Import/Dublettenschutz, Fehlermeldungen, fremde Konten, Erinnerungen, Google und Pendel-Einstellungen. Testergebnisse und genaue Grenzen stehen im Agentenprotokoll.

Für die echte Schlussabnahme bleiben getrennt:

- CV-Abgleich mit künstlichem Konto/CV und echten Speicher-/Anmeldeschritten durch Claude; echte Admin-Farben prüft der Nutzer selbst.
- Originalstellen-Suche mit fünf vom Nutzer ausgewählten Portal-Adressen; keine Portaltexte oder LinkedIn-Seiten abrufen.
- Auf ausdrücklich freigegebenen Arbeitgeberformularen Ausfüllhilfe einschließlich Dateien prüfen, ausschließlich mit künstlichen Daten und ohne Absenden. Datei-Auswahl kann bereits einen Upload auslösen. Nicht allein aus DOM-Tests eine Freigabe behaupten.
- Workday und SmartRecruiters bleiben gemäß bestehender Entscheidung gesperrt; deren eigene Ausfüllhilfen können manuell genutzt werden.
- Nachfass-/Angebotserinnerung und Telegram-Digest mit künstlicher Bewerbung/zugeordnetem Testchat prüfen; Telegram-Einrichtung ist noch nicht bestätigt.

Keine dieser ausstehenden echten Proben gilt durch die lokale Prüfung als bestanden.
