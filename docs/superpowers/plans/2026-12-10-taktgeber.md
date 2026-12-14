# Taktgeber Weg A Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Geplante Läufe auf krumme Minuten legen und verhindern, dass ein verspäteter geplanter Lauf nach einem Hand-/Nachstart doppelt läuft.

**Architecture:** Neues Modul `scraper/doppellauf.py` (öffentlich) entscheidet aus dem auslösenden Zeitplan (`github.event.schedule`) und den Hand-/Nachstarts desselben Workflows, ob ein geplanter Lauf überspringt; Ausgabe `weiter=true|false` in `GITHUB_OUTPUT`. Öffentliche Workflows hängen es als eigenen Job davor (Minuten im öffentlichen Repo frei), private als Schritt vor dem teuren Schritt (keine zusätzliche aufgerundete Job-Minute, P95).

**Tech Stack:** Python 3.12, `requests` (vorhanden), GitHub Actions YAML; Wiederverwendung `scraper.waechter.cron_zeitpunkte`, `scraper.waechter._Api`, `_Lesefehler`.

**Spec:** `docs/superpowers/specs/2026-12-10-taktgeber-design.md` (Q793). Präzisierungen beim Planen (im Spec nachtragen, Task 4): (P1) gezählt werden nur `workflow_dispatch`-Läufe, weil der CV-Abgleich je Tag einen zweiten, jahreszeitlich übersprungenen geplanten Lauf hat; (P2) Läufe mit Titel ab „Teillauf“ zählen nicht; (P3) Sperre nur in `taeglich`, `einrichtung` (öffentlich), `karriere-suche`, `cv-abgleich` (privat); Minuten werden überall verschoben.

## Global Constraints

- Neue Minuten exakt: `taeglich` `23 4 * * *`; `einrichtung` `13 21 * * 1-6` und `13 21 * * 0`; `ranglisten` `19 3 1 * *`; `sicherheit-erinnerung` `7 7 3 * *`; privat `backup` `11 5 * * *`; `cv-abgleich` `37 6 * * *` und `37 7 * * *`; `karriere-suche` `41 0-3 * * 0,2-6`; `restore-probe` `53 7 3 * *`. Unverändert: beide `waechter`, auskommentierte Zeitpläne (`google`, `linksammlung`, `pendelzeiten`).
- Jeder alte Cron-Text, der in einem Workflow verglichen wird (z. B. `PLAN = "0 6 * * *"` im CV-Abgleich), wird mitgeändert.
- Lesefehler der GitHub-API → `weiter=true` (Anti-Ziel: nie still wegfallen). Exit-Code von `doppellauf` immer 0.
- Protokoll nur Zahlen/Uhrzeiten, keine Geheimnisse. Keine neue Abhängigkeit.
- Tests offline: nur Attrappen für `get`; Suite über `python -B <wt>/pruefe_offline.py`, nie nacktes `pytest`.

## Review Focus

1. Lesefehler/HTTP ≠ 200 → Lauf geht weiter, Text nennt den Lesefehler (Task 1, Test `test_lesefehler_laeuft_weiter`).
2. Nicht geplant ausgelöst (leerer `--cron`) → `weiter=true` ohne API-Aufruf (Task 1, `test_ohne_zeitplan_kein_abruf`).
3. Eigener Lauf und fehlgeschlagene/abgebrochene Handstarts zählen nicht (Task 1, `test_zaehlt_nur_erfolg_oder_laufend_ohne_sich`).
4. Verspätung über Mitternacht: Einrichtung 21:13 → Start 09:13 Folgetag nimmt den Block von gestern 21:13 (Task 1, `test_block_ueber_mitternacht`).
5. Teillauf-Handstart (Einrichtung „nur privat“, CV-Probelauf) blockiert den regulären Lauf nicht (Task 1, `test_teillauf_zaehlt_nicht`; Task 2/3 setzen `run-name`).

---

### Task 1: `scraper/doppellauf.py`

**Files:**
- Create: `scraper/doppellauf.py`
- Test: `tests/test_doppellauf.py`

**Interfaces:**
- Consumes: `scraper.waechter.cron_zeitpunkte(cron, von, bis) -> list[datetime]`, `scraper.waechter._Api(get, post)` mit `.json(pfad)` und `.laeufe(repo, datei, seit)`, `scraper.waechter._Lesefehler`, `scraper.waechter._zeit(lauf)`.
- Produces: `block(cron: str, erstellt: datetime) -> tuple[int, datetime]` (n Sollzeitpunkte in (L − 24 h, L], erster davon; L = letzter Zeitpunkt ≤ `erstellt`, gesucht in den 32 Tagen davor); `entscheide(cron: str, erstellt: datetime, laeufe: list[dict], eigene_id: int) -> tuple[bool, str]`; `main(argv=None, get=requests.get) -> int` mit Argumenten `--repo`, `--workflow` (Dateiname), `--lauf` (Run-ID), `--cron` (darf leer sein); schreibt `weiter=true|false` nach `GITHUB_OUTPUT` (über `scraper.lauf._anhaengen`), gibt eine Zeile Text aus, Rückgabe immer 0.

