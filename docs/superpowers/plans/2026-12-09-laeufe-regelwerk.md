# Regelwerk gegen fehlgeschlagene Läufe – Plan 1: Fundament + Kontrolllauf

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Gemeinsame Ergebnisregel (`scraper/lauf.py`), Steckbrief aller 21 Läufe (`docs/laeufe.yml`) mit Prüftest und ein täglicher Kontrolllauf je Repo, der ausgebliebene Läufe einmal nachstartet und Handlungsbedarf gebündelt per Telegram meldet.

**Architecture:** Reine Logik in zwei kleinen Modulen (`lauf.py` für das Ende eines Laufs, `waechter.py` für die Kontrolle), GitHub-API und Telegram werden als Funktionen hineingereicht und in Tests ersetzt. Zeitpläne und Zeitgrenzen werden aus den Workflow-Dateien gelesen (eine Quelle), der Steckbrief hält nur, was dort nicht steht. Der Umbau der einzelnen Läufe folgt in eigenen Plänen (Plan 2 ff., beginnend mit Backup).

**Tech Stack:** Python 3.12, `requests`, `pyyaml` (beide schon in `requirements.txt`), pytest über `pruefe_offline.py`, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` (freigegeben Q756; Entscheidungen Q751–Q755).

## Global Constraints

- Keine neuen Pakete, keine neuen Dienste, keine neuen Schlüssel/Secrets (Q755: „Ohne Schlüssel + Wochen-Nachricht“); nur eingebautes `GITHUB_TOKEN` und vorhandene `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`.
- Ergebnisregel Q751: „Rot nur bei Handlungsbedarf“; fremder Ausfall = grün + Notiz; grün ohne Mindestergebnis = rot. Eigene Fehler nie verschlucken.
- Ausgebliebener geplanter Lauf: „einmal automatisch nachstarten“ (Q754), danach nur Meldung.
- Keine Netzzugriffe in Tests; Tests nur über `python -B <wt>/pruefe_offline.py` bzw. gezielt `python -B -m pytest -q -p no:cacheprovider --rootdir <wt> <datei>`; nie nacktes `pytest` (HANDOFF Abschnitt 5). Lokal `PYTHONTZPATH=C:/Users/markg/AppData/Roaming/Python/Python38/site-packages/tzdata/zoneinfo`, Python `C:/Users/markg/AppData/Local/Programs/Python/Python312/python.exe`.
- Keine privaten Daten (Firmen-, Listennamen, Adressen) in `docs/laeufe.yml`, Logs, Telegram-Texten oder Tests; Fehlertexte nur über `fehler.kurzfehler`.
- Zeiten in UTC; Cron-Ausdrücke wie GitHub (UTC, 5 Felder).
- Bau im Worktree `.pruefung/wt-regelwerk` von `origin/main`, ein PR öffentlich + ein PR privat; Push/Merge/erster echter Lauf nur per Klickfrage (Q449). Sperrprüfung `scan_pr.py` vor jedem PR.
- Handstarts der 7 Problem-Läufe sind pausiert (Q753); der erste Wächter-Lauf ist ein neuer Lauf und braucht eine eigene Klickfrage mit Steckbrief-Angaben (Spec 6.6).

## Review Focus

1. GitHub startet geplante Läufe verspätet (bis Stunden) → kein falsches „ausgeblieben“, kein Nachstart, solange der Lauf innerhalb der Toleranz (3 h) noch erscheint. Test in Task 3.
2. Ein nachgestarteter Lauf darf nie ein zweites Mal nachgestartet werden, auch wenn der Wächter am Folgetag dieselbe Lücke sieht. Test in Task 3.
3. GitHub-API antwortet nicht/403/unvollständig → der Wächter meldet „Wächter konnte Läufe nicht lesen“ (rot), nie „alle Läufe ausgeblieben“. Test in Task 4.
4. PyYAML liest den Workflow-Schlüssel `on:` als `True` (YAML 1.1) → Zeitpläne trotzdem gefunden. Test in Task 2 mit den echten Workflow-Dateien.
5. Zwei Cron-Zeilen mit Tor im Job (`cv-abgleich` 06:00/07:00, eine endet sofort grün) und Mehrfach-Crons (`karriere-suche` privat 00–03) → je Zeitfenster ein Lauf erwartet, keiner fälschlich vermisst. Test in Task 3.

---

### Task 1: Ergebnisregel `scraper/lauf.py`

**Files:**
- Create: `scraper/lauf.py`
- Test: `tests/test_lauf.py`

**Interfaces:**
- Produces:
  - `VOLLSTAENDIG = "vollstaendig"`, `TEILWEISE = "teilweise"`, `HANDLUNGSBEDARF = "handlungsbedarf"`
  - `TEILERGEBNIS_SCHRITT = "Teilergebnis (fremder Ausfall)"` – Name des Workflow-Schritts, den umgebaute Läufe nur bei `teilweise` ausführen (`if: steps.<id>.outputs.ausgang == 'teilweise'`); der Wächter erkennt Teilergebnisse daran über die Jobs-API.
  - `ist_fremd(e: BaseException) -> bool`
  - `abschliessen(lauf: str, ergebnis: int, mindest: int, fehler: BaseException | None = None, fortschritt: str = "", senden=telegram.sende) -> int` (Exit-Code)

- [ ] **Step 1: Failing tests schreiben**

```python
@pytest.mark.parametrize("fehler", [
    requests.Timeout(), requests.ConnectionError(),
    requests.HTTPError(response=_antwort(504)), requests.HTTPError(response=_antwort(429)),
    ki.Erschoepft("TPD"), claude_cli.AboLimit("x"), http.RobotsNichtErreichbar("x"),
    fehler_mod.DatenbankFehler("GET", "jobs", status=503)])
