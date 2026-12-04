# Verbindliche Projektübergabe – Worktree Linksammlung

Stand: 2026-12-04 19:34 Europe/Berlin. Zweig `linksammlung`, letzter Agent Codex. Basis `main` 74ed6ac, Spec/Plan 433b6d9, Task 1 286c3ed. Diese Übergabe betrifft nur diesen Worktree; andere Pakete stehen in `../../HANDOFF.md` des Hauptcheckouts.

## 1. The Goal

Warteschlange Nr. 15, Teil B der Linksammlung: neue Ausgaben markieren, monatlich über Claude-Websuche prüfen, privaten Workflow vorbereiten. Q521: Nutzer antwortete „okay“ auf Tasks 2–4 bis Halt B. Design `docs/superpowers/specs/2026-12-04-linksammlung-pruefung-design.md`, Plan `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md`; Spec und Rulings 1–4 im lokalen Fortschrittsbuch haben Vorrang. Keine echten Abfragen, Umgebungsdateien, Live-Daten, Pushes oder Veröffentlichungen. Keine privaten Katalogtitel in öffentlichen Dateien. Teil C (Tasks 5–9) nicht starten.

## 2. Where We Are Right Now

Task 1 durch Claude geprüft (Approved). Task 2 gebaut: Markierung, Sortierung, erneutes Einfügen, Rückfall bei fehlendem 035; Markierungstest zuerst rot, jetzt grün. Webtests/Typprüfung und isolierter Produktionsbau grün. Vollständiger Browserlauf zunächst an `ERR_NETWORK_IO_SUSPENDED` abgebrochen; Wiederholung auf demselben fertigen Bau bei 1280/390 px erfolgreich (Exit 0). Gezielte Sicht-/Kontrastprobe in hell/dunkel bei beiden Breiten grün; Screenshots visuell geprüft, kein Überlauf.
Task 3 unter fa1cc16 gebaut: validierter Monatslauf, nur WebSearch, JSON-Block mit Sources lesbar, atomarer Schreib-RPC in 035. Neue Tests zuerst rot, volle Python-Suite grün. SQL mit neuer lokaler Wegwerf-Instanz grün (035 zweimal, Rollenrechte, Zuordnungserhalt, atomarer Rollback; Gegenprobe mit offener RPC-Berechtigung rot); alle gestarteten SQL-Server gestoppt. Schema war künstliches Minimal-Skelett, nicht alle Altmigrationen.
Task 4: privater Workflow/Katalog lokal unter 8c3827a committet; YAML-/Rechte-/Pfadprüfung grün. Kein Push. Task 2 unter 3be1eb7 committet. Task 3 fa1cc16 committet, einschließlich Task-2-Dokumentation. Prüfungen und Codekarte abgeschlossen. Tests mit Zahlen ausschließlich im Agentenprotokoll nachführen.

## 3. Files Being Worked On

- `web/lib/linksammlung.ts`, `web/tests/linksammlung.test.ts`: Funddatum gegen eigene gespeicherte Ausgabe.
- `web/app/admin/ranglisten/page.tsx`, `web/app/stil/utilitaer.css`: Anzeige mit bestehenden Hinweisfarben, Rückfall bei 42703/PGRST204.
- `web/scripts/offline/antworten.cjs`, `web/scripts/offline/browser.py`: künstliche Markierungen, bereits aktualisierte Ausgabe, fehlende Migration.
- `scraper/linksammlung.py`, `tests/test_linksammlung.py`: Antwortgrenzen, Katalog, Titeljahr, Telegram und atomarer Lauf.
- `scraper/claude_cli.py`, `tests/test_claude_cli.py`: WebSearch-Schalter; erster JSON-Block vor Sources. Bestehende CV-Aufrufer behalten Dateizugriff ohne Websuche.
- `scraper/db.py`, `supabase/migrations/035_linksammlung.sql`, `tests/sql/linksammlung.sql`, `tests/sql/README.md`: Batch-RPC plus Einzelhelfer, Rechte und Rollback.
- `../../../jobradar-privat/.github/workflows/linksammlung.yml`, `../../../jobradar-privat/docs-privat/linksammlung-katalog.json`, `../../../jobradar-privat/docs-privat/linksammlung-plan.md`: nur privat, Commit 8c3827a, kein Push.
- `docs/STATUS.md`, `docs/ENTSCHEIDUNGEN.md`, `docs/fragen-und-antworten.md`, `docs/codex-warteschlange.md`, Plan und Agentenprotokoll: Übergabe/Abnahmen.
- `.superpowers/sdd/2026-12-04-linksammlung-pruefung/progress.md`: je Task Commits nachtragen; niemals committen/löschen.

## 4. What Changed

