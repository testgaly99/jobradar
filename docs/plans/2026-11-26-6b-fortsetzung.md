# Phase 6b fortsetzen (Claude übernimmt von Codex) – Bauplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Codex' 6b-Stand (Task 1 committet, Tasks 2–5 als ungespeicherte Module) prüfen, an die Entscheidungen Q356–Q359 anpassen, in die Seiten einbinden und bis zum Haltepunkt bringen.

**Architecture:** Die vorhandenen Module bleiben (Prüfung Opus 2026-11-26: Datenschutz sauber, Stufe 1 wie Python, Speichern ohne Löschfenster). Neu kommen nur der Worker-Start, eine Client-Komponente mit den Auslösern, die Anzeige (Chrome-Knopf, „ähnlich: …“) und die Korrekturen aus der Prüfung.

**Tech Stack:** Next.js 16 / TypeScript, `@huggingface/transformers` 4.3.2, `pdfjs-dist` 6.5.438, Web Worker, Python 3.12/pytest, node:test, Playwright (Python) für den lokalen Klicktest.

**Spec:** `docs/superpowers/plans/2026-11-19-phase6b-cv-browser.md` (Ursprungsplan, Global Constraints und Review Focus gelten weiter) mit den Änderungen aus ENTSCHEIDUNGEN 2026-11-26 „6b an To-do 49 angepasst“ (Q355–Q359). Prüfbericht: Scratchpad `6b-review.md` (Befunde I1–I3, M1–M8).

## Global Constraints