def test_fremd_voruebergehend(fehler):
    assert lauf.ist_fremd(fehler)

@pytest.mark.parametrize("fehler", [
    ValueError("x"), KeyError("x"), http.VerbotenDurchRobots("x"),
    requests.HTTPError(response=_antwort(404)), requests.HTTPError(response=_antwort(403)),
    fehler_mod.DatenbankFehler("GET", "jobs", status=400), claude_cli.UngueltigeAntwort("x")])
def test_eigener_fehler_oder_dauerhaft(fehler):
    assert not lauf.ist_fremd(fehler)

def test_vollstaendig(tmp_path, monkeypatch, capsys):  # GITHUB_STEP_SUMMARY/GITHUB_OUTPUT auf tmp_path
    assert lauf.abschliessen("backup", 3, 1, senden=_kein_telegram) == 0
    assert "ERGEBNIS backup vollstaendig 3" in capsys.readouterr().out
    assert "ausgang=vollstaendig" in (tmp_path / "out").read_text()

def test_fremder_ausfall_gruen_mit_notiz(tmp_path, monkeypatch, capsys):
    code = lauf.abschliessen("mandantenliste", 0, 1, requests.HTTPError(response=_antwort(504)),
                             fortschritt="Seite 3 von 30", senden=_kein_telegram)
    assert code == 0
    notiz = (tmp_path / "summary").read_text()
    assert "HTTP 504" in notiz and "Seite 3 von 30" in notiz and "nächster Lauf macht weiter" in notiz
    assert "ausgang=teilweise" in (tmp_path / "out").read_text()

def test_mindestergebnis_verfehlt_ist_rot_und_meldet_sofort(tmp_path, monkeypatch):
    gesendet = []
    assert lauf.abschliessen("pendelzeiten", 0, 1, senden=gesendet.append) == 1
    assert gesendet == ["pendelzeiten: Handlungsbedarf – Mindestergebnis verfehlt (0 < 1)"]

def test_eigener_fehler_rot_ohne_privaten_text(tmp_path, monkeypatch):
    gesendet = []
    assert lauf.abschliessen("linksammlung", 0, 0, ValueError("geheim"), senden=gesendet.append) == 1
    assert "ValueError" in gesendet[0] and "geheim" not in gesendet[0]

def test_ohne_actions_umgebung_kein_absturz(monkeypatch, capsys):  # ohne GITHUB_STEP_SUMMARY/GITHUB_OUTPUT
    assert lauf.abschliessen("x", 1, 1, senden=_kein_telegram) == 0
