# Verbindliche Projektübergabe – Linksammlung Teil C

Stand 07.12.2026 08:03 Europe/Berlin – lokale Abgabe, Codex; Zweig `linksammlung-c`, Basis `6e80a11`.

## 1. The Goal
Freigegebene Tasks 5–9 nach Plan `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md`, Nachtrag Q602/Q604/Q622. Nutzer „Weiter“ hebt Codex-Pause auf. Nur lokale Umsetzung bis Halt C; Halt B bleibt separat. Keine echten Daten, Umgebungsdateien, Live-Abrufe, Pushes oder Live-Migrationen.

## 2. Where We Are Right Now
Teil C (Tasks 5–9) lokal abgeschlossen, Halt C. Codecommits ac45cf7, 503f40c, f818206, 8e8d2bf und 4169e2d; privater generischer Workflow allein f98d541. Sieben wichtige unabhängige Review-Befunde behoben, eigene Regressionen/Suiten danach grün; keine zweite Reviewrunde. Gesamte Offline-Abnahme einschließlich frischem Produktionsbau, Typen, vollständigem Desktop-/Handy-Klicklauf und SQL-Verhaltensproben grün (Zahlen Agentenprotokoll). Q625 gemäß neu dokumentierter Nutzerfreigabe integriert, nativer Ohne-JavaScript-POST zuerst rot, jetzt grün. Kein Push/Merge oder Live-Lauf. Codekarte abschließend aktualisiert, Sperrprüfung auch nach Dokumentationsabschluss ohne Treffer, beide Dokumentationsbudgets grün.

## 3. Files Being Worked On
Umgesetzt: `scraper/einrichtung.py`, `scraper/db.py`, `scraper/karriere_suche.py`, passende Tests, `supabase/migrations/040_diagnose_anbieter.sql`, `tests/sql/diagnose_anbieter.sql`; Admin-Firmenstand, zwei Workflows und freigegebene Q625-Korrektur in `web/next.config.ts`/Offline-Klicktests. Fortschritt lokal `.superpowers/sdd/2026-12-04-linksammlung-pruefung/progress.md` (nie löschen/committen). Andere Pakete/Claude-Stand im Hauptordner `jobradar-entwurf/HANDOFF.md`.

## 4. What Changed
Isolierter Zweig/Worktree angelegt. Übernommene ältere Übergabe wortgleich in `docs/handoff-archiv.md` gesichert. Plan/Design/Anforderungen gelesen; Ausführung mit executing-plans/TDD und unabhängiger Abschlussprüfung.

## 5. What Was Tried and Failed
Graphify abschließend neu erstellt. pytest-Tempverzeichnis nicht zugänglich → TEMP/TMP auf eigene `.pruefung/tmp`. initdb scheiterte am Sandbox-Token → genehmigte künstliche SQL-Probe außerhalb Sandbox; unter Build-Last einmal Startlimit 40 s überschritten, mit 120 s grün, Testserver gestoppt. PowerShell-stdin beschädigte neue Dokuzusätze; UTF-8-Korrektur erfolgt. Prüflogs in PowerShell UTF-16. Erstes Reviewergebnis scheiterte am Nutzungslimit; erneute unabhängige Prüfung erfolgreich, Korrekturen durch Regressionen abgenommen (keine zweite Reviewrunde). Keine rekursiven Löschungen, kein Live-Zugriff.

## 6. What Comes Next
🛑 Halt C: zuerst unabhängige Claude-Übernahmeprüfung, dann Veröffentlichung nur nach Klick-OK. Nutzer spielt 035 vor 040 aus veröffentlichtem Stand ein; erst danach gesondert freigegebene öffentliche/private Actions-Handläufe. Claude prüft CSV-Vorschlag und fünf Firmen. Kein Zeitplan/Push/Merge/Live-Einspielen durch Codex. Echte Treffergüte/PostgREST/Anbieter/Claude-Kontingent/Telegram/Actions weiterhin ungeprüft. Halt B und andere Pakete bleiben getrennt. `.superpowers` nie löschen/committen; alle Prüfartefakte nur unter `.pruefung`.