- [ ] **Step 1: Write the failing tests** in `tests/test_doppellauf.py` (Läufe als Dicts `{"id", "event", "status", "conclusion", "created_at", "updated_at", "display_title"}`):
  - `test_block_taeglich`: `block("23 4 * * *", 10.12. 17:43Z) == (1, 10.12. 04:23Z)`.
  - `test_block_karriere_vier`: `block("41 0-3 * * 0,2-6", 10.12. 15:00Z) == (4, 10.12. 00:41Z)` (10.12.2026 ist Donnerstag).
  - `test_block_ueber_mitternacht`: `block("13 21 * * 1-6", 11.12. 09:13Z) == (1, 10.12. 21:13Z)`.
  - `test_handstart_seit_soll_ueberspringt`: täglich, ein `workflow_dispatch` success um 11:00 → `entscheide(...)[0] is False`, Text enthält „übersprungen“ und „04:23 UTC“.
  - `test_handstart_vor_soll_zaehlt_nicht`: Handstart 03:00 → `True`.
  - `test_geplante_geschwister_zaehlen_nicht`: CV `37 7 * * *`, anderer `schedule`-Lauf success 20:10 → `True`.
  - `test_zaehlt_nur_erfolg_oder_laufend_ohne_sich`: Handstarts mit `conclusion` failure/cancelled und der eigene Lauf (gleiche `id`, auch wenn dispatch) → `True`; einer mit `status` `in_progress` → `False`.
  - `test_karriere_nachstart_blockiert_vier_nicht`: n = 4, ein Handstart → `True`.
  - `test_teillauf_zaehlt_nicht`: Handstart success mit `display_title` „Teillauf nur privat“ → `True`.
  - `test_ohne_zeitplan_kein_abruf`: `main([... "--cron", ""], get=Attrappe die bei Aufruf assert False)` → 0, `GITHUB_OUTPUT` enthält `weiter=true`.
  - `test_lesefehler_laeuft_weiter`: `get` liefert HTTP 500 → 0, `weiter=true`, Ausgabe enthält „Sperre konnte nicht lesen“.
  - `test_main_ueberspringt`: `get` liefert für `/actions/runs/<id>` den eigenen Lauf (created 17:43) und für die Runs-Liste einen Handstart → `weiter=false`.

- [ ] **Step 2: Run** `"$PY" -B -m pytest -q -p no:cacheprovider --rootdir "$WT" "$WT/tests/test_doppellauf.py"` → FAIL (Modul fehlt).

- [ ] **Step 3: Implement** `block`, `entscheide`, `main` in `scraper/doppellauf.py`. `main`: leerer `--cron` → sofort weiter; sonst eigenen Lauf über `_Api.json(f"/repos/{repo}/actions/runs/{lauf}")` (`created_at`), dann `_Api.laeufe(repo, workflow, erster Blockzeitpunkt)`; jede Ausnahme `_Lesefehler`/`ValueError` → weiter mit Text „Sperre konnte nicht lesen: …“. Gezählt wird: `event == "workflow_dispatch"`, `id != eigene_id`, `display_title` beginnt nicht mit „Teillauf“, `created_at >= erster`, und (`conclusion == "success"` oder `status` in `queued`, `in_progress`, `waiting`, `requested`, `pending`). Überspringen, wenn Zahl ≥ n; Text `übersprungen: schon {k} Handstart(s) seit {erster:%H:%M} UTC` bzw. `weiter: {k} von {n} seit {erster:%H:%M} UTC`.

- [ ] **Step 4: Run** dieselbe Testdatei → PASS; dann `"$PY" -B "$WT/pruefe_offline.py"` → alle grün.

- [ ] **Step 5: Commit** `scraper/doppellauf.py tests/test_doppellauf.py` – „Doppellauf-Sperre: verspäteter geplanter Lauf endet nach Handstart (P100)“.

### Task 2: Öffentliche Workflows

**Files:**
- Modify: `.github/workflows/taeglich.yml`, `.github/workflows/einrichtung.yml`, `.github/workflows/ranglisten.yml`, `.github/workflows/sicherheit-erinnerung.yml`
- Modify: `tests/test_lauf_steckbrief.py:49` (Cron-Pin `0 4 * * *` → `23 4 * * *`), weitere Pins, die die Suite meldet
- Test: `tests/test_taktgeber_workflows.py`

**Interfaces:**
- Consumes: Task 1 `python -m scraper.doppellauf --repo --workflow --lauf --cron`.
- Produces: Job `sperre` mit Output `weiter`; Hauptjob `needs: sperre`, `if: needs.sperre.outputs.weiter == 'true'`.