```

`_antwort(status)` baut ein Objekt mit `status_code`; `_kein_telegram` ruft `pytest.fail`.

- [ ] **Step 2: Laufen lassen, muss fehlschlagen** – `python -B -m pytest -q -p no:cacheprovider --rootdir <wt> <wt>/tests/test_lauf.py` → `ModuleNotFoundError: scraper.lauf`.

- [ ] **Step 3: `scraper/lauf.py` umsetzen**
  - `ist_fremd`: `requests.Timeout`, `requests.ConnectionError`, `http.RobotsNichtErreichbar`, `ki.Erschoepft`, `ki.GroqWeg`, `claude_cli.AboLimit` → True; `requests.HTTPError` bzw. `DatenbankFehler` mit Status ≥ 500 oder 429 → True; alles andere False (auch `VerbotenDurchRobots`, dauerhaft).
  - `abschliessen`: Ausgang `teilweise`, wenn `fehler` fremd; `handlungsbedarf`, wenn `fehler` nicht fremd oder (`fehler is None` und `ergebnis < mindest`); sonst `vollstaendig`. Druckt immer `ERGEBNIS <lauf> <ausgang> <ergebnis>`; hängt an `$GITHUB_OUTPUT` `ausgang=<ausgang>` und an `$GITHUB_STEP_SUMMARY` eine Zeile (bei `teilweise`: `⚠️ <lauf>: fremder Ausfall (<kurzfehler>), <fortschritt>; nächster Lauf macht weiter.`), jeweils nur wenn die Variable gesetzt ist. Bei `handlungsbedarf` genau ein `senden(f"{lauf}: Handlungsbedarf – {grund}")`, `grund` = `kurzfehler(fehler)` oder `Mindestergebnis verfehlt ({ergebnis} < {mindest})`. Rückgabe 1 nur bei `handlungsbedarf`.

- [ ] **Step 4: Tests grün** – derselbe Befehl → alle PASS.

- [ ] **Step 5: Commit** – `git add scraper/lauf.py tests/test_lauf.py`, Nachricht „Regelwerk: Ergebnisregel scraper/lauf.py (Q751)“.

---

### Task 2: Steckbrief `docs/laeufe.yml` + Prüftest

**Files:**
- Create: `docs/laeufe.yml`
- Create: `scraper/steckbrief.py`
- Test: `tests/test_steckbrief.py`

**Interfaces:**
- Consumes: `lauf.TEILERGEBNIS_SCHRITT` (Task 1).
- Produces:
  - `lade(pfad="docs/laeufe.yml") -> dict[str, dict]` (Schlüssel = Workflow-Dateiname ohne `.yml`)
  - `zeitplaene(workflow_datei: Path) -> list[str]` (Cron-Zeilen; behandelt `on` → `True`)
  - `job_minuten(workflow_datei: Path) -> int` (größtes `timeout-minutes` eines Jobs; GitHub-Vorgabe 360, wenn keins)
  - `pruefe(steckbriefe: dict, workflow_ordner: Path, repo: str, tests_ordner: Path | None) -> list[str]` (Liste von Mängeln, leer = in Ordnung)
  - Konstanten `PUFFER_MIN = 15`, `REAKTIONEN = {"wiederholen", "teilweise", "handlungsbedarf"}`

**Format je Eintrag** (`umgebaut: false` = Übergang bis zum Plan des Laufs; dann nur `repo` Pflicht):

```yaml
backup:
  repo: privat            # oeffentlich | privat
  umgebaut: false
  nachstart: ja           # ja | melden  (melden: geplanter Lauf verhält sich anders als ein Handstart mit Standard-Eingaben)
  # ab umgebaut: true zusätzlich Pflicht:
  # dienste: {pg_dump: {verbindung: teilweise, ...}, github_push: {...}}
  # grenzen: {budget_min: 20, datei_mb: 90}
  # mindestergebnis: "Backup-Teile >= 1"
  # fortsetzung: "nicht nötig: ganzer Dump je Lauf"
  # speichern_schritte: ["Änderungen committen"]
```

Alle 21 Einträge anlegen, alle `umgebaut: false`; `nachstart: melden` nur für `einrichtung` (Sonntags-Zeitplan schließt private Firmen ein, ein Handstart mit Standard-Eingaben nicht).

- [ ] **Step 1: Failing tests schreiben**

```python
WF = ROOT / ".github/workflows"

def test_jeder_oeffentliche_workflow_hat_steckbrief_und_umgekehrt():
    sb = steckbrief.lade(ROOT / "docs/laeufe.yml")
    assert steckbrief.pruefe(sb, WF, "oeffentlich", ROOT / "tests") == []
    assert len([n for n, e in sb.items() if e["repo"] == "privat"]) == 6

