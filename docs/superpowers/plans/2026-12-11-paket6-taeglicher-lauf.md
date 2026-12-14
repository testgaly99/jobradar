# Paket 6, Lauf 2: Täglicher Lauf nach dem Läufe-Regelwerk – Teilplan

Stand 11.12.2026 ~19:40 Berlin, Claude. Status: **freigegeben (Q808, 11.12. ~19:50; Hochladen/Migration je eigene Klickfrage).** Quellen: Gesamtplan `docs/plans/2026-12-09-gesamtplan-offene-punkte.md` Abschnitt 3 Nr. 6 und E1; Spec `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` 6.1–6.7 (Q751–Q756); Vorlage Paket 3 (`2026-12-10-paket3-backup-regelwerk.md`, auf main); Bestandsaufnahme 11.12. (Helfer sonnet, Stichproben von Claude geprüft: `scraper/run.py:40-44, 430-455`, `.github/workflows/taeglich.yml:44-92`).

**Ziel:** Der Tägliche Lauf (`taeglich.yml`, `python -m scraper.run`, danach Gesundheit, Commit, Digest) endet immer in genau einem Ausgang der Ergebnisregel: grün (vollständig), grün + Notiz (Teilergebnis, fremder Ausfall oder Zeitbudget), rot (Handlungsbedarf). Sein Bericht überlebt einen Abbruch, er reißt nie still die 330-min-Grenze, und der Wächter erkennt Teilergebnisse.

**Belegter Ist-Zustand (11.12.):**
- Rot nur, wenn *alle* Firmen scheitern (`run.py:455`), bei einem Absturz oder bei einem roten `pytest` vor dem Lauf. Alle Teilausfälle (KI erschöpft, Wikidata, Nachrüsten, Digest/Telegram) enden **still grün**.
- Lauf 11.12.: 266 min von 330 (81 %), **121 Firmen wegen Zeitbudget verschoben** (nur Zeile in `data/bericht.md`), 208 abgerufen.
- `bericht.md` und `db.speichere_lauf` erst ganz am Ende (`run.py:444-445`). Reißt die Job-Grenze oder stürzt eine späte Phase ab, gibt es keinen Bericht, keine Gesundheit und keinen Digest.
- Fristen haben nur Firmenabruf (Start ≤ 180 min) und KI (2 × 60 min); Vorprüfung, Filterwerte/Wikidata, Nachrüsten und Original-Suche haben keine.
- Commit-Schritt ohne `always()`; `pytest -q` im Lauf ist die volle Suite inkl. eines Live-Tests (qlever.dev).

**Nicht-Ziele:** mehr Firmen je Tag oder kürzeres Firmenbudget (180-min-shortcut Q499 bleibt; Abrufleistung = Paket 7/11); neue Dienste; neuer Aufnahme-Workflow, solange vorhandene Testdaten die Antwortformen schon abdecken; Fehler einzelner Firmen (bleiben bei `gesundheit.py` → Issue → `reparatur`, Spec 6.1 „Ebene“).

## Task 1: Steckbrief und Ausfalltests zuerst (Spec 6.6 Lernschleife)

- `docs/laeufe.yml` `taeglich`: `umgebaut: true`, `nachstart: ja`.
  - `dienste` (Reaktion je Fall): `supabase` {verbindung: teilweise, 5xx: teilweise, 401/403: handlungsbedarf}; `groq` {erschoepft: teilweise, weg: teilweise, 401/403: handlungsbedarf}; `cloudflare` {erschoepft: teilweise, 401/403: handlungsbedarf}; `wikidata` {5xx: teilweise, zeitueberschreitung: teilweise}; `karriereseiten` {alle_fehlgeschlagen: handlungsbedarf}; `playwright` {installation: teilweise}; `telegram` {fehler: teilweise, 401/403: handlungsbedarf}; `github` {push_konflikt: wiederholen}.
  - `grenzen: {budget_min: 300}` (300 + 15 Puffer ≤ 330, Test `test_lauf_steckbrief`).
  - `mindestergebnis`: „mindestens 1 Firma ohne Fehler und Laufbericht in `laeufe` gespeichert“.
  - `fortsetzung`: „nicht nötig: jeder Lauf ruft alle fälligen Firmen ab; vom Zeitbudget verschobene Firmen kommen über die tägliche Startfirma-Rotation dran“ (Abdeckung prüfen, siehe Nicht geprüft 1).
  - `speichern_schritte: ["Gesundheit prüfen", "Änderungen committen"]`.
- `tests/test_taeglich_ausfaelle.py`: je Dienst/Fall ein Test mit `# ausfall("<dienst>", "<fall>")`, Attrappen in echter Antwortform (Spec 6.3). PostgREST-Fehler-JSON, Groq-429/TPD und Cloudflare-Antworten aus vorhandenen Tests übernehmen. Fehlt eine echte Form, Aufnahme nur per Klickfrage (wenige Anfragen, auf GitHub).

## Task 2: Zeit – eine Quelle, jede Phase mit Frist