Gelb vor Grau; Datum derselben Liste am/seit Fund genügt. Bestehende Hinweisfarben nach Modern Web Guidance, keine neue Komponente oder Abhängigkeit. Ohne 035 einmal mit alten Spalten laden. Monatslauf prüft die komplette Antwort, bewahrt Nummern und ersetzt nur die erste Jahreszahl im Titel. Neue Kataloglinks ausschließlich als Stöberlinks. Telegram optional; Versandfehler nach erfolgreichem Speichern macht den Lauf rot, Daten bleiben gespeichert.
Planergänzung aus Spec §5: `aktualisiere_linksammlung(jsonb,jsonb)` in 035 und `db.schreibe_linksammlung` statt einzelner HTTP-Schreibschritte; dadurch eine Transaktion. Einzelhelfer bleiben verfügbar. 035 ist weiterhin nur eine lokale Datei, nicht live eingespielt.

## 5. What Was Tried and Failed

- py-Launcher findet im Sandboxkonto keine Installation → explizit `C:/Users/markg/AppData/Local/Programs/Python/Python312/python.exe`.
- pytest-Cache/Standard-Temp mit fremdem Eigentümer → `PYTEST_DEBUG_TEMPROOT=<Worktree>/.pruefung`, vorhandener Offline-Prüfer, Cache aus.
- Relativer oder rückwärts geschriebenen NODE_OPTIONS-Pfad scheiterte in Unterprozessen → absolute Vorwärts-Slashes mit Anführungszeichen. Keine Änderung am Produkt nötig.
- Dynamisch zusammengesetztes Supabase-Select verursachte erst im isolierten Build GenericStringError → statische Spaltenliste, Rückfalldaten mit null-Feldern.
- SQL-initdb scheitert am eingeschränkten Sandbox-Token → nur lokale Wegwerf-Prüfung mit Eskalation. pg_ctl-Ausgabepipe blockierte → Datei statt Pipe; erster Testserver gezielt gestoppt. Escape-Fehler im künstlichen Schema korrigiert, abschließende Probe grün.
- Erste Graphabfrage aus falschem cwd → Hauptcheckout-Karte erfolgreich abgefragt; abschließend nach Staging im Worktree neu erstellt. `git -c core.excludesFile=NUL` funktioniert hier nicht → ohne diese Option stagen, ungefährliche Ignore-Zugriffswarnung. Commit-Hook ruft py auf und scheitert im Sandboxkonto → lokale öffentliche Commits mit aktivem Hook außerhalb der Sandbox; kein Umgehen der Sperre.
- PowerShell-Pipe zunächst ASCII → Dokumentnachträge korrigiert, künftig OutputEncoding UTF-8. Browserunterbrechung wie oben nicht als Produktfehler gewertet, Wiederholung erfolgreich abgeschlossen.

## 6. What Comes Next

1. **Claude-Prüfung:** Task 2 `3be1eb7`, Task 3 `fa1cc16` (einschließlich Erweiterung 035), Task 4 privat `8c3827a` unabhängig prüfen. Ergebnisse im lokalen Fortschrittsbuch festhalten. Der öffentliche Abschlussnachtrag enthält nur Dokumentation.
2. **Lokale Prüfungen abgeschlossen:** Produktionsbau, Python-/Webtests, Typprüfung, vollständiger Browserlauf und Sicht-/Kontrastprobe grün. Graphify im Worktree neu erstellt; neue Quellen enthalten, Prüfungen gegen Inhaltsprüfsummen grün. Keine lokalen SQL-/Web-Testserver weiter aktiv.
3. **Root-Übergabe:** Im Hauptcheckout wurden nur der Codex-Wiederaufnahmeblock in HANDOFF und Q521 ergänzt/aktualisiert. Diese beiden Nachträge bleiben dort uncommittet; keine Phase-5-Datei angefasst oder gestaged. Die dortige Warteschlange bleibt Claudes Datei; der aktuelle Nr.-15-Halt steht hier und in der Warteschlange dieses Worktrees.
4. **Halt B:** Claude prüft jeden Codex-Task. Veröffentlichung von Tasks 1–3 als PR und Merge nur nach Klick-OK; danach Nutzer spielt 035 ein. Privaten Workflow nur mit eigener Push-Freigabe hochladen, ersten echten Lauf von Hand durch Claude/Nutzer prüfen. Telegram erst nach To-do 42. Keine Tasks 5–9 ohne neue Freigabe.

`web/node_modules` ist eine Junction auf den Hauptcheckout. Beim späteren Aufräumen nur die Junction mit `rmdir` lösen, niemals rekursiv löschen. Lokale Prüfdateien/SQL-Daten unter `.pruefung` enthalten ausschließlich künstliche Daten. Kein SQL-Server läuft weiter.