def test_zeitplan_trotz_on_als_true():
    assert steckbrief.zeitplaene(WF / "taeglich.yml") == ["0 4 * * *"]
    assert steckbrief.zeitplaene(WF / "anzeige-lesen.yml") == []

def test_job_minuten():
    assert steckbrief.job_minuten(WF / "einrichtung.yml") == 350

def test_umgebauter_eintrag_braucht_alle_felder(tmp_path):  # synthetischer Workflow + Steckbrief
    maengel = steckbrief.pruefe({"probe": {"repo": "oeffentlich", "umgebaut": True}}, _wf(tmp_path, timeout=30), "oeffentlich", tmp_path)
    assert {"probe: dienste fehlt", "probe: grenzen fehlt", "probe: mindestergebnis fehlt",
            "probe: fortsetzung fehlt", "probe: speichern_schritte fehlt"} <= set(maengel)

def test_budget_plus_puffer_passt_in_zeitgrenze(tmp_path):
    maengel = steckbrief.pruefe({"probe": _voll(budget_min=20)}, _wf(tmp_path, timeout=30), "oeffentlich", _tests_mit_marker(tmp_path))
    assert "probe: budget_min 20 + 15 > Zeitgrenze 30" in maengel

def test_jeder_ausfall_braucht_test_mit_marker(tmp_path):  # Marker-Text: ausfall("dienst", "fall")
    maengel = steckbrief.pruefe({"probe": _voll(dienste={"cc": {"504": "teilweise"}})}, _wf(tmp_path, timeout=60), "oeffentlich", tmp_path)
    assert 'probe: kein Test für ausfall("cc", "504")' in maengel

def test_unbekannte_reaktion_und_speicherschritt_ohne_always(tmp_path): ...
    # dienste {"cc": {"504": "ignorieren"}} → "probe: cc/504 Reaktion ignorieren unbekannt"
    # speichern_schritte ["Speichern"] mit Schritt ohne always() → "probe: Schritt Speichern läuft nicht nach Fehlern"
```

- [ ] **Step 2: Fehlschlag prüfen** – `test_steckbrief.py` → `ModuleNotFoundError`.
- [ ] **Step 3: `scraper/steckbrief.py` + `docs/laeufe.yml` umsetzen.** Ausfall-Marker: ein Kommentar `# ausfall("<dienst>", "<fall>")` direkt über dem Test; `pruefe` sucht ihn per Textsuche in `tests/*.py` (kein pytest-Marker nötig). Für Einträge mit `repo: privat` prüft `pruefe(..., "oeffentlich", ...)` nur das Format, nicht die Datei (privater Wächter prüft die Gegenrichtung, Task 4).
- [ ] **Step 4: Grün** – Datei-Test + `pruefe_offline.py` gesamt.
- [ ] **Step 5: Commit** „Regelwerk: Steckbrief aller 21 Läufe + Prüftest“.

---

### Task 3: Kontroll-Logik `scraper/waechter.py` (ohne Netz)

**Files:**
- Create: `scraper/waechter.py`
- Test: `tests/test_waechter.py`

**Interfaces:**
- Consumes: `steckbrief.zeitplaene`, `steckbrief.lade` (Task 2), `lauf.TEILERGEBNIS_SCHRITT` (Task 1).
- Produces:
  - `TOLERANZ = timedelta(hours=3)`, `FENSTER = timedelta(hours=24)`
  - `cron_zeitpunkte(cron: str, von: datetime, bis: datetime) -> list[datetime]` (UTC; Felder: Zahl, `*`, `a-b`, Liste mit `,`)
  - `befunde(jetzt: datetime, plaene: dict[str, list[str]], laeufe: dict[str, list[dict]], steckbriefe: dict, teilweise_serie: dict[str, int]) -> list[dict]` – jeder Befund `{"art": "ausgeblieben"|"rot"|"abgebrochen"|"teilweise_serie"|"grenze"|"steckbrief", "lauf": str, "text": str, "nachstarten": bool}`
  - `nachricht(befunde: list[dict], repo: str) -> str | None` (None, wenn keine Befunde)