- [ ] **Step 1: Write the failing test** `tests/test_taktgeber_workflows.py`:
  - `test_keine_volle_stunde`: für jede Datei in `.github/workflows/*.yml` jeder Zeitplan aus `lauf_steckbrief.zeitplaene` hat Minute ≠ `0`.
  - `test_sperre_vor_hauptjob` (parametrisiert `taeglich.yml/lauf`, `einrichtung.yml/einrichtung`): Job `sperre` existiert, ruft `scraper.doppellauf` mit `${{ github.event.schedule }}` auf, hat `permissions` mit `actions: read`; Hauptjob hat `needs` `sperre` und `if` mit `needs.sperre.outputs.weiter == 'true'`.
  - `test_einrichtung_teillauf_titel`: `einrichtung.yml` hat `run-name`, der bei `inputs.nur_privat` mit „Teillauf“ beginnt.
- [ ] **Step 2: Run** die Datei → FAIL.
- [ ] **Step 3: Edit** die vier Workflows auf die Minuten aus Global Constraints (Kommentare zur Uhrzeit mitziehen); in `taeglich.yml` und `einrichtung.yml` Job `sperre` (checkout ohne Credentials, setup-python 3.12 mit denselben gepinnten Actions wie der Hauptjob, `pip install requests pyyaml` aus `requirements.txt` per `grep` wie in `backup.yml`, Schritt mit `GITHUB_TOKEN: ${{ github.token }}`, `timeout-minutes: 5`) davor; `einrichtung.yml` `run-name: ${{ inputs.nur_privat && 'Teillauf nur privat' || 'Einrichtung' }}`. Alte Cron-Texte in Schritten per Suche ersetzen.
- [ ] **Step 4: Run** `"$PY" -B "$WT/pruefe_offline.py"` → grün (Pins nachziehen, die rot werden); Steckbrief-Test grün.
- [ ] **Step 5: Commit** – „Zeitpläne weg von :00, Sperre vor Täglichem Lauf und Einrichtung“.

### Task 3: Private Workflows (Zweig im privaten Repo)

**Files:**
- Modify (privat): `.github/workflows/backup.yml`, `cv-abgleich.yml`, `karriere-suche.yml`, `restore-probe.yml`

**Interfaces:**
- Consumes: Task 1 (Code aus öffentlichem `main`, deshalb erst nach dem öffentlichen Merge veröffentlichen).

- [ ] **Step 1: Minuten** laut Global Constraints; im CV-Abgleich die Vergleichstexte `"0 6 * * *"`/`"0 7 * * *"` → `"37 6 * * *"`/`"37 7 * * *"` und Kommentare.
- [ ] **Step 2: Sperre als Schritt** `id: sperre` nach der Paketinstallation (öffentlicher Code liegt dort im Arbeitsordner) in `karriere-suche.yml` (vor „Private Firmen suchen“) und `cv-abgleich.yml` (vor „Abgleich“, zusätzlich mit der bestehenden `zeit`-Bedingung); nur der teure Schritt bekommt `&& steps.sperre.outputs.weiter == 'true'` bzw. `if: steps.sperre.outputs.weiter == 'true'`. Workflow-`permissions` um `actions: read` ergänzen. `cv-abgleich.yml` `run-name: ${{ inputs.max_stellen && inputs.max_stellen != '50' && 'Teillauf Probe' || 'CV-Abgleich' }}`.
- [ ] **Step 3: Verify** mit einem Skript im Scratchpad: YAML lädt; jede Cron-Minute ≠ 0; kein alter Cron-Text mehr in den Dateien (`grep -n '"0 [0-9]'`); `lauf_steckbrief._pruefe_umgebaut` für `privat/backup` und `privat/restore-probe` ohne Mängel.
- [ ] **Step 4: Commit** im privaten Worktree – „Zeitpläne weg von :00, Sperre vor Karriere-Suche und CV-Abgleich“.

### Task 4: Doku und Veröffentlichung

**Files:**
- Modify: `docs/superpowers/specs/2026-12-10-taktgeber-design.md` (Präzisierungen P1–P3), `docs/STATUS.md` P100 (Stand), `HANDOFF.md`, Fragenprotokoll.

- [ ] **Step 1:** Spec-Abschnitt „Präzisierungen beim Planen“ mit P1–P3 und Grund ergänzen; P100 auf „Weg A gebaut, Messung 5 Tage ab Merge“ setzen.
- [ ] **Step 2:** `scan_pr.py` 0/0; Review (sonnet: Lauf-Logik, kein Datenverlust-Pfad); öffentlicher PR, Klickfrage Merge; dann privater PR, Klickfrage Merge. Kein Handlauf nötig (Sperre greift nur bei `schedule`).
- [ ] **Step 3:** Nach dem nächsten geplanten Täglichen Lauf: Sperr-Zeile im Log lesen (`weiter: 0 von 1 …`).
