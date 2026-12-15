# Gesamtplan 15.12.2026: alle offenen Arbeitspakete (Fassung 2, nach Fortsetzung; Stand 15.12. ~08:45 Berlin, Claude)

## Kontext

Nutzer 15.12. 08:00: „Prüfe alles, was in der Nacht erledigt wurde“ (erledigt, keine Abweichung), danach: „schreibe einen Plan für das weitere Vorgehen und Abarbeiten aller offenen Arbeitspakete. Lese dazu alles um sicherzustellen, dass nichts übersehen wird“, und 08:45: „Ich möchte, dass du nach dem Clear weiter planst.“ Diese Fassung ersetzt den Entwurf `C:\Users\markg\.claude\plans\transient-knitting-bentley-of-0a0ad249-….md` (dort: Quellenliste „Gelesen“, Befunde, Schritte 0–5). Neu hier: Stand-Prüfung (a)–(e), Nachlese der bisher ungelesenen Quellen, Abgleich mit Anforderungen 4.1–4.8, Abhängigkeitskette, Kalender, Sitzungsschätzung, Parallelität, und welche Fragen vor Beginn gestellt werden.

Ergebnis nach Freigabe: Plan wortgleich als `jobradar-entwurf/docs/plans/2026-12-15-gesamtplan-offene-pakete.md` (ersetzt den Gesamtplan 09.12. als maßgeblich), HANDOFF-Kopf „Nächster Schritt: 0.1a“, ENTSCHEIDUNGEN-Zeile, Doku-PR. Kein Code vor Freigabe.

## 1. Stand-Prüfung 15.12. 08:18–08:40 (nur gelesen)