- `run.py`: `LAUF_BUDGET_MIN = 300` als einzige Zahl; der Steckbrief-Test vergleicht sie mit `budget_min`. Nach dem Firmenabruf bekommt jede Phase die Restzeit bis `Start + 300 min − 10 min Reserve` (Bericht + Speichern): KI (`frist_s` = min(3600, Rest)), Titel-Vorprüfung, Filterwerte/Wikidata, Nachrüsten, Original-Suche prüfen die Frist vor jedem nächsten Element und hören dann auf (Rest = nächster Lauf).
- Workflow: Schritt `scraper` bekommt `timeout-minutes: 315`. Dann endet bei Überzug nur dieser Schritt rot, und Gesundheit/Commit/Digest laufen noch (heute bricht GitHub den ganzen Job ab).
- `pytest -q` → `python -B pruefe_offline.py` (wie die Prüfung „Python offline“: gleiche Tests, aber ohne Live-Zugriff).
- Grenze ≥ 80 %: Laufzeit ≥ 240 min → Notiz in der Job-Zusammenfassung (Spec 6.4), nicht rot.

## Task 3: Bericht übersteht Abbruch

- Nach dem Firmenabruf: Zwischenbericht schreiben (`bericht.md` + `db.speichere_lauf`, Kennung `workflow_lauf`); am Ende derselbe Eintrag vervollständigt. Vorher prüfen, ob `speichere_lauf` je `workflow_lauf` überschreibt. Braucht es dafür eine Migration, **Halt + Klickfrage** (Migration live).
- `db.snapshot_nachruesten()` und spätere Phasen: Ausnahme = Phase abgebrochen, Bericht wird trotzdem gespeichert, Ausgang nach Task 4.
- Commit-Schritt: `if: always() && !cancelled()`; `git pull --rebase` + `push` bis 3 Versuche (`github.push_konflikt: wiederholen`), danach rot.

## Task 4: Ergebnisregel (`lauf.abschliessen`)

- `run.py __main__`: Ausgang über `lauf.abschliessen("taeglich", ergebnis=Firmen ohne Fehler, mindest=1, …)`.
  - **Handlungsbedarf (rot):** Mindestergebnis verfehlt; Ausnahme aus unserem Code; 401/403.
  - **Teilweise (grün + Notiz):** fremder Ausfall einer Phase (`lauf.ist_fremd`) oder Firmen vom Zeitbudget verschoben. Notiz nennt Dienst/Grund und „wie weit“, z. B. „121 Firmen verschoben“. Dafür bekommt `abschliessen` die kleinste Erweiterung um einen Teilweise-Grund ohne Ausnahme; Backup-Aufrufe bleiben unverändert. **Geändert 14.12. (Q811, Review S3):** verschobene Firmen und Zeitfrist sind Alltag und nur noch Notiz bei „vollständig“; „teilweise“ nur bei fremdem Ausfall, damit der Wächter nicht dauerhaft „3× teilweise“ meldet.
- **Telegram nach E1:** nur bei 401/403 (E1b). Alles andere: rot + Wächter-Protokoll (Claude liest es zu Sitzungsbeginn). Umsetzung über den vorhandenen Parameter `senden`.
- Workflow: Schritt `Teilergebnis (fremder Ausfall)` (`lauf.TEILERGEBNIS_SCHRITT`) mit `if: steps.scraper.outputs.ausgang == 'teilweise'`. Der Wächter zählt ihn; 3× in Folge wird Handlungsbedarf (nur Protokoll, E1).
- `playwright install`: `continue-on-error: true`; fehlt der Browser, meldet Nachrüsten „teilweise“ statt den Job vor dem Lauf rot zu machen.
- Job `zusammenfassung`: `scripts/suchen-treffer.ts` endet mit Exit 2 bei fremdem Ausfall (Supabase 5xx/Zeitüberschreitung/Verbindung), sonst 1. Der Digest läuft in beiden Fällen (Wunschfirmen, „Fällig heute“). Bei Exit 2 Teilergebnis-Notiz, bei Exit 1 danach rot (unser Code). `digest.py`: Telegram-Fehler → Notiz, 401/403 → rot + E1b.

## Prüfung und Veröffentlichung

- Worktree von `origin/main` (`.pruefung/wt-taeglich-regelwerk`), Offline-Suite (`pruefe_offline.py`), `tsc` über `web/node_modules`, `test_lauf_steckbrief` grün; Review durch Helfer **opus** (Kernlauf, Datenverlust-Risiko).
- PR per Klickfrage mit „Steckbrief geprüft: Dienste …, Ausfälle …, Grenzen …“ (CLAUDE.md 7). Kein Handstart: Abnahme = nächster geplanter Lauf (04:23 UTC): Logzeile `ERGEBNIS taeglich …`, Job-Zusammenfassung, Zwischenbericht in `laeufe`, Wächter am Folgetag. Danach endet für den Täglichen Lauf die Handstart-Pause (Q753).
- **Fertig heißt:** alle vier Tasks gebaut und getestet, erster geplanter Lauf gelesen, Ungeprüftes benannt; STATUS/HANDOFF/Entscheidungen nachgeführt.

## Nicht geprüft / beim Bau klären

1. Ob die Startfirma-Rotation bei ~120 verschobenen Firmen täglich jede Firma spätestens jeden 2. Tag erreicht (sonst Steckbrief `fortsetzung` anpassen und als Frage an den Nutzer).
2. Ob `speichere_lauf` überschreibt oder nur anlegt (Task 3).
3. Ob die vorhandenen Tests alle Antwortformen abdecken (Task 1; sonst Aufnahme per Klickfrage).
4. Dauer von `pruefe_offline.py` auf GitHub (~1 min erwartet).