`laeufe[name]` sind Dicts wie die GitHub-API sie liefert: `event`, `created_at`, `conclusion`, `status`, `actor.login`, `id`.

- [ ] **Step 1: Failing tests schreiben**

```python
J = datetime(2026, 12, 10, 10, 17, tzinfo=UTC)  # Wächterzeit

def test_cron_zeitpunkte():
    assert waechter.cron_zeitpunkte("0 0-3 * * 0,2-6", J - FENSTER, J) == [datetime(2026,12,10,h,0,tzinfo=UTC) for h in range(4)]
    assert waechter.cron_zeitpunkte("0 21 * * 0", J - FENSTER, J) == []  # 09.12. ist Mittwoch

def test_ausgeblieben_wird_einmal_nachgestartet():
    b = waechter.befunde(J, {"taeglich": ["0 4 * * *"]}, {"taeglich": []}, SB, {})
    assert b == [{"art": "ausgeblieben", "lauf": "taeglich", "text": "geplant 04:00 UTC, kein Lauf", "nachstarten": True}]

def test_verspaetet_innerhalb_toleranz_ist_kein_befund():
    assert waechter.befunde(J, {"taeglich": ["0 4 * * *"]}, {"taeglich": [_lauf("schedule", "06:59", "success")]}, SB, {}) == []

def test_schon_nachgestartet_nur_noch_melden():  # dispatch von github-actions[bot] nach dem Zeitpunkt
    b = waechter.befunde(J, {"taeglich": ["0 4 * * *"]}, {"taeglich": [_lauf("workflow_dispatch", "10:20", "failure", bot=True)]}, SB, {})
    assert b[0]["nachstarten"] is False

def test_nachstart_melden_aus_steckbrief():  # einrichtung: nachstart: melden
    ...  # → nachstarten False

def test_zwei_crons_mit_tor_und_mehrfach_crons_vollstaendig():
    ...  # cv-abgleich 06:00 + 07:00 je ein schedule-Lauf (einer grün nach 10 s) → []

def test_rot_nur_fuer_nicht_umgebaute_oder_abgebrochene():
    # umgebaut: true + failure → kein Befund (Lauf hat selbst gemeldet)
    # umgebaut: false + failure → "rot"; umgebaut: true + cancelled → "abgebrochen"

def test_teilweise_drei_mal_in_folge_ist_handlungsbedarf():
    b = waechter.befunde(J, {}, {}, SB, {"mandantenliste": 3})
    assert b[0]["art"] == "teilweise_serie"

def test_nachricht_buendelt_und_ist_none_ohne_befunde():
    assert waechter.nachricht([], "oeffentlich") is None
    assert waechter.nachricht(b_zwei, "oeffentlich").count("\n- ") == 2
```

- [ ] **Step 2: Fehlschlag prüfen.**
- [ ] **Step 3: Umsetzen.** Erwartete Zeitpunkte: alle Cron-Zeitpunkte in `[jetzt − FENSTER − TOLERANZ, jetzt − TOLERANZ]`; erfüllt, wenn ein Lauf mit `event == "schedule"` in `[t, t + TOLERANZ]` erzeugt wurde oder (für die Nachstart-Prüfung) irgendein Lauf nach `t`. `nachstarten` nur, wenn Steckbrief `nachstart: ja` und kein `workflow_dispatch`-Lauf mit `actor.login == "github-actions[bot]"` nach `t` existiert. Rot/abgebrochen nur für `event in {"schedule", "workflow_dispatch"}` und Läufe im Fenster. Im Code als `shortcut:` vermerken: Tag-im-Monat und Wochentag gleichzeitig eingeschränkt (Cron-ODER-Regel) wird nicht unterstützt und wirft `ValueError`; heute nutzt kein Workflow das.
- [ ] **Step 4: Grün** (Datei + Gesamtsuite).
- [ ] **Step 5: Commit** „Regelwerk: Kontroll-Logik (ausgeblieben, rot, Teilergebnis-Serie)“.

---

### Task 4: Wächter-Hauptprogramm mit GitHub-API, Grenzen und Wochenbericht

**Files:**
- Modify: `scraper/waechter.py`
- Test: `tests/test_waechter.py`