| | Punkt | Befund | Folge im Plan |
|---|---|---|---|
| (a) | Private Upload-Frage Google/Pendeln | `7f74675` ist Vorfahr von privat `origin/main` (Prüfung `merge-base --is-ancestor` = ja); lokaler privater Checkout `aktivierung-google-pendeln` 0 vor / **41 hinter** `origin/main`, dazu untracked Analyse-/Fragenrunden-Dateien | Upload-Frage **erledigt** (Q657) → HANDOFF Abschnitt 6 „Google Nr. 13“ korrigieren (0.3). Private Arbeit nur in Worktrees ab privat `origin/main` (0.4) |
| (b) | Linksammlung Teil B (P36) | Gelbe Markierung (`web/lib/linksammlung.ts`, `3be1eb7`) und Telegram-Gruppen „Neu:/Unsicher:“ in `scraper/linksammlung.py` sind auf `origin/main` (PR #59). **Zeitplan des privaten Monatslaufs `linksammlung.yml` ist auskommentiert** (nur Handstart) | P36 in STATUS aktualisieren („gebaut, Zeitplan aus; nicht geprüft: Anzeige echte Admin-Seite, erster Monatslauf“); Aktivierung = 4.5 Lauf „Linksammlung“ (Steckbrief, Ausfalltests, Zweig `linksammlung-objekt` 34d259d prüfen) |
| (c) | Codex-Warteschlange Nr. 12/14/15 | PR #59 = „Linksammlung (Monatslauf) und Karriereseiten-Suche per Websuche“ (`linksammlung-c`), #61/#62 Teil-C-Befunde, #71 Mandantenliste → Nr. 15 Code komplett live; Nr. 12/14 nur Live-Abnahmen offen; Einträge 11a–13 veraltet | 4.9: Warteschlange auf Ist-Stand (Klickfrage N4) |
| (d) | To-do-Artefakt | Gefunden: „Jobradar Inbetriebnahme“ (claude.ai, Stand 08.12., Version `1797011210-6f87` = Verweis in STATUS To-do 72), 1.191 Zeilen | Schritt 3: Artefakt bei jeder To-do-Änderung mitpflegen (Gedächtnisregel); Häkchen-Abgleich als Rundenende-Frage |
| (e) | `pendel-auswahl` ec17b63 | Probe-Zusammenführung (`merge-tree`, ändert nichts) gegen `origin/main`: **Konflikte in 6 Dateien** (HANDOFF, ENTSCHEIDUNGEN, STATUS, Agentenprotokoll, `web/lib/pendel-daten.ts`, `web/tests/pendel-anbindung.test.ts`); Basis 5d46870 (vor Pendel-Ort #87) | 1.3 wird „Port“ (Änderung „benachbarte gleichnamige Haltepunkte bündeln“ auf den aktuellen Stand übertragen) statt Merge: Helfer sonnet, Web-Tests, Klickfrage N3 |
| + | GitHub-Stand | `main` auf GitHub = lokales `origin/main` d88db39 (kein Fetch nötig); 0 offene PRs; 21 offene „Scraper defekt“-Issues (05.–13.12.); Wächter 15.12. läuft erst 10:17 UTC öffentlich / 10:47 UTC privat (Crons geprüft); privat „Karriereseiten-Suche (KI)“ rot 13.12. (Zeitplan) und 14.12. (Nachstart), Cron `41 0-3 * * 0,2-6` = 4 Läufe je Nacht außer Montag | 0.2 ab 11:17/11:47 Berlin; Q851 |
| + | `entwurf-ui` | 0ecbe57 (1 vor `origin/entwurf-ui`, nicht gepusht) + 6 geänderte Doku-Dateien; STATUS 89.969 Zeichen (Grenze 90.000) | **G28 zuerst** (jede weitere STATUS-Zeile bricht den Budget-Test und damit jeden PR) |

## 2. Nachlese der bisher ungelesenen Quellen

- **`docs/ENTSCHEIDUNGEN.md` ab 09.12.** (Zeilen 5–21): nichts Offenes, das unten fehlt. Bestätigt: Finding 8 Rückbau erst nach einer Wecker-Woche (Q817), ChatGPT-Import vertagte Minors (1.5), Paket 4 P101 (2.7).
- **`docs/agenten-protokoll.md` 14./15.12.** (Zeilen 3–62): **zwei zusätzliche offene Punkte** → neu im Plan: (i) `_OhnePrivat` greift nicht bei Adaptern mit Unterprozess-Ausgabe (Playwright) → private Firmennamen könnten ins öffentliche Log (neu **2.9**, Datenschutz, opus-Review); (ii) Form von `firmen_gesundheit.bericht` über PostgREST live nicht geprüft (4.6 „nicht geprüft“). Alles andere (Suite-Zahlen, Q822–Q826) ist erledigt oder im Plan.
- **`docs/status-archiv.md` Überschriften**: nur erledigte/überholte Blöcke; die offenen Reste stehen bereits in STATUS „Offene Punkte aus archivierten Blöcken“ (16 Zeilen, Zeile 218 ff.). Abgleich: alle im Plan (Kontoschutz → Schritt 3 To-dos 52/54 + P12; Paketinstallation → Finding 12; Pendeln-Handlauf → 4.4; 11a-Reste → 4.8; 18 Einschränkungen → P26 in 4.6; Vorschlag #6/Q364/Q365 und „eigene DB-Firmen recherchieren“ → 4.8 Nr. 12 bzw. 1.5; Indeed-Tabtitel → To-do 44; Groq-Extraktion/Admin-Bedienfolge → To-do 61; Klicktests 4/5 → Schritt 3; **Modern-Web-Guidance-Durchsicht** → neu in 4.9, niedrig).
- **`docs/handoff-archiv.md` Blöcke vor 08.12.** (ab Zeile 408), Suche „nicht geprüft“: 5 Treffer, alle im Plan (Radancy-Probe Palo Alto/Barclays 4.6; DB-Rechte `verworfene_stellen` HANDOFF-Liste; Workday-Formulare 4.8; Telegram To-do 42 erledigt; Auto-Compact-Schwelle ohne Belang).
- **Steckbriefe `docs/laeufe.yml`**: 17 öffentliche Läufe haben einen; **kein privater Lauf** (Backup, CV-Abgleich, Wiederherstellungsprobe, Wächter privat, Karriereseiten-Suche privat, Linksammlung, Pendelzeiten, Google-Abgleich; `privat/chatgpt-import` nur im Zweig) → 4.5 „Steckbriefe der übrigen Läufe“ konkretisiert.
- **Zeitpläne (Kalender unten)**: öffentlich Täglich `23 4`, Einrichtung `13 21` Mo–Sa + So privat, Ranglisten `19 3 1 * *` (Monatslauf **01.01.2027 03:19 UTC**), Wächter `17 10`, Sicherheitserinnerung `7 7 3 * *`; privat Backup `11 5`, CV-Abgleich `37 6`/`37 7`, Wiederherstellungsprobe `53 7 3 * *`, Wächter `47 10`, Karriere-Suche `41 0-3 * * 0,2-6`; **aus:** Google-Abgleich, Linksammlung, Pendelzeiten.

## 3. Kontrollfrage „Ist alles geklärt?“ gegen `docs/anforderungen.md` 4.1–4.8

Methode: Abschnitt 4 vollständig gelesen; Stichwortsuche im Code (`web/lib`, `scraper`) auf die Begriffe der Anforderungen. „Im Code“ heißt: der Begriff kommt in Filter-/KI-/Steckbrief-Code vor; Live-Qualität ist damit nicht geprüft.

| Anforderung | Stand | Im Plan |
|---|---|---|
| 4.1 Unternehmen: Liste/Kategorie, Größe, Branche, Wunscharbeitgeber | im Code (Phase 4/5) | Bayern-Kategorie 4.1; Paket 11 Firmenauswahl 4.10 |
| 4.1 Unternehmen: Rolle im Markt, Kundenbranche, Eigentümerstruktur, Unternehmensalter, Arbeitgeberbewertung (eigener Wert) | kein Paket, kein Nutzerwunsch seit 11/2026 | **Backlog-Zeile** (Rundenende-Frage N6: so lassen?) |
| 4.1 Rolle: Seniority, Erfahrung, Personalverantwortung, Abschluss, Vertriebsanteil, Ausschlusswörter | im Code (`stellendaten.ts`, `ki.py`, Titelfilter) | Codex 12.12. (Erfahrung > 50 Jahre) live mit #116 |
| 4.1 Ort: Umkreis, Pendelzeit, Remote-Gebiet, Workation, Präsenztage | Pendelzeit am Haltepunkt; Rest im Code | 4.4 Pendeln (E25–E27) |
| 4.1 Gehalt/Vertrag: Gehaltsangabe, Mindestgehalt, Schätzung, variabel, Befristung, Urlaub | im Code (`filterwerte.py`, `gehalt_schaetzung.py`) | Gehaltsschätzung-Qualität nur bei Wunsch (4.10) |
| 4.1 Qualität: Erstdatum, Ghost-Ampel, Vermittler, Anzeige offline | im Code | Dubletten zusammenführen = E14 (4.6) |
| 4.1 Suche: Titel-Match, Synonyme, gespeicherte Suchen, Sortierung, Facetten, Passungs-Score | im Code (Phase 5/6) | Live-Abnahme Phase 5 (4.8) |
| 4.1 Suche: **Muss-/Soll-Kriterien, Skill-Lücken, Gehaltsbenchmark**; Benachrichtigung **Sofort-Alarm Top-Treffer** | kein Treffer im Code, kein Paket | **Backlog-Zeile** (N6) |
| 4.1 Workflow/Benachrichtigungen: Sperrliste, Merkliste, Notizen, Kontakte, Nachfassen, Digest, Telegram | im Code; Erinnerungen 11c am Haltepunkt | 4.8 Abnahme-Sitzung |
| 4.2 KI-Auswertung (Groq, Cloudflare-Ausweich, einmal je Text) | live | Groq-Stau: Q855/C20 (4.3) |
| 4.3 Selbstreparatur: Gesundheitscheck + Issues live; Reparatur-Automatik/Firmendaten-Label | wartet auf To-do 43 | Schritt 3 (43), 21 Issues (N1) |
| 4.4 Tracker (Wege, Felder, Kanban, Auswertung, Erinnerungen) | gebaut; 11b/11c Abnahme offen | 4.8 |
| 4.5 Unterlagen/Vorlagen | live (Runde 1); Backlog Q162/Q169 | 4.10 |
| 4.6 Konten: erlaubte Adressen live; Öffnen für alle; Confirm email; Google-App veröffentlichen | To-do 68 nur auf Wunsch | Schritt 3 optional, 4.10 |
| 4.7 Gmail/Kalender | Nr. 13 Code live (inaktiv), 038 offen | Schritt 3 Google |
| 4.8 Ranglisten: Monatslauf, 13-Monats-Löschung, Kategorien, Hand-Listen, Linksammlung | live; Vorwarnung fehlt (D23); Bayern (A2); Hand-Listen (D21/D22) | 4.1, 4.2, 2.3 |
| 4.8 „Vor einem öffentlichen Start: Lizenzlage/Rechte-Audit“ | offen, erst mit To-do 68 | 4.10 (an To-do 68 gekoppelt) |

Ergebnis: Jede Anforderung ist umgesetzt, im Plan, oder unten als Backlog benannt. Neue Frage nur **N6** (Backlog-Zeile für die nicht gebauten 4.1-Punkte so lassen?), Rundenende.

## 4. Abhängigkeitskette (was blockiert was)

1. **G28** (P72-Prüfliste ins Archiv) → STATUS unter 80.000 → **0.3 Doku-PR** → jede weitere Doku-Änderung (sonst Budget-Test rot, kein PR geht durch).
2. **A3** Paket 6 PR → Merge → **So 20.12.** Abnahme P106 → erst danach **2.4** (gleiche Datei `scraper/einrichtung.py`) und Kleinpunkte aus dem Ledger.
3. **A1** Robots PR → Merge → **C19** Neuversuch 43 Firmen (Korrektur-PR) → **2.5/16** Lock um robots-Erstladung (`scraper/http.py`).
4. **A2** Bayern-Freigabe → 4.1 Bau (Helfer) → **041 (Nutzer)** → Merge → Handstart `ranglisten.yml` im Dezember (F3; Fehlversuch sperrt bis Januar; Monatslauf 01.01. 03:19 UTC) → Ergebnis-PR → Kategorie „Bayern“ sichtbar.
5. **C15** (90 Tage) → 2.1 eine Zeile **vor 08.01.** (sonst Abruf-Welle ~15 Nächte); Variante „Ausland 90/Rest 30“ bräuchte eine Migration und mehr Zeit.
6. **To-do 72** (Teile 4–6) → 1.5 ChatGPT-Import (CSV prüfen → privat committen → beide PRs → Handstart → Korrektur-PR) → danach **4.3** Diagnose-Lauf der verbleibenden „nicht gefunden“ (C17) → E11 Phenom (4.6). **C16** Pause der privaten Karriere-Suche spart bis dahin je Nacht einen roten Lauf (Wächter-Rauschen).
7. **To-do 69** → Wecker-Abnahme erste Nacht (P100) → +7 Tage Q817 Minuten privat → **Finding 8** Rückbau (eigener Plan).
8. **To-do 43** → Reparatur-Automatik Abnahme (Test-Issue) → 21 Issues (N1) → Wächter-Grenze 3/Nacht.
9. **E25/E26/E27** → 4.4 Bau (Ortszentrum: 1 Sitzung; `pyosmium`: 2–3 + Rechtsprüfung Geofabrik zuerst) → SQL-Sperre zurücksetzen (Nutzer) → privater Handlauf `pendelzeiten.yml` → Start-Haltestelle (Nutzer) → 5 Fahrzeiten → Zeitplan an → Steckbrief Pendelzeiten (4.5).
10. **Google Nr. 13**: Code-Prüfung inkl. P81-Minors (Claude) → private Backup-Ausschlüsse → **038 (Nutzer)** → Live-Probe zwei Admin-Konten → Stundenplan `google.yml` an.
11. **Finding 7** Durchsatz-Design → Freigabe → Bau → **Paket 11** Firmenauswahl (vorher EU-Sanktionsliste).
12. **4.5 Läufe-Regelwerk**: Karriere-Suche privat (nach C16) → Mandantenliste/Common Crawl → Linksammlung (Zeitplan an; 34d259d) → Pendelzeiten (nach 9.) → Steckbriefe Backup/CV-Abgleich/Wiederherstellungsprobe/Wächter privat/Google.
13. **N3** Port `pendel-auswahl` → Web-Tests → PR → Live-Klick Nutzer (Konto → Pendeln); unabhängig von allem anderen.

## 5. Kalender (Termine und Nutzer-Handlungen)

| Wann | Was | Wer |
|---|---|---|
| **Di 15.12.** | Fragen 0.1a, Wächter ab 11:17/11:47, G28 + Doku-PR, Merges 1.1/1.2 nach Klick, Port 1.3 (Helfer), 2.1/2.2/2.9 | Claude |
| 15.–19.12. | **To-do 69** Wecker-Secrets (Anleitung STATUS 69); **To-do 72** Teile 4–6 (Agentenmodus, Cloud-Browser); **Migration 041**, sobald Bayern gebaut ist; Q728b Vercel-Screenshot | Nutzer |
| 16.12. | Actions-Minuten privat ablesen (E10/P95) | Claude |
| nach 69 | erste Nacht Wecker-Abnahme; +7 Tage Q817 → Finding 8 | Claude |
| **So 20.12.** | Paket-6-Abnahme (Sonntags-Einrichtung < 330 min, Listen-Priorität, Notiz ohne „Listen:“) | Claude |
| 21.–23.12. | Bayern-Handstart (F3) nach 041/Merge; Pendeln 4.4 Bau; Diagnose-Lauf Teilplan (C17) | Claude |
| KW 52 | Firmen-Stichprobe (neu aktive, Tochterportale, MHI-Rückfall) | Claude |
| nach Teil 6 | 1.5 ChatGPT-Import (4 Klickfragen) | Nutzer → Claude |
| **01.01.2027** 03:19 UTC | Ranglisten-Monatslauf (Bayern muss vorher live sein oder Handstart) | automatisch |
| 03.01. | Sicherheitserinnerung → P10 in der ersten Januar-Sitzung | Claude |
| ~05.01. | Tag 31 nach 034 (P56 Budget 75 min) | Claude |
| **08.01.** | Abruf-Welle (entfällt mit C15 „90 Tage“) | automatisch |
| vor 10.02.2027 | Recruitee-Rechtsprüfung (P92); vor Feb. WDQS-Nachfolger (P63) | Claude |
| jederzeit, ~20 min | Klicktests mit echtem Admin-Konto (46, 60, 61, 62, 36, 41/P41, P24, P22, P52, P45, 44) | Nutzer |
| jederzeit, hoch | **To-dos 52 Zwei-Faktor, 54 Startschlüssel**, P12 (Schutz von main, Confirm email) | Nutzer |
| bei Bedarf | To-do 43 Reparatur-Automatik; Google Nr. 13 Schritte; Start-Haltestelle (nach 4.4) | Nutzer |

## 6. Sitzungsschätzung (1 Sitzung ≈ ein Kontextfenster, 3–5 h)

| Block | Sitzungen | Bemerkung |
|---|---|---|
| Schritt 0 + Schritt 1 (ohne 1.5) | 1 | heute; Port 1.3 als Helfer parallel |
| 1.5 ChatGPT-Import | 1 | erst nach Teil 6 |
| Schritt 2 (9 Fixes) | 1–2 | Helfer sonnet je Fix, ein PR je Thema |
| 4.1 Bayern | 1 + ½ | Bau; später Handstart/Ergebnis-PR |
| 4.2 Ranglisten-Folgearbeit | 1 | nach D-Antworten und Hand-Listen des Nutzers |
| 4.3 Abruf-Hebel (Diagnose-Lauf, Cloudflare) | 1–1½ | Teilplan + Bau + Steckbrief |
| 4.4 Pendeln | 1 (Ortszentrum) / 2–3 (`pyosmium`) | + Handlauf, Nutzer-Haltestelle |
| 4.5 Läufe 4–7 + private Steckbriefe | 2–3 | je Lauf ½–1 |
| 4.6 Abruf & Datenqualität | 2–3 | viele kleine PRs, Rechtsprüfung je Adapter |
| 4.7 Finding 7 Design + Bau | 1 + 1–2 | Freigabe dazwischen |
| 4.8 Website/Tracker-Abnahmen | 1 Abnahme-Sitzung + 1 | Wegwerf-Konto, Nutzer-Klicktests |
| 4.9 Hygiene (P-Triage, Warteschlange, HANDOFF-Gliederung) | 1 | Klickfragen je Block |
| **Summe** | **≈ 16–20** | bei 1–2 Sitzungen/Tag: bis Mitte/Ende Januar; Backlog 4.10 nicht enthalten |

## 7. Parallelität (Helfer, Modell je Aufgabe)

Regeln: Helfer arbeiten nur in eigenen Worktrees ab `origin/main` (privat ab privat `origin/main`), fassen **nie** HANDOFF/STATUS/ENTSCHEIDUNGEN/Fragenprotokoll an (macht Claude in einem Doku-PR je Sitzung), kein Netz, keine Läufe; Claude prüft jedes Ergebnis selbst nach (Suite, Diff lesen).

| Parallel möglich | Modell | Grund |
|---|---|---|
| Port `pendel-auswahl` (1.3) | sonnet (Review sonnet) | klarer Umfang, Web-Tests vorhanden |
| Bayern Tasks 1–5 (4.1) | sonnet je Task; **opus** für Migration 041 (SQL) | Plan liegt vor; Migration ist unumkehrbar |
| 2.1/2.2 (`sitemap.py`, ein PR), 2.3 (`ranglisten_holen.py`), 2.6 (Web) | sonnet | ≤ 20 Zeilen + Test |
| 2.7 Migration 042 + `suchen_abgleich`, 2.9 `_OhnePrivat` | **opus** | RLS/Generalschlüssel bzw. Datenschutz |
| Steckbriefe private Läufe (4.5) | sonnet | nur `docs/laeufe.yml` + Test; **nacheinander**, gleiche Datei |
| Diagnose-Lauf Teilplan (4.3), Finding-7-Design (4.7) | **opus** | Entwurf/Architektur |
| P-Triage-Vorschlag, Codex-Warteschlange Ist-Stand, Artefakt-Abgleich (4.9) | sonnet (lesen, Bericht im Scratchpad) | kein Code |
| Stichprobe KW 52, Log-Lektüre Läufe (Schritt 5) | haiku/sonnet | reines Lesen |

Nicht parallel: 2.4 mit Paket 6 (gleiche Datei, erst nach Merge 1.1); 2.5/16 mit Robots (nach 1.2); alles, was STATUS/HANDOFF ändert.

## 8. Fragen: vor Beginn vs. Rundenende

**Vor Beginn (ändern Reihenfolge oder Umfang; einzeln als Klickfrage mit Vorgeschichte, Wortlaut in `jobradar-privat/docs-privat/fragenrunde-2026-12-15.md`):**
1. **G28** P72-Prüfliste ins Archiv (STATUS an der Grenze, blockiert jeden PR).
2. **A3** Paket 6 hochladen + mergen (Abnahme So 20.12.).
3. **A1** Robots hochladen + mergen (öffnet C19).
4. **A2** Bayern-Plan freigeben (041, Handstart vor 01.01.).
5. **C15** verworfene Seiten 90 Tage (Frist 08.01.; Variante mit Migration).
6. **E25** Pendeln: Ortszentrum oder `pyosmium` (Umfang 1 vs. 2–3 Sitzungen, Rechtsprüfung).
7. **C17** Diagnose-Lauf oder direkt Phenom (Reihenfolge 4.3/4.6).
8. **N3** `pendel-auswahl` jetzt portieren (Konflikte in 6 Dateien) oder später.
9. **C16** private Karriere-Suche pausieren (sonst täglich roter Lauf bis zum ChatGPT-Import).

**Antworten 15.12. 09:00–10:10 (Q859, Q838, Q836, Q837, Q850, Q856, Q852, Q860, Q851):** G28 ja, A3 ja, A1 ja, A2 ja, C15 90 Tage für alle, E25 Offline-Weg `pyosmium` (gegen Empfehlung → 4.4 wächst auf 2–3 Sitzungen), C17 Diagnose-Lauf, N3 jetzt portieren, C16 **nicht** pausieren (Nutzer: „Einfach weiter machen mit Claude Kontingent und alle Karriereseiten finden“).

**Rundenende (ändern nichts an der Reihenfolge):** A4 MHI, A5 kpluss, A6/A7 Workday/SmartRecruiters, B8–B14 HANDOFF-Vorgaben, C18 Wikidata-Achtel, C19 (erst nach 1.2), C20 KI-Stau, D21–D24 Ranglisten, E26/E27 Pendeln-Details, N1 21 Issues, N2 P-Triage, N4 Codex-Warteschlange, N5 Abnahme-Sitzung Wegwerf-Konto, **N6** Backlog-Zeile 4.1, **N7** To-do-Artefakt-Häkchen abgleichen (22/41/42/56/30/36–39/44/45/47/49–52/54/4/5), Upload-Frage robots-Test „Q702 Common Crawl“/`shortcut` (als „nicht geprüft“ im PR-Text, keine eigene Frage).

## Reihenfolge-Prinzip

1. Fertig Gebautes veröffentlichen (Freigabe + Merge), 2. Fragen entscheiden, die mehrere Pakete steuern, 3. kleine Fixes, 4. Pakete bauen, deren Plan freigegeben ist, 5. Design/Plan für Neues. Parallel: Nutzer-To-dos als Anleitung (Was/Warum/Woran-erkennen). HANDOFF < 25 k Zeichen, Testzahlen ins Agentenprotokoll.

## Schritt 0: Diese Sitzung (nach Plan-Freigabe)

| # | Aktion | Nachweis |
|---|---|---|
| 0.1a ✓ | **9 Fragen vor Beginn** (Abschnitt 8), einzeln, Antworten wortgleich ins Fragenprotokoll (Q836 ff.) + ENTSCHEIDUNGEN; unbeantwortete bleiben „offen“ | Protokolleinträge |
| 0.2 ✓ | **Wächter 15.12.** beider Repos ab 11:17/11:47 Berlin (`gh run list --workflow waechter.yml`, `gh run view --log`); Befunde bearbeiten; privat Karriere-Suche rot = Q851 | Befunde im HANDOFF |
| 0.3 ✓ #122 | **G28 umsetzen** (falls ja: P72-Prüfliste wortgleich nach `docs/status-archiv.md`, P36 + Google-Nr.-13-Block korrigieren), dann **Doku-PR `entwurf-ui`** (HANDOFF, STATUS, Agentenprotokoll, Fragen, 2 Archive, dieser Plan): Sperrprüfung `scan_pr.py` (vorher stagen), Budget-Test, Push + PR + Merge (Klick) | PR grün, `main` |
| 0.4 ✓ | `git fetch` beide Repos; lokale `main` nur Fast-Forward; privater Checkout bleibt auf `aktivierung-google-pendeln` (untracked Analysen behalten), private Arbeit in Worktrees ab privat `origin/main` | `git log -1 main` = origin |
| 0.5 | Rundenende: übrige Fragen (Abschnitt 8) einzeln | Protokoll |

## Schritt 1: Fertig gebaut → veröffentlichen (je Klickfrage, dann Claude mergt mit `gh`)

| # | Paket | Zweig / Stand | Vor dem Merge | Danach |
|---|---|---|---|---|
| 1.1 ✓ #117 | **Paket 6 Einrichtung** (A3) | `einrichtung-regelwerk` d53ff91, 13 Commits ab 0ebba1b, 1 hinter `origin/main` (nur `bericht.md`); Suite 2510 grün (15.12. 08:05), Sperrprüfung 0/0, Steckbrief geprüft | Push → PR → CI/Vercel grün; Fragetext nennt Änderungen (1)–(6) und R1–R12 | Abnahme **So 20.12.** (P106); Kleinpunkte Ledger; dann 2.4 |
| 1.2 ✓ #118 | **Robots RFC 9309** (A1, P93/E15) | `robots-rfc9309` dbfa349, 4 Commits, 44 hinter → vorher `origin/main` einmergen, Suite erneut | PR-Text: „nicht geprüft: Q702-Ausnahme Common Crawl, `shortcut` Prozent-Normalisierung“ | C19 Korrektur-PR `status offen` nur für die 43 robots-Firmen |
| 1.3 ✓ entfällt | **Pendel-Mehrfachtreffer** (N3, Codex ec17b63, Q716): bereits auf main (110720f, Q860) | Konflikte in 6 Dateien → **Port** in Worktree `wt-pendel-auswahl` (Zweig neu ab `origin/main`, nur `pendel-daten.ts` + Test übernehmen) | `tsc --noEmit`, Web-Tests, Sperrprüfung, Review sonnet → Klickfrage | Live-Klick Nutzer (Konto → Pendeln) |
| 1.4 | **MHI-Korrektur** (A4/Q628) | Zeile `status offen` in `data/firmen_korrekturen.csv` (Format wie 565a108) | Daten-PR (Routine) | Stichprobe KW 52 |
| 1.5 | **ChatGPT-Import** (Q820/Q821) | öffentlich `chatgpt-import` eb451ab (4 vor, 44 hinter → `origin/main` einmergen), privat ffc5bce (1 vor, 1 hinter) | **wartet auf To-do 72** → je Klickfrage: CSVs bereinigen (Q305 `.ru`, Q365 Dubletten, `pruefen_offline.py` je Teil), privat committen + hochladen, beide PRs + Merge, Handstart `chatgpt-import.yml` mit Steckbrief-Satz, Log lesen (M3: nur letzter Block), Korrektur-PR | vertagte Minors (6) später; nicht geprüft: echter Lauf, CSV-Inhalte |
| 1.6 ✓ #122 | **Doku-PR** (0.3) | `entwurf-ui` | — | danach `entwurf-ui` nur kurzlebig (Finding 10) |

## Schritt 2: Kleine Fixes ohne Plan (je ≤ 20 Zeilen + Test, ein PR je Thema, Klick vor Merge)

| # | Fix | Quelle | Datei / Bedingung |
|---|---|---|---|
| 2.1 PR #123 (Klick erteilt) | Verworfene Seiten 90 statt 30 Tage (`VERWORFEN_TAGE`) | C15 | `scraper/ats/sitemap.py`/`db.py`; vor 08.01. |
| 2.2 | kpluss-Diagnosezeile je Ausnahmetyp (URL + Datei:Zeile, ohne Text) | A5 | `scraper/ats/sitemap.py:364`; mit 2.1 ein PR |
| 2.3 | Ablauf-Vorwarnung 60 Tage im Monatslauf (Bericht + Telegram) | D23 | `scraper/ranglisten_holen.py` + Steckbrief `ranglisten` |
| 2.4 | Wikidata sonntags „je Woche ein Achtel“ | C18 (nur wenn so entschieden) | `scraper/einrichtung.py` `_wikidata_dran`; **nach 1.1** |
| 2.5 | Review „Schön zu haben“: 14 Erweiterung `optional_host_permissions`; 15 `.gitignore` `.env.*` + `!.env.example`; 16 Lock robots-Erstladung | Review 14.12. | `manifest.json`, `.gitignore`; 16 **nach 1.2** |
| 2.6 | Review Runde-1-Reste: N5 `suchen-treffer.ts` 5xx nur erste Abfrage, N2 shortcut, S3 (Q811 geklärt) | P103 | `web/lib/suchen-treffer.ts` |
| 2.7 | P101 Ranglisten-RPCs mit `p_owner` für den Generalschlüssel (**Migration 042**, Nutzer spielt ein) | P101 | `supabase/migrations/042_*.sql` + `scraper/suchen_abgleich`; opus |
| 2.8 | P9 noreply-Commit-Adresse (nur künftig, Klickfrage), P23 Vercel-Kommentare aus (`github.silent`) | E17 | `.gitconfig` lokal, `vercel.json` |
| 2.9 | **`_OhnePrivat` auch für Unterprozess-Ausgabe** (Playwright-Adapter), sonst private Firmen im öffentlichen Log | Agentenprotokoll 14.12. | `scraper/run.py`/Adapter; opus-Review (Datenschutz) |

## Schritt 3: Nutzer-To-dos (Claude liefert Klick-Anleitung mit Was/Warum/Woran-erkennen, prüft danach, pflegt STATUS + Artefakt „Jobradar Inbetriebnahme“)

| To-do | Nutzer | Claude danach |
|---|---|---|
| **69 Wecker-Secrets** (`CRON_SECRET`, fine-grained `GITHUB_DISPATCH_TOKEN` beide Repos, Vercel Production, Redeploy) | Anleitung STATUS 69 | Abnahme erste Nacht (P100: Wecker `workflow_dispatch`, Zeitplan übersprungen, 10 Cron Jobs per Screenshot); Token-Ablauf in STATUS; nach 7 Tagen Q817 → **Finding 8** Rückbau `doppellauf.py`/`lebenszeichen.py`/`_ausgeblieben` (eigener Plan, −450 Z.) |
| **43 Reparatur-Automatik** (`GITHUB_ISSUE_TOKEN`, `GITHUB_REPOSITORY`, Labels) | STATUS 43 | Paket 2b Abnahme (Test-Issue → Lauf → PR → Link-Knopf), Wächter-Grenze 3/Nacht; **21 Issues** gemäß N1 |
| **72 ChatGPT Teile 4–6** | Agentenmodus mit Cloud-Browser; Dateien in den Ordner; Teil 4 gekürzt (155), Teil 6 bereit | 1.5 |
| **Google Nr. 13** (separates Google-Projekt, Schlüssel, Frankfurt, Modellverbesserung aus) | `docs/aktivierung-google-pendeln-2026-12-08.md` | Upload-Frage erledigt (7f74675 privat live) → Google-Code auf `main` prüfen inkl. P81-Minors (M3–M5, Giftmail, Seitentext, Knopf) → private Backup-Ausschlüsse vor 038 → **038 (Nutzer)** → künstliche Live-Probe zwei Admin-Konten/Chats, Mail + Termin → Nutzer prüft Kalender/Telegram → `google.yml` Stundenplan an. Nicht geprüft: PostgREST/Google/Vercel/Workflow-Abnahme, Mehrverbindungs-Konkurrenz, Telegram-Doppelversand (shortcut) |
| **Migrationen** | 041 Bayern (vor Merge 4.1), 038 Google (nach Codeprüfung), 042 `p_owner` (2.7), E14 Alias-Spalte (4.6), optional Finding 13 Unique `(owner_id, link)`; je mit 401-Prüfabfrage | Datei + Prüfabfrage liefern, vorher Backup-Stand prüfen |
| **52 Zwei-Faktor** (GitHub, Supabase, Vercel, Google), **54 Startschlüssel eng fassen** | höchste Wichtigkeit | P12 gemeinsam (Schutz von main, Vorschauschutz, Confirm email) |
| **Q728b Vercel Usage** (< 75 %) | fällig | bei jedem Merge Vercel-Status |
| **Klicktests echtes Admin-Konto** (~20 min): 46, 60, 61, 62 (erledigt 45), 36 (Link einfügen → Log), 41/P41, P24, P22 1.920 px, P52, P45, 44 (fünf Portal-Links + Indeed-Tabtitel) | STATUS-Liste | Logs/Ergebnisse prüfen; Klicktests 4/14/P28 mit Wegwerf-Konto übernimmt Claude (P28 nur nach Freigabe, schreibt live) |
| **Start-Haltestelle** (Konto → Pendeln) | nach 4.4 Handlauf | 5 Fahrzeiten gegen MVV, `pendelzeiten.yml` an |
| **Optional:** 48 CV-Probelauf, 58 Passwortmanager, 59 Terminal-Modus, 68 Öffnen für alle (Q614), P59 Industrie-Liste, Cloudflare-Konto (Q855), Artefakt-Häkchen (N7) | | |

## Schritt 4: Bauen (Plan freigegeben oder nach Fragen freigegeben), Reihenfolge

| # | Paket | Plan / Freigabe | Umfang | Halt / Abnahme |
|---|---|---|---|---|
| 4.1 | **Bayern-Liste + Kategorie „Bayern“** | `docs/superpowers/plans/2026-12-15-bayern-liste.md`, 5 Tasks, Freigabe A2 | Worktree `wt-bayern` ab `origin/main`; `bayern.rq`, QUELLEN/LISTEN, **Migration 041** (8 Kategorien an 6 Stellen), Tests, Doku 4.8 | 🛑 041 vor Merge (Nutzer); Handstart `ranglisten.yml` (F3, nur Bayern im Dezember, **vor 01.01.**); Ergebnis-PR prüfen (Kirchen/Bezirke → Ausschlussliste per Klickfrage); P105 (Dubletten A5, Rechtslage A12); QLever-Hinweis/robots nicht neu geprüft |
| 4.2 | **Ranglisten-Folgearbeit** (nach D) | D21 Hand-Listen 10/14/15/20 (Nutzer fügt Text ein, Weg Teil D), D22 staatliche Bayern-Liste (Name nur privat; **erst Nutzungsbedingungen lesen**), D24 Prozessregel Deutschland-Bezug (Doku + `abgleich.py` Teil B) | klein, je PR | privat Teil D abhaken (Hand-Listen 4/18/19 + Sicherung 2d519d1) |
| 4.3 | **Abruf-Hebel** (nach C) | C16 entfällt (Q851: Karriere-Suche läuft weiter auf dem Claude-Abo, rote Läufe am Abo-Limit bekannt); C17 **Diagnose-Lauf Anbieter** der 285 „nicht gefunden“ (Teilplan opus: nur Zahlen/Codes im Log, Steckbrief, Ausfalltests); C20/Q855 Cloudflare-Ursache (Log/`usage`) → Region-Auswertung | neuer Lauf → Steckbrief + Ausfalltests | danach E11 Phenom (4.6) |
| 4.4 | **Pendeln (E7)** | E25 = Offline-Weg `pyosmium` (Q856; ~1 GB je Aktualisierung; vorher Geofabrik-/QLever-Bedingungen mit Wortlaut lesen; 2–3 Sitzungen); E26 nur Oberbayern; E27 Attribution „© OpenStreetMap-Mitwirkende (ODbL)“ auf `/quellen` + Pendel-Seite | Bau → `firmen_standort_suche` 90-Tage-Sperre zurücksetzen (SQL, Nutzer) → privater Handlauf (Klick) → Start-Haltestelle → 5 Fahrzeiten → Zeitplan an | P96/P62/P64 (`hashFiles`, Repo-Wachstum, Action-SHAs) schließen; Steckbrief Pendelzeiten (4.5) |
| 4.5 | **Läufe-Regelwerk, Läufe 4–7 + private Steckbriefe** (Spec 6.7, Q756/Q760) | Reihenfolge: private Karriere-Suche → Mandantenliste/Common Crawl → **Linksammlung** (Teil B gebaut, Zeitplan `0 5 1 * *` aus; Zweig `linksammlung-objekt` 34d259d prüfen/übernehmen; erster Monatslauf als Handstart) → Pendelzeiten (nach 4.4) → Steckbriefe Backup, CV-Abgleich, Wiederherstellungsprobe, Wächter privat, Google | je Lauf Teilplan + Steckbrief + Ausfalltests + Ergebnisregel; Q753 Handstart-Pause endet je Lauf | Finding 8 erst nach Wecker-Woche |
| 4.6 | **Abruf & Datenqualität** (Gesamtplan Paket 7 Rest) | E11 Phenom P73 (5)–(8) + Portal-Probe ≥ 2 Firmen auf GitHub → CSV 1f669bb; E12 Recruitee vor Januar (Rechtsprüfung XML-Feed; sonst 2 private Firmen `portal_nicht_unterstuetzt`, Frist 10.02.2027); P91 private Workday-Firmen → `portal_nicht_unterstuetzt`; E13 Konzernportale (P86 Bertelsmann); E14 Dubletten P55 (Alias-Spalte, Migration); Radancy Palo Alto/Barclays oder streichen; DHL nur 6 DE; Mandantenliste 31 (Q664/Q646); Fujitsu/Fujitsu TS; P26 (Zhaopin/51job, 18 Einschränkungen, Roche, Aliasse); P7/P8/P19; P107 57014 beobachten (bei Wiederholung Abfrage/Index `jobs`); **nicht geprüft:** Form `firmen_gesundheit.bericht` live | je Thema kleiner PR, Rechtsprüfung mit Wortlaut vor jedem Adapter | Stichprobe KW 52 |
| 4.7 | **Review-Findings Rest** (`docs/plans/2026-12-14-review-gesamt.md`) | Finding 7 **Durchsatz** (Matrix-Jobs je `registrierbare_domain`; Design opus → Freigabe) = Voraussetzung **Paket 11** (P18; vorher EU-Sanktionsliste); Finding 9 `bewerben-api.ts` aufteilen (beim nächsten Eingriff); 12 Installation nur bei Bedarf; 13 Unique-Index (Migration) | Design → Klick → Plan | P104 je beim Eingriff |
| 4.8 | **Website/Tracker am Haltepunkt** (Code live, Abnahme offen) | 11a (A6/A7; Rest: Ablauf mit Wegwerf-Konto/lokaler Testseite, P35 vor Push); 11b (031) + 11c (032, Digest-Testlauf) + Phase 5 Nr. 12 (033: Live-Test je Filter, To-do 64) → **eine Abnahme-Sitzung Wegwerf-Konto** (N5, schreibt live); 6b P28–P33; Nr. 14 Hand-Liste (P37/P39 Probe-Import); Nr. 12 Codex-Übergabe (CV-Korrekturen 7d, P34, P46/P47); P20 Telegram-Befehle (Design), Q784 Claude-Suchfeld (Idee) | Codex-Warteschlange dabei auf Ist-Stand (N4) | Klicktests Schritt 3 |
| 4.9 | **Hygiene** (Finding 10/11, B, G) | B8–B14 (CLAUDE.md „Sitzungsübergabe“, HANDOFF-Gliederung Gilt · Läuft · Nächste Schritte · Offene Fragen · Nicht geprüft · Regeln, Wegweiser-Block); **P-Triage** (88 P-Punkte → Klickfrage je Block, Ziel ≤ 20 aktive, N2); Codex-Warteschlange + `uebergabe-2026-11-27.md` Reststände; P74 Fragenkatalog 415 k > 400 k (Q585 erneut); P65/P66 Hooks; Modern-Web-Guidance-Durchsicht (niedrig); Worktrees bleiben (Q824) | Doku-PRs (Routine) | Budget-Test grün |
| 4.10 | **Backlog (nur auf Nutzerwunsch, je eigener Plan)** | Paket 11 Firmenauswahl (nach 4.7); Mail-Paket/Öffnen für alle (To-do 68, Q614, Lizenzlage + Rechte-Audit 4.8); Phase 3 Rest (Gmail für Freunde); Absolventen (Q333–Q336); lernende Wortfilter (Q555); AT/CH; Gehaltsschätzung-Qualität; Ein-Klick-Import Edge/Safari/Smartphone; TK Playwright; „Ähnliche Stellen“; kommerzieller Umbau; Eigenbemühungen-Nachweis; Telegram-Merge-Knopf (F2 nach Paket 11); Qwen/Mistral nur nach Nutzerurteil; **4.1 ohne Paket (N6):** Rolle im Markt, Kundenbranche, Eigentümerstruktur, Unternehmensalter, Arbeitgeberbewertung, Muss-/Soll-Kriterien, Skill-Lücken, Gehaltsbenchmark, Sofort-Alarm Top-Treffer, „gesehen“-Markierung | — | — |

## Schritt 5: Beobachten (nur lesen)

- **Jede Nacht:** Täglicher Lauf (ERGEBNIS, „vertagt“ < 60, Digest gesendet, P107 57014, P90 429, P44 Bündel); Einrichtung werktags; privater Backup grün; Karriere-Suche rot am Abo-Limit ist bekannt (Q851).
- **16.12.** Actions-Minuten privat (E10/P95, Q691). **So 20.12.** Paket-6-Abnahme (P106), Sonntag < 330 min (P88). **Nach 69:** Wecker-Abnahme, +7 Tage Q817 → Finding 8. **Nach 43:** Test-Issue, Issue-Stand (21).
- **01.01.** Monatslauf Ranglisten (Bayern, D23-Vorwarnung); **03.01.** P10 Sicherheitsprüfung; **~05.01.** P56; **08.01.** Abruf-Welle (entfällt mit C15); **Januar:** Recruitee P92, WDQS P63, P74, CodeQL nach #48 (To-do 51).
- **Wöchentlich:** Firmen-Stichprobe (KW 52). **Bei jedem Merge:** Vercel-Status, Q728b.

## Prüfung je Paket (Definition von fertig)

`python -B <wt>/pruefe_offline.py <Dateiliste ohne test_google_token.py/LIVE>` mit `PYTHONTZPATH=C:/Users/markg/AppData/Roaming/Python/Python38/site-packages/tzdata/zoneinfo`; bei Web-Änderungen `node <wt>/web/node_modules/typescript/bin/tsc --noEmit -p <wt>/web` + `node --test`; `tests/test_doku_budget.py`; `python -I jobradar-privat/docs-privat/scan_pr.py <wt> jobradar-privat/docs-privat/sperrbegriffe.txt` 0/0 (Andeutungen sichten); Review (sonnet; opus bei Lauf-Logik/Sicherheit/Datenschutz/Migration); GitHub-Checks + Vercel grün; Steckbrief-Satz in jeder Lauf-Klickfrage; Doku (STATUS P-Punkt je „nicht geprüft“, HANDOFF, ENTSCHEIDUNGEN, Fragenprotokoll, Testzahlen Agentenprotokoll, Artefakt bei Nutzer-To-dos). Nutzer erfährt je Paket: was jetzt geht, was er tun muss, was als Nächstes kommt.

## Bewusst nicht im Plan

Kein Bezahl-Upgrade; keine anderen KI-Modelle; keine neuen Portale/Quellen ohne Rechtsprüfung mit Wortlaut; Workday/SmartRecruiters gesperrt bis A6/A7; Q435 (7 Tochterportale) unverändert; F1 BA-Jobbörse gestrichen (Q703); `sicherung/*` nie hochladen; Worktrees/Ledger nie löschen (Liste HANDOFF); Backlog 4.10 ohne Nutzerwunsch.

## Nach Freigabe dieses Plans

1. Plan wortgleich nach `jobradar-entwurf/docs/plans/2026-12-15-gesamtplan-offene-pakete.md`; HANDOFF-Kopf: „Nächster Schritt: 0.1a (9 Fragen), dann 0.2–0.4“; ENTSCHEIDUNGEN-Zeile „Gesamtplan 15.12. freigegeben“; Fragenprotokoll: Q836 ff. beim Stellen eintragen.
2. Schritt 0 beginnen (0.1a sofort; 0.2 ab 11:17 Berlin).
3. Kontext: Diese Sitzung ist frisch (Clear 08:45); kein weiterer Clear vor Schritt 0 nötig.
