# Plan: Groq-Engpass – Titel-Vorprüfung und Reihenfolge (P41, Q441–Q445)

Stand 2026-12-03, Claude. **Status: umgesetzt. Task 0 = PR #18 (Probe abgenommen Q447), Task 1–4 = PR #19 (übernommen 03.12.). Offen: Bericht des ersten vollständigen Laufs prüfen.** Code entsteht auf `main` (Scraper), wie PR #17.

## Ziel

„Studium: nein“-Stellen verschwinden am ersten Tag, auch wenn Groq nicht jede Anzeige voll auswerten kann. Die volle Auswertung (Zusammenfassung) erreicht zuerst die Stellen, die der Nutzer sucht.

## Ausgangslage (belegt)

- Volle Auswertung: eine Groq-Anfrage je Anzeige (System-Prompt ~5.400 Zeichen + gekürzter Text), gemessen ~89–91 Anzeigen/Tag bei Rückstau (Berichte 26./27.11.) ≈ 2.200 Tokens je Anzeige.
- Groq `openai/gpt-oss-120b` laut offizieller Seite (abgerufen 03.12.): 30 RPM, 1.000 RPD, 8.000 TPM, 200.000 TPD; Batch nur im bezahlten Tarif. Ob die Tabelle exakt den Gratis-Tarif zeigt, ist auf der Seite nicht eindeutig; unsere Messung passt dazu.
- Seit 01.12. 236 statt 13 aktive Firmen, je bis 300 neue Stellen/Tag (`sitemap.MAX_NEU`).
- `db.ki_kandidaten()` liest alle offenen Stellen mit Text, auch ausgeblendete: Kontingent geht an unsichtbare Stellen.

## Entscheidungen des Nutzers

- Q441 Weg A: Titel-Vorprüfung in Bündeln planen.
- Q442 Weg B: volle Auswertung München und Remote zuerst.
- Q443 Weg C: neue Stellen sofort zeigen (nicht bis zur Prüfung zurückhalten).
- Q444 Ausnahme zu CLAUDE.md 3.4 erlaubt: Die Titel-Vorprüfung zählt nicht als Auswertung (Halbsatz in CLAUDE.md ergänzt).
- Q445 München inklusive Umland (feste Liste, nur für die Reihenfolge, kein Filter).

## Nicht-Ziele

Kein anderes oder kleineres Modell (CLAUDE.md 3.2), kein bezahlter Tarif/Batch, kein Mistral (eigene Prüfung Phase 4), keine Migration, keine Änderung an der Website außer was aus vorhandenen Feldern folgt, keine Löschung von Stellen.

## Datenfluss (ohne Migration)

- Kandidaten der Titelprüfung: offen, sichtbar, Text vorhanden, `studium is null`, `ki_modell is null`.
- Ergebnis „nein“: `studium='nein'`, `ki_modell='titel'`, `ki_hash` bleibt leer. `nein_ausblenden()` blendet danach aus, Whitelist-Firmen bleiben sichtbar (bestehende Regel, Migration 011).
- Ergebnis „ja“/„unklar“: nur `ki_modell='titel'` (Markierung „geprüft“), `studium` bleibt leer bis zur vollen Auswertung.
- Volle Auswertung überschreibt später alles (setzt `ki_modell=gpt-oss-120b`, `ki_hash`), wie heute.
- An Groq gehen nur öffentliche Titel und Firmennamen, nummeriert 1…n (keine Datenbank-IDs).

## Tasks

### Task 0 – Probe auf GitHub Actions (🛑 Haltepunkt)
Einmaliger Lauf über einen vorhandenen manuell startbaren Workflow, nie vom Nutzer-PC: 2 Bündel à 100 echte Titel aus der Datenbank. Gemessen: Tokens je Bündel (aus Groqs `usage`), Antwortdauer, Gültigkeit des JSON. Ergebnis: Liste aller „nein“-Titel und Stichprobe „ja/unklar“ an den Nutzer. **Erfolg:** ≤ 1 falsches „nein“ je 100 nach Nutzerurteil, ≤ 4.000 Tokens je Bündel. Sonst Prompt anpassen oder Paket stoppen.

