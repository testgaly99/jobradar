# Verbindliche Projektübergabe – Linksammlung Teil C

Stand 06.12.2026 22:25 Europe/Berlin, Codex; Zweig `linksammlung-c`, Basis `6e80a11`.

## 1. The Goal
Freigegebene Tasks 5–9 nach Plan `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md`, Nachtrag Q602/Q604/Q622. Nutzer „Weiter“ hebt Codex-Pause auf. Nur lokale Umsetzung bis Halt C; Halt B bleibt separat. Keine echten Daten, Umgebungsdateien, Live-Abrufe, Pushes oder Live-Migrationen.

## 2. Where We Are Right Now
Task 6 ac45cf7 und Task 8 503f40c gesichert (Offline-Suiten grün). Task 5 gebaut: Marken-/Karriere-Hosts mit Firmenbezug; fremdes Impressum verwirft Treffer, bestehende Sperren bleiben. Erste Gesamtsuite fand Überschreitung der 25-Seiten-Grenze → gemeinsames Budget korrigiert; alte Endungsprüfung auf unveränderte Basissuche begrenzt, weil freigegebener Task 5 die Erweiterung ausdrücklich verlangt. Task 7 vorbereitet, Tests zuerst rot. Grundlage 6e80a11; Claudes Browserfehler bleibt getrennt.

## 3. Files Being Worked On
Geplant: `scraper/einrichtung.py`, `scraper/db.py`, `scraper/karriere_suche.py`, passende Tests, `supabase/migrations/040_diagnose_anbieter.sql`, `tests/sql/diagnose_anbieter.sql`; Admin-Firmenstand und zwei Workflows nach Tasks 6/8/5. Fortschritt lokal `.superpowers/sdd/2026-12-04-linksammlung-pruefung/progress.md` (nie löschen/committen). Andere Pakete/Claude-Stand im Hauptordner `jobradar-entwurf/HANDOFF.md`.

## 4. What Changed
Isolierter Zweig/Worktree angelegt. Übernommene ältere Übergabe wortgleich in `docs/handoff-archiv.md` gesichert. Plan/Design/Anforderungen gelesen; Ausführung mit executing-plans/TDD und unabhängiger Abschlussprüfung.

## 5. What Was Tried and Failed
Graphify aus Hauptprojekt erfolgreich abgefragt (vor neuen Quellen). Erstaufruf im Elternordner fand keine Karte. pytest-Tempverzeichnis nicht zugänglich → TEMP/TMP auf eigene `.pruefung/tmp`. initdb scheiterte am Sandbox-Token → genehmigte rein lokale künstliche SQL-Probe außerhalb Sandbox erfolgreich, Testserver wieder gestoppt. Tests ausschließlich `pruefe_offline`, Python312 direkt; Node über PowerShell. Kein rekursives Entfernen von Worktrees/Verknüpfungen.

## 6. What Comes Next
Task 6 Diagnose + Anbietererkennung, dann Task 8 Websuche, Task 5 Suchregeln, Task 7 Admin-Übersicht, Task 9 Workflows. Code/Tests/Doku vollständig, SQL künstlich lokal prüfen, Web offline prüfen und Browser-Port 3002 mit Claude koordinieren. Halt C vor Veröffentlichung und erstem echten Lauf; kein Zeitplan vor separater Freigabe. Task 9 privater Workflow nur generisch, keine privaten Kataloge/Backups lesen.
