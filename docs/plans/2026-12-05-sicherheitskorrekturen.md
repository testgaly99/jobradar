# Sicherheitskorrekturen und unabhängige Prüfung – 05.12.2026

Direkter Nutzerauftrag: „Ich möchte, dass du alle Sicherheitsprobleme aus Claudes Sicherheitsprüfung behebst und dann eine unabhängige Prüfung durchführst“. Lokale Umsetzung autorisiert; bestehende Claude-Änderungen ausdrücklich zur Übernahme freigegeben. Keine Veröffentlichung, Live-Migration, Geheimnisse oder persönlichen Daten. Berichtsdetails bleiben privat; hier nur technische Maßnahmen ohne private Angaben.

1. M1: Vertrauensgrenze der Einrichtungsübernahme korrigieren, vertrauenswürdige Prüfquelle und geprüften Commit festlegen.
2. M2: Erweiterung nur nach echtem Klick ausfüllen und Dateien getrennt freigeben, Mandantenbindung prüfen.
3. M3: Q541 erhalten (alle Konten), Pendelarbeit begrenzen und Admins priorisieren.
4. N1–N11: Datenbanklimits und Rechte, vollständiger Export, Abfragegrenzen, Texte ohne persönliche URL-Parameter, Lieferkette, CV-Validierung, Probe-Auslöser, Titelprüfung, private Geodaten und Download-/Skill-Grenzen.
5. Ältere Befunde anhand des aktuellen Codes abgleichen; technische Lücken beheben, bereits bewusst entschiedene Kontoeinstellungen gesondert aufführen.
6. Offline-Regressionen, Typprüfung, Produktionsbau und passende Browserprüfung; anschließend eigenständige Nachprüfung der Vertrauensgrenzen und gegenseitige Prüfung der Änderungen.
7. Ergebnis, Befundstatus, Nachweise und noch erforderliche Konto-/Veröffentlichungsschritte dokumentieren. 🛑 Vor Push/Merge/Live-Migration/echten Läufen.

Stand: lokale Codekorrekturen und unabhängige Gegenprüfungen abgeschlossen. Python-/Websuiten, Typprüfung, isolierter Bau und Chrome-Klicktests grün; SQL in neuer künstlicher PostgreSQL-Instanz ausgeführt. Vorhandener Playwright-Node genügt, keine Installation. Prüfzahlen/Befehle im Agentenprotokoll, privater Ergebnisbericht `.pruefung/sicherheitsnachpruefung-2026-12-05.md`. Keine Live-Sicherheit aus lokalen Testergebnissen ableiten.

| Befund | Lokale Maßnahme / verbleibender Schritt |
|---|---|
| M1 | Datenpfade und Dateimodus in Shell vor fremdem Code/Secrets prüfen; Tests und Validator aus festem main-Stand; Merge auf geprüften SHA begrenzen. |
| M2 | Profil und Dateien getrennt per echtem Klick und nativem Bestätigungsdialog; keine Profil-E-Mail vor Freigabe im Seiten-DOM; Mandanten-/Frame-Bindung verstärkt. Breite Hostberechtigung bleibt dokumentiert. |
| M3 | Alle Konten bleiben zugelassen. Höchstens fünf Starts, Adminpriorität, tägliche Rotation und kooperative Zeitbudgets. Äußerer privater Workflow-Timeout bleibt nötig. |
| N1 | Konto-Merker auf 500 begrenzen, bestehender Upsert am Limit bleibt möglich (033). |
| N2 | Export um Pendeln/Erinnerungen ergänzen, vollständig paginieren. Unabhängig entdeckte CV-Exportkappung ebenfalls beheben; private Exporte ohne Cache. |
| N3 | 032/033 vor gezielten Grants auch authenticated entziehen; 037 widerruft überbreite Alt-Sonderrechte. |
| N4 | Pendel-RPC inlinefähig, Eingabeprüfung getrennt; tatsächlicher PostgreSQL-Plan vor LIMIT geprüft. |
| N5 | Mail-Aufträge und ältere Anschreiben-Aufträge per Zwischenablage, ohne persönliche URL-Parameter. |
| N6 | Fremde npm-Installationsskripte deaktiviert, eigene Asset-Erzeugung explizit; npm in Dependabot aufgenommen. **Fortsetzung 05.12.: GitHub-Warnungen und Sicherheitsupdate-Vorschläge beider bekannter Repos tatsächlich aktiviert und bestätigt.** Vollständiger aktueller Advisoryscan/frische Installation weiter gesondert prüfen. |
| N7 | Begründung im Servervalidator auf 500 Zeichen; 037 erzwingt zusätzlich Datenbankgrenzen bei Direktzugriff, Altzeilen bleiben lesbar. |
| N8 | Probe-Workflows nur manuell aus main; kein Push-/Jahres-Cron. Offene Groq-v3-Probe bleibt möglich, echte Ausführung weiter gesondert. |
| N9 | Titel/Firma begrenzt, auffällige Bündel unklar; Firmen strikt getrennt, sodass die Heuristik keine Querfirmen-Garantie ersetzen muss. |
| N10 | Private Firmen nicht extern geokodieren; vorhandene Koordinaten bleiben verwendbar. |
| N11 | GTFS komprimiert und zeilenweise begrenzt, Transfer-/Rechenbudget; unsichere Upstream-Installations-/Scan-Anleitungen aus den Projektskills entfernt. |

Zusätzlich aus älteren Befunden: Schutzheader und Detail-Linkfilter; gepinnte Netzwerkziele in Web-/Scraper-/Browserpfaden, WebSockets/ServiceWorker und nicht lesende Browseranfragen blockiert. Robots-Umleitungen im Website-Einzelabruf sind keine stillschweigende Freigabe. Unabhängig gefundene asynchrone HTTP-Fehler und Stream-Lebenszyklen ebenfalls abgesichert.

**Fortsetzung Kontoschutz 05.12.:** Dependabot in beiden bekannten Repos aktiviert und bestätigt, aktuell keine offenen indexierten Abhängigkeitswarnungen. CodeQL-Standard im öffentlichen Repo aktiviert und erster Lauf erfolgreich; die zehn Warnungen zum veröffentlichten Stand unabhängig geprüft: SSRF bereits lokal korrigiert, drei kontextuelle Produktfehlalarme, sechs Test-/Attrappenstellen. Keine Warnungen geschlossen; neue lokale Codeprüfung nach Veröffentlichung erforderlich. `main` noch ungeschützt, direkte tägliche Daten-Commits vor einer PR-Pflicht berücksichtigen. Keine kostenpflichtige CodeQL-Aktivierung im privaten Repo.

**Abweichungen/Restgrenzen:** außer den ausdrücklich oben bestätigten Dependabot-/öffentlichen CodeQL-Einstellungen keine weiteren Kontoeinstellungen und keine Live-Datenbank verändert; keine neue Registrierungspolitik, keine Backup-Verschlüsselung ohne Wiederherstellungsschlüssel. Keine echte Supabase-, Vercel- oder Anbieterprobe, keine frische Paketinstallation. Bestehende Stopps und Nutzerentscheidungen bleiben erhalten. Anleitung für Veröffentlichung/Migration/Erweiterung und Kontoschutz im lokalen Bericht; bis dahin keine Wirksamkeit auf der veröffentlichten Website behaupten.