### Task 1 – Bündel-Abfrage (`scraper/ki.py`, neuer Prompt `scraper/ki_prompt_titel.md`)
- Kurzer Prompt: „nein“ nur, wenn der Titel eindeutig einen Beruf ohne Studium nennt; im Zweifel „unklar“. Antwort `{"1":"ja"|"nein"|"unklar", …}`.
- `titel_buendel(titel_liste) -> dict[int, str]` über die vorhandene `anfrage()` (429/Tageslimit/Fehlerbehandlung wiederverwenden).
- Prüfung der Antwort: jede Nummer genau einmal, nur die drei Werte, sonst ganzes Bündel ungültig (nichts speichern).
- Tests mit gespeicherten Antworten: gültig, fehlende Nummer, falscher Wert, Tageslimit.

### Task 2 – Einbindung in den täglichen Lauf (`scraper/ki.py`, `scraper/db.py`, `scraper/run.py`)
- `db.titel_kandidaten()` und `db.speichere_titel(ids, wert)`; Attrappe in `tests/fakedb.py`.
- Reihenfolge im KI-Schritt: Titelliste ausblenden (P41) → **Titel-Vorprüfung** → `nein_ausblenden` → volle Auswertung → Nachfüllen → `nein_ausblenden`.
- Grenze: höchstens `TITEL_BUENDEL_JE_LAUF` (Start 15, ≈ ¼ Tageskontingent laut Task 0 nachrechnen). Tageslimit beendet nur diesen Schritt.
- Bericht: `titel_geprueft`, `titel_nein`.

### Task 3 – Volle Auswertung: nur sichtbare, München/Remote zuerst (`scraper/db.py`, `scraper/ki.py`)
- `ki_kandidaten()` nur `sichtbar=true`, zusätzlich `ort,remote` lesen.
- `warteschlange()`: erst München/Umland oder Remote, dann bisherige Gruppen (neu/geändert vor Rückstand, neueste zuerst). Test mit gemischten Stellen.
- Umland-Liste (Q445, nur Reihenfolge, Ortstext ganzes Wort): München/Munich/Muenchen, Garching, Unterföhring, Ismaning, Unterschleißheim, Oberschleißheim, Grünwald, Pullach, Planegg, Martinsried, Gräfelfing, Gilching, Gauting, Germering, Starnberg, Oberhaching, Taufkirchen, Ottobrunn, Neubiberg, Aschheim, Feldkirchen, Haar, Kirchheim bei München, Dornach, Hallbergmoos, Freising, Erding, Dachau, Fürstenfeldbruck, Puchheim, Höhenkirchen-Siegertsbrunn, Weßling, Oberpfaffenhofen. Ein allgemeiner Umkreis-Filter bleibt Backlog (CLAUDE.md 4.1).

### Task 4 – Prüfen und Abschluss
Alle Offline-Tests, `/ponytail-review`, PR auf `main` (Nutzer merged); dabei CLAUDE.md 3.4 auf `main` um den Halbsatz aus Q444 ergänzen. Nach dem ersten Lauf: Bericht prüfen (`titel_geprueft`, `titel_nein`, `wartend`), Stichprobe der Stellenliste. STATUS P41, ENTSCHEIDUNGEN, HANDOFF.

## Risiken

- Falsches „nein“ aus dem Titel blendet eine passende Stelle aus. Gegenmittel: konservativer Prompt, Task-0-Abnahme durch den Nutzer, Whitelist wirkt weiter. Eine fälschlich ausgeblendete Stelle wird nicht gelöscht.
- Ein Viertel des Kontingents fehlt der vollen Auswertung (~70 statt ~90 Zusammenfassungen/Tag); durch „nur sichtbare“ und München zuerst ausgeglichen.