**Interfaces:**
- Consumes: Task 1–3.
- Produces: `main(argv: list[str] | None = None, get=requests.get, post=requests.post, senden=telegram.sende, jetzt=None) -> int`; Aufruf `python -m scraper.waechter --repo <owner/name> --workflows <ordner> --art oeffentlich|privat [--partner <owner/name>] [--wochenbericht]`.

Ablauf: je geplantem Workflow `GET /repos/{repo}/actions/workflows/{datei}/runs?created=>=<jetzt-28h>&per_page=100` (Header wie `gesundheit.melde_issues`: Bearer `GITHUB_TOKEN`, `allow_redirects=False`, `timeout=20`, Seiten bis < 100); für umgebaute Workflows die letzten 3 Läufe → `GET .../runs/{id}/jobs`, Teilergebnis = Schritt `TEILERGEBNIS_SCHRITT` mit `conclusion == "success"` → `teilweise_serie`. Nachstart: `POST /repos/{repo}/actions/workflows/{datei}/dispatches` `{"ref": "main"}`; 204 = gut, sonst Befund-Text ergänzt „Nachstart fehlgeschlagen (HTTP n)“. Nur `--art privat`: (a) Repo-Größe `GET /repos/{repo}` `.size` (KB) ≥ 80 % von 1 GB → Befund `grenze`; (b) größte Datei `GET /repos/{repo}/git/trees/main?recursive=1` ≥ 80 MB → `grenze`; (c) Actions-Minuten des Monats: Summe je Lauf `ceil((updated_at − run_started_at)/60 s)` × Anzahl Jobs der Workflow-Datei (Schätzung eher zu hoch) ≥ 80 % von 2.000 → `grenze`; (d) Gegenrichtung Steckbrief: jede Datei in `--workflows` hat einen Eintrag mit `repo: privat`, sonst Befund `steckbrief`; (e) `--partner`: hat `waechter.yml` des Partners in den letzten 26 h einen Lauf? sonst Befund; (f) `--wochenbericht` und Sonntag: Telegram „Wächter privat: N von 7 Tagen kontrolliert, M Befunde“ auch ohne Befunde. Befunde → genau eine `senden(nachricht(...))`. Exit 1, wenn die API nicht lesbar war („Wächter konnte Läufe nicht lesen“, ebenfalls gemeldet) – nie „alles ausgeblieben“.

- [ ] **Step 1: Failing tests** (Fake-`get`/`post` mit festen Antworten):
  - `test_api_fehler_meldet_lesefehler_statt_ausgeblieben` (403 auf runs → Exit 1, genau eine Nachricht mit „konnte Läufe nicht lesen“, kein „ausgeblieben“)
  - `test_nachstart_ruft_dispatch_einmal` (ausgeblieben → genau ein POST auf `.../workflows/taeglich.yml/dispatches` mit `{"ref": "main"}`)
  - `test_nachstart_403_wird_gemeldet_nicht_abgestuerzt`
  - `test_privat_grenzen_repo_groesse_und_datei` (size 850000 → Befund; Datei 85 MB → Befund; 70 MB → keiner)
  - `test_privat_minuten_schaetzung` (Läufe mit 61 s und 2 Jobs → 4 Minuten)
  - `test_partner_waechter_fehlt_wird_gemeldet`
  - `test_wochenbericht_nur_sonntags_auch_ohne_befunde`
  - `test_ohne_befunde_keine_nachricht_exit_0`
- [ ] **Step 2: Fehlschlag prüfen.**
- [ ] **Step 3: Umsetzen** (Werte: 1 GB = 1.048.576 KB, 80 MB Datei, 2.000 Minuten, 26 h Partner).
- [ ] **Step 4: Grün** (Datei + Gesamtsuite).
- [ ] **Step 5: Commit** „Regelwerk: Wächter mit Nachstart, Grenzen, Wochenbericht“.

---

### Task 5: Workflows `waechter.yml` (öffentlich + privat)

**Files:**
- Create: `.github/workflows/waechter.yml` (öffentlich)
- Create (privates Repo, eigener Worktree `wt-privat-waechter` im Scratchpad wie `wt-privat-backup`): `.github/workflows/waechter.yml`
- Modify: `docs/laeufe.yml` (Eintrag `waechter` öffentlich; privater Eintrag `waechter` mit `repo: privat`)
- Test: `tests/test_waechter_workflow.py`

**Interfaces:** Consumes `python -m scraper.waechter` (Task 4).

