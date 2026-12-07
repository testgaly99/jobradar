# Verbindliche Projektübergabe – Linksammlung Teil C

Stand 07.12.2026 07:45 Europe/Berlin, Codex; Zweig `linksammlung-c`, Basis `6e80a11`.

## 1. The Goal
Freigegebene Tasks 5–9 nach Plan `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md`, Nachtrag Q602/Q604/Q622. Nutzer „Weiter“ hebt Codex-Pause auf. Nur lokale Umsetzung bis Halt C; Halt B bleibt separat. Keine echten Daten, Umgebungsdateien, Live-Abrufe, Pushes oder Live-Migrationen.

## 2. Where We Are Right Now
Tasks 6 ac45cf7, 8 503f40c, 5 f818206 gesichert. Task 7/9 gebaut; private Workflowdatei allein lokal in f98d541 gesichert. Unabhängiger Abschlussreview am 07.12. fand sieben wichtige Fehler (darunter private/öffentliche Namenskollisionen); alle mit Regressionen behoben. Öffentliche DB-Diagnosen nur für bestätigte Herkunft datei; Quellenbeleg tatsächlich abrufen/Link prüfen; negative Suchversuche je URL/Suchversion merken; ursprüngliche Hostsperren dauerhaft beibehalten; geratene Firmen-Domains brauchen Rückverweis und erfolgreiche Stellenprobe. 040 erweitert dafür die weiterhin admin-exklusive Tabelle um Suchmetadaten, Diagnose darf beim Löschen leer werden, Metadaten bleiben.

Backend-Gesamtsuite und erweiterte künstliche SQL-Probe grün. Websuite/Typen/Produktionsbau und gezielte Firmenstand-Klicktests bei 1280/390 px grün (Zahlen Agentenprotokoll). Alter Gesamtlauf scheiterte an Q625; **Q625 nun ausdrücklich freigegeben laut aktuellem Nutzerprotokoll im Hauptordner**. Korrektur same-origin im eigenen Zweig aufgenommen: neuer Ohne-JavaScript-Test auf altem Bau rot (Origin null), jetzt frischer Gesamtbau/Klicklauf. Keine Veröffentlichung/Live-Aktion.

## 3. Files Being Worked On
Geplant: `scraper/einrichtung.py`, `scraper/db.py`, `scraper/karriere_suche.py`, passende Tests, `supabase/migrations/040_diagnose_anbieter.sql`, `tests/sql/diagnose_anbieter.sql`; Admin-Firmenstand und zwei Workflows nach Tasks 6/8/5. Fortschritt lokal `.superpowers/sdd/2026-12-04-linksammlung-pruefung/progress.md` (nie löschen/committen). Andere Pakete/Claude-Stand im Hauptordner `jobradar-entwurf/HANDOFF.md`.

## 4. What Changed
Isolierter Zweig/Worktree angelegt. Übernommene ältere Übergabe wortgleich in `docs/handoff-archiv.md` gesichert. Plan/Design/Anforderungen gelesen; Ausführung mit executing-plans/TDD und unabhängiger Abschlussprüfung.

## 5. What Was Tried and Failed
Graphify neu erstellt, nach letzten Änderungen nochmals aktualisieren. pytest-Tempverzeichnis nicht zugänglich → TEMP/TMP auf eigene `.pruefung/tmp`. initdb scheiterte am Sandbox-Token → genehmigte künstliche SQL-Probe außerhalb Sandbox; unter Build-Last einmal Startlimit 40 s überschritten, mit 120 s grün, Testserver gestoppt. PowerShell-stdin beschädigte neue Dokuzusätze; UTF-8-Korrektur erfolgt. Prüflogs in PowerShell UTF-16. Erstes Reviewergebnis scheiterte am Nutzungslimit; erneute unabhängige Prüfung erfolgreich, Korrekturen durch Regressionen abgenommen (keine zweite Reviewrunde). Keine rekursiven Löschungen, kein Live-Zugriff.

## 6. What Comes Next
Gesamtbrowserlauf einschließlich Q625 abwarten, Codekarte/Sperrprüfung und Doku abschließen, lokale Commits für Korrekturen/Tasks 7/9 sichern, Hauptordner knapp auf diese Übergabe verweisen. Dann Halt C: vor Veröffentlichung unabhängige Claude-Übernahmeprüfung; Nutzer spielt 035 vor 040 aus veröffentlichtem Stand ein; erster öffentlicher und privater Actions-Handlauf mit gesonderter Freigabe, Claude prüft CSV-Vorschlag und fünf Firmen. Kein Zeitplan/Push/Merge/Live-Einspielen durch Codex. Echte Treffergüte/PostgREST/Anbieter/Telegram/Actions weiterhin ungeprüft.