- CV verlässt das Gerät nur zur eigenen Supabase; nie an KI-Anbieter/Hugging Face/CDN (`allowRemoteModels=false`, `/modell/`, lokale WASM- und pdf.js-Dateien).
- Rangfolge: `claude` > `browser`/`browser-vorlaeufig` > `schaetzung`. Nichts Niedrigeres überschreibt Höheres.
- Admin (Q356): Browser rechnet nur, wenn für das Ziel **gar kein** Ergebnis existiert; gespeichert als `browser-vorlaeufig`; nie Chromes Modell.
- Admin-Darstellung (Q357): `browser-vorlaeufig` genau wie `schaetzung` – blass, Wort „geschätzt“ an der Überschrift; kein Grau, kein Hinweis „vorläufig“, kein Token `--cv-vorlaeufig`; Grenzfälle gelb wie in der Schätzung (nie Rot).
- Freunde (Q358): `browser` in voller Farbe; Rot nur mit Chromes Modell und wörtlichem Beleg; Grenzfälle ohne Chrome `gelb`/`nicht_automatisch` („nicht automatisch prüfbar“).
- „Empfohlen“ bleibt Admin-only (Q359): `web/lib/passung.ts` unverändert.
- Keine Zahlen zur Passung in der Oberfläche (Q314/Q323). Keine Migration.
- Kanban-Animationen unverändert. Keine Live-Abrufe vom Nutzer-PC; nie eine `*.env*`-Datei öffnen (Hook sperrt). Live-Klicktest nur am Haltepunkt mit Nutzerfreigabe.
- Commits deutsch, Ende `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; Codex-Code mit Zusatz `Agent: Codex (übernommen von Claude)`.

## Review Focus

1. Admin öffnet eine Stelle mit Nachtschätzung: Browser rechnet nicht, Anzeige unverändert blass (Task 2).
2. Nachtschätzung läuft, während ein Freund im Browser speichert: Browser-Ergebnis bleibt (Task 2).
3. Modell lädt nicht (404/offline): „Abgleich nicht möglich“, Seite und Merken funktionieren (Task 3).
4. CV-Upload bei einem Konto mit 30 gemerkten Stellen: höchstens 20 werden gerechnet, „Neu gemerkt“/„Gemerkt“ vor „Für später“ (Task 3).
5. Konto ohne Einwilligung oder ohne CV: kein Worker-Start, kein Hinweis-Lärm (Task 3).

---

### Task 1: Codex-Zwischenstand sichern

- [ ] Ungespeicherte Dateien (Stand 18:55, Sicherung im Scratchpad `codex-6b-wip`) in **einem** Commit übernehmen: „6b: Module Stufe 1, Chrome-KI, Auslöser, Wichtige Punkte (Zwischenstand)“ + `Agent: Codex (übernommen von Claude)`. Vorher `npm test`, `npx tsc --noEmit`, `py -m pytest tests -q` grün. Kein inhaltlicher Eingriff.

### Task 2: Korrekturen aus der Prüfung (I1, I3, M1, M2)

**Files:** `web/lib/cv-ausloeser.ts`, `web/lib/cv-ergebnis.ts`, `web/app/cv-abgleich.tsx` (`ladeAbgleich`), `scraper/db.py` (`speichere_ergebnis`, `stellen_fuer_schaetzung`), `scraper/cv_abgleich.py`, Tests dazu.

- [ ] `sollRechnen`: Admin → `"browser-vorlaeufig"` nur wenn `vorhanden` leer; sonst `null`. Freunde unverändert (gültiges Ergebnis → `null`, sonst `"browser"`). Tests für alle Fälle inkl. Admin mit Schätzung → `null`.
- [ ] Admin-Ergebnis ohne Chrome: Grenzfälle gelb wie `_schaetzen` (kein Grund `vorlaeufig`, kein Text „heute Nacht“); `LABEL` ohne `vorlaeufig`.
- [ ] `ladeAbgleich`: `geschaetzt` auch für `weg === 'browser-vorlaeufig'`. Test.
- [ ] `speichere_ergebnis`: bei `weg='schaetzung'` Filter `weg=in.(schaetzung,browser-vorlaeufig)` (Schätzung ersetzt nie `browser`/`claude`). Test analog `test_schaetzung_ueberschreibt_keinen_inzwischen_fertigen_claude` für `browser`.
- [ ] `stellen_fuer_schaetzung`: veraltetes `browser-vorlaeufig` (Anforderungs- oder CV-Hash) wie veraltete `schaetzung` behandeln. Test.
- [ ] M1: Scan, der nach dem Claude-Scan leer bleibt, je CV-Version nur einmal an Claude; `DatenbankFehler` beim Datei-Laden je Dokument abfangen (Hinweis im Log ohne Namen), Lauf und Schätzung laufen weiter. Tests.
- [ ] M2: `muss: null` zählt in Python als Muss (`a.get('muss') is not False`) in `passung_sortwert` und `waehle`. Test.
- [ ] Commit „6b: an To-do 49 angepasst, Schätzung schützt Browser-Ergebnisse, Scan-Wiederholung begrenzt (Q356–Q358)“.

### Task 3: Worker starten, Auslöser und Anzeige

**Files:** Create `web/lib/cv-worker-start.ts` (startet `new Worker(new URL("../app/cv-abgleich.worker.ts", import.meta.url), { type: "module" })`, Zeitlimit, liefert `{art:"fertig"|"fehler"}`), `web/app/cv-abgleich-start.tsx` (Client-Komponente). Modify: Stellenseite `web/app/stellen/[id]/page.tsx`, aufgeklappte Anzeige `web/app/stellen/anzeige-aufklappen.tsx`, Bewerbung ohne `job_id` `web/app/bewerbung/[id]/inhalt.tsx`, Merken (`web/app/stellen/actions.ts` bzw. Merken-Knopf), Upload (`jobradar:cv-geaendert` hören).

- [ ] **Zuerst Bau-Nachweis:** Worker-Start mit Minimalnachricht einbauen und `npm run build` laufen lassen; Ergebnis (Worker-Chunk vorhanden, Modell/WASM nicht ins Bundle gezogen, nur aus `/modell/` bzw. `/onnx`) im Bericht. Scheitert das Bündeln unter Turbopack: anhalten und melden (BLOCKED), nicht umgehen.
- [ ] Auslöser: Öffnen einer Stellenseite bzw. Aufklappen „Anzeige lesen“ ohne gültiges Ergebnis; nach Merken; nach CV-Upload/-Korrektur die gemerkten Stellen (höchstens 20 je Seitenbesuch, „Neu gemerkt“ und „Gemerkt“ vor „Für später“, dann neueste). Nur angemeldet, Einwilligung aktuell, mindestens ein CV mit Text; sonst nichts starten.
- [ ] Anzeige: während der Rechnung „Wird abgeglichen …“; Fehler „Abgleich nicht möglich“ (Seite bleibt benutzbar); nach dem Speichern `router.refresh()`. Fehlt bei mehreren CVs der Text eines CV: Hinweis, welcher CV Text braucht (M4).
- [ ] Tests: reine Auswahl-/Reihenfolgefunktion (20er-Grenze, Kategorien), Fehlerweg Worker → „Abgleich nicht möglich“, kein Start ohne Einwilligung/CV.
- [ ] `npm test`, `npx tsc --noEmit`, `npm run build` grün. Lokaler Gast-/Build-Check nur auf localhost ohne Anmeldung. Commit „6b: Abgleich beim Öffnen, Merken und CV-Upload“.

### Task 4: Chrome-KI-Knopf (nur Freunde)

**Files:** `web/app/cv-abgleich-start.tsx` (oder eigene Komponente), `web/lib/cv-chrome.ts` (nur falls Doku abweicht).

- [ ] Step 0: aktuelle Chrome-Doku zur Prompt API nur per Websuche prüfen (Namen `LanguageModel.availability/create`, `responseConstraint`, Download-Größe); Ergebnis ins Agentenprotokoll (M6).
- [ ] Bei Status `ladbar` und nur für Nicht-Admins: Hinweis „Genauer prüfen: Chrome-KI einmalig laden (ca. <Größe> GB)“ mit Knopf und Fortschritt; `chromeLaden` nur aus dem Klick-Handler; danach Grenzfälle der offenen Stelle neu prüfen und speichern. Admin sieht den Knopf nie.
- [ ] Tests: Admin → kein Knopf; `downloadable` ohne Klick → kein `create`; nach Laden → Grenzfälle neu geprüft. Commit „6b: Grenzfälle mit Chromes eingebautem Modell“.

### Task 5: Wichtige Punkte nach Bedeutung anzeigen

**Files:** `web/app/abschnitte.tsx`, `web/app/stellen/[id]/page.tsx`, ggf. `web/app/stellen/anzeige-aufklappen.tsx`.

- [ ] Punkte, die per Bedeutung treffen, zusätzlich hervorgehoben mit „ähnlich: <Begriff>“; der Zähler „N deiner wichtigen Punkte kommen vor“ zählt beide Arten; leere Begriffsliste → keine Worker-Nachricht. Für alle Angemeldeten, kein Speichern.
- [ ] Schwelle 0,835 mit den 10 Paaren aus `tests/fixtures/cv-wichtig-paare.json` im Agentenprotokoll begründen (M6).
- [ ] Tests, `npm run build`. Commit „6b: Wichtige Punkte nach Bedeutung“.

### Task 6: Klicktest-Skript, Doku und Halt

- [ ] Skript `tests/klick/cv_browser.py` (Playwright, `channel="chrome"`, Wegwerf-Konto `…@example.com`, künstlicher CV aus `docs/beispiele/cv-abgleich.json` als PDF): Einwilligung, Upload, Stelle öffnen, Markierungen sichtbar, kein Rot ohne Chrome-Modell, Konto danach gelöscht. Firma für künstliche Daten aus Gastsicht wählen. **Nur schreiben, nicht ausführen.**
- [ ] STATUS (P-Punkte für alles Nicht-Geprüfte), Agentenprotokoll (Übernahme von Codex, Commits), Datenschutzerklärung gegenprüfen (Browser-Abgleich, Chrome-KI lokal), Warteschlange Nr. 11 → `🛑`.
- [ ] **🛑 Haltepunkt:** Claude fragt den Nutzer, ob der Klicktest mit Wegwerf-Konto laufen darf (Live-Schreiben); der Nutzer prüft danach die Admin-Farben an einer gemerkten Stelle. Upload/Merge nur mit Freigabe.