Öffentlich: `schedule: cron "17 10 * * *"` (ungerade Minute, nach Täglichem Lauf ~09:30 und Backup), `workflow_dispatch`, `permissions: {contents: read, actions: write}`, `concurrency: waechter`, `timeout-minutes: 10`, Checkout/Setup-Python mit denselben gepinnten SHAs wie `linksammlung.yml`, `pip install -r requirements.txt` wie alle Läufe, Aufruf `--art oeffentlich --repo ${{ github.repository }} --workflows .github/workflows`, Env `GITHUB_TOKEN: ${{ github.token }}`, `TELEGRAM_*`.
Privat: wie privates Muster (Checkout öffentlich `ref: main` + privat nach `privat/`), Cron `"47 10 * * *"`, `--art privat --workflows privat/.github/workflows --partner testgaly99/jobradar --wochenbericht`.

- [ ] **Step 1: Failing test** `test_waechter_workflow_rechte_und_zeit`: liest öffentliche Datei; `permissions == {"contents": "read", "actions": "write"}`, `timeout-minutes <= 10`, Cron-Minute ≠ 0, Aufruf enthält `--art oeffentlich`, keine weiteren Secrets als `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`.
- [ ] **Step 2–4:** Fehlschlag, anlegen, grün; Steckbrief-Test aus Task 2 bleibt grün (neuer Eintrag).
- [ ] **Step 5: Commit** öffentlich „Regelwerk: Wächter-Workflow“; privat „Wächter privat (Regelwerk Plan 1)“ (privates Repo, kein Test dort – Prüfung durch öffentlichen Workflow-Test der gemeinsamen Logik).

---

### Task 6: Doku, Prüfung, Übergabe an den Nutzer

**Files:**
- Modify: `docs/STATUS.md` (P-Punkt „Regelwerk Plan 1“ mit Nicht-geprüft-Liste), `HANDOFF.md`, `docs/agenten-protokoll.md` (Testzahlen)
- Modify nach Klickfrage: `CLAUDE.md` Abschnitt 7 und `AGENTS.md` (Prozessregel Spec 6.6) – CLAUDE.md-Regel: Änderung nur nach Rückfrage.

- [ ] **Step 1:** `/ponytail-review` bzw. Review-Helfer über den ganzen Zweig; Befunde beheben.
- [ ] **Step 2:** Gesamtsuite `pruefe_offline.py` grün, Zahl ins Agentenprotokoll; Sperrprüfung `scan_pr.py` 0 (öffentlich) und Sichtprüfung der privaten Datei.
- [ ] **Step 3:** Klickfragen einzeln: (a) Prozessregel in CLAUDE.md/AGENTS.md eintragen? (b) öffentlichen PR hochladen + mergen? (c) privaten PR hochladen + mergen? (d) ersten Wächter-Lauf je Repo von Hand starten – Frage nennt „Steckbrief geprüft: Dienste GitHub-API, Telegram; Ausfälle API 403/5xx → Lesefehler-Meldung; Grenzen 10 min“.
- [ ] **Step 4:** Nach dem ersten Lauf: Log und Telegram prüfen (erwartet: Befunde für die heute bekannten Lücken, z. B. rote Läufe der letzten 24 h); Ergebnis in HANDOFF; danach Plan 2 (Backup) schreiben.

## Nicht in Plan 1 (folgt in den Lauf-Plänen)

Umbau der einzelnen Läufe auf `lauf.abschliessen` und `TEILERGEBNIS_SCHRITT`, Aufnahmen echter Antworten (Spec 6.3) und Ausfalltests je Dienst, Vorab-Hochrechnung im Lauf und Robots-Vorabprüfung (Spec 6.4), Kontingente aus Ergebniszeilen, Zeitbudget aus Job-Zeitgrenze abgeleitet. Reihenfolge Spec 6.7: Backup, Täglicher Lauf, Einrichtung, private Karriere-Suche, Mandantenliste/Common Crawl, Linksammlung (mit zurückgehaltenem 34d259d), Pendelzeiten; danach die übrigen 14. Erfolgsmessung Spec 6.8 (14 Tage nach dem letzten der 7 Lauf-Pläne, ausgewertet aus den Wächter-Meldungen) ist Abschluss-Schritt des letzten Lauf-Plans.
