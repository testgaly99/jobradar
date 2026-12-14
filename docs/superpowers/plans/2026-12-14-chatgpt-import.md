# ChatGPT-Import Karriereseiten – Umsetzungsplan (Q809-Zusatz)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Die ChatGPT-Ergebnisdateien (`korrekturen-teil-*.csv`, privat) mit denselben Prüfungen wie die Claude-Websuche belegen und übernehmen: private Firmen direkt in die Datenbank, öffentliche Firmen (in `data/companies.csv`) als Korrekturzeilen für einen PR.

**Architecture:** Ein neuer Einstieg `chatgpt(ordner, …)` in `scraper/karriere_suche.py` liest die CSVs, bildet je Firma eine Antwort wie die der Claude-Websuche und schickt sie durch die vorhandene Kette `pruefe_antwort` → `belegt` → `uebernehmen`. Kein neues Modul, keine neue Abhängigkeit, keine KI. Ein neuer privater Workflow (nur Handstart) führt ihn auf GitHub Actions aus; die öffentlichen Korrekturzeilen stehen im Lauf-Log, Claude macht daraus einen PR.

**Tech Stack:** Python 3.12 (`csv`, `pathlib`, `time`), vorhandene Module `scraper.karriere_suche`, `scraper.einrichtung`, `scraper.db`, `scraper.http`; GitHub Actions (privates Repo).

**Spec:** Q809 (`docs/fragen-und-antworten.md`: „Alle 6 Teile, dann 1 Lauf“; Zusatz CSV → `pruefe_antwort/belegt/uebernehmen`; Upload und Laufstart je Klickfrage; Q305/Q365 ohne Frage). Eingabeformat: `jobradar-privat/docs-privat/karriereseiten-chatgpt-2026-12-11/ANLEITUNG.md` (Spalten `name,feld,wert,quelle`; je Firma genau eine `careers_url`-Zeile, dazu eine `website`-Zeile nur bei leerer oder falscher Eingabe-Website). Verhalten: Abschnitt „Verhalten“ unten.

## Global Constraints

- Nur offizielle Quellen, dieselben Regeln wie die Claude-Websuche (`pruefe_antwort`: Firmendomain, kein Jobportal, Sperrhosts; `belegt`: Belegseite auf der Firmendomain verlinkt die Karriereadresse, bei unbekannter Website Firmenname auf Seite oder Impressum, Q634). Keine Lockerung in diesem Paket.
- Abrufe nur auf GitHub Actions, nie vom PC des Nutzers (CLAUDE.md 3.8). `belegt` nutzt `http.hole` mit robots, Zielschutz und 1 Anfrage/s je Domain.
- Firmen- und Listennamen nur im privaten Repo: CSVs, Lauf-Log und Workflow liegen privat; im öffentlichen Repo nur Code, Tests mit Beispielnamen (`Beispiel`, `Privat`) und der Steckbrief ohne Firmennamen.
- Läufe-Regelwerk Q760: Steckbrief `privat/chatgpt-import` in `docs/laeufe.yml` vollständig (`umgebaut: true`), je Ausfall ein Test mit Marker `# ausfall("<dienst>", "<fall>")`, `tests/test_lauf_steckbrief.py` grün.
- Bau in Worktrees ab `origin/main` (öffentlich `.pruefung/wt-chatgpt-import`, privat Scratchpad-Worktree), absolute Pfade, kein `cd`; Tests nur über `python -B <wt>/pruefe_offline.py -k karriere_suche` bzw. Dateipfade (nie nacktes `pytest`).
- Kein Hochladen, kein Lauf ohne Klickfrage.

## Verhalten (Spec dieses Pakets)

1. Eingabe: alle `korrekturen-teil-*.csv` im Ordner (sortiert). Je `name` höchstens eine Antwort: `careers_url` aus der `careers_url`-Zeile (Pflicht; Namen ohne sie werden ignoriert), `website` aus der `website`-Zeile, sonst die Website der Firma aus der Datenbank, `quelle` aus der `careers_url`-Zeile.
2. Firmen: private Firmen aus `db.db_firmen()` ohne die Namen aus `db.oeffentliche_firmennamen()`; öffentliche Firmen aus `data/companies.csv` mit angewandten Korrekturen (`wende_korrekturen_an`), nur die, die in der Datenbank sind. Name muss Zeichen für Zeichen stimmen.
3. Übersprungen (kein Abruf), mit Grund im Log: `unbekannt` (Name in keiner Liste), `aktiv` (`status == 'aktiv'` oder `aktiv in (True, 'ja')`), `vergeben` (Status nicht offen, Diagnose `keine_stellen_de` oder `anbieter_*`; gleiche Regel wie `kandidaten`), `eingetragen` (Firma hat schon genau diese `careers_url`).
4. Abgelehnt, mit Grund im Log: `Regel` (`pruefe_antwort` liefert nichts; dazu zählen abweichende Website bei bekannter Website, Jobportale, Karriere-Host weder Firmendomain noch bekanntes Bewerbersystem) und `Beleg` (`belegt` ist falsch: Belegseite verlinkt die Adresse nicht, Firmenname fehlt, robots/403/Zeitüberschreitung).
5. Übernommen: privat `uebernehmen('privat', …)` (setzt `website`, `careers_url`, `status: offen`, `status_grund: ''`) plus Suchstand `websuche_treffer` mit `such_hash` der neuen Werte (wie `main`); öffentlich `uebernehmen('oeffentlich', …, ausgabe)` als Zeilen `name,feld,wert,quelle` mit `quelle = "ChatGPT <Datum>: <URL>"`, ohne Suchstand (wie `main`: erst der gemergte PR zählt).
6. Zeitbudget `budget_min` (Standard 100): ist es verbraucht, werden die restlichen Firmen als `vertagt` gezählt und nicht abgerufen; ein zweiter Lauf überspringt die schon eingetragenen Firmen (Regel 3) und holt den Rest nach.
7. Abschlusszeile im Log: `ChatGPT-Import: geprüft N, privat P, öffentlich O, abgelehnt A, übersprungen U, vertagt V`; davor je Firma `ChatGPT-Import abgelehnt (Regel|Beleg): <name>` bzw. `ChatGPT-Import übersprungen (<grund>): <name>`. Rückgabe 0; bei `OSError`/`RuntimeError`/`ValueError` aus Datenbank oder Dateien `ChatGPT-Import fehlgeschlagen; <Fehler>` und Rückgabe 1 (Abruf-Fehler einer Firmenseite fängt `belegt` selbst → nur diese Firma abgelehnt).
8. Nicht-Ziele (bewusst, Klickfrage Q820 nennt sie): keine Lockerung der Regeln für Karriere-Hosts auf fremden Domains (die Ablehnliste des ersten Laufs zeigt, ob sich das lohnt); abweichende Websites aus ChatGPT werden bei bekannter Website abgelehnt und nur protokolliert; Q305 (Russland) und Q365 (Dubletten) werden vor dem Lauf per Hand an den CSVs geprüft, nicht im Code.

## Review Focus

1. CSV mit BOM, CRLF oder Kommas in Anführungszeichen (ChatGPT-Download, vom Nutzer gespeichert) → `lies_chatgpt` liest `utf-8-sig`, `newline=''`; Test `test_lies_chatgpt_eine_antwort_je_firma` schreibt BOM + CRLF.
2. Firma inzwischen aktiv oder schon mit dieser Adresse eingetragen (Einrichtung lief seit 11.12. nachts) → kein Abruf, kein Schreiben; Test `test_chatgpt_lehnt_ab_und_ueberspringt` zählt Aufrufe von `holen`.
3. Firma ohne bekannte Website, ChatGPT liefert Website + Karriereseite → angenommen, wenn `belegt` den Firmennamen auf der Belegseite findet; Test `test_chatgpt_privat_in_db_oeffentlich_als_korrekturzeilen` (Firma `OhneWebsite`).
4. Lauf bricht mittendrin ab (Zeitgrenze, Runner) → zweiter Lauf ist gefahrlos (Regel 3); Test `test_chatgpt_budget_vertagt`.
5. Datenbank antwortet 5xx mitten im Lauf → Abbruch mit Rückgabe 1 und Fehlerzeile, nichts halb geschrieben je Firma (`uebernehmen` schreibt je Firma einen PATCH); Test `test_chatgpt_supabase_ausfall_bricht_ab`.

---

### Task 1: CSV lesen

**Files:**
- Modify: `scraper/karriere_suche.py` (neue Funktion nach `uebernehmen`)
- Test: `tests/test_karriere_suche.py`

**Interfaces:**
- Produces: `lies_chatgpt(ordner) -> list[dict]`, je Eintrag `{'name': str, 'website': str | None, 'careers_url': str, 'quelle': str}`; Reihenfolge = Dateien sortiert, darin Zeilenreihenfolge; derselbe Name in zwei Dateien: die spätere gewinnt (Teile sind disjunkt, kein Fehler).

- [ ] **Step 1: Test schreiben**

```python
def test_lies_chatgpt_eine_antwort_je_firma(tmp_path):
    kopf = 'name,feld,wert,quelle\r\n'
    (tmp_path / 'korrekturen-teil-2.csv').write_bytes(('﻿' + kopf
        + 'Zwei,careers_url,https://jobs.zwei.example,https://zwei.example/karriere\r\n').encode('utf-8'))
    (tmp_path / 'korrekturen-teil-1.csv').write_bytes((kopf
        + '"Eins, AG",website,https://eins.example,https://eins.example/impressum\r\n'
        + '"Eins, AG",careers_url,https://eins.example/jobs,https://eins.example/karriere\r\n'
        + 'NurWebsite,website,https://nur.example,https://nur.example\r\n').encode('utf-8'))
    assert k.lies_chatgpt(tmp_path) == [
        {'name': 'Eins, AG', 'website': 'https://eins.example', 'careers_url': 'https://eins.example/jobs', 'quelle': 'https://eins.example/karriere'},
        {'name': 'Zwei', 'website': None, 'careers_url': 'https://jobs.zwei.example', 'quelle': 'https://zwei.example/karriere'}]
```

- [ ] **Step 2: Test ausführen, erwartet FAIL** – `python -B <wt>/pruefe_offline.py <wt>/tests/test_karriere_suche.py -k lies_chatgpt` → `AttributeError: … has no attribute 'lies_chatgpt'`

- [ ] **Step 3: `lies_chatgpt(ordner)` in `scraper/karriere_suche.py` implementieren** – `csv.DictReader` über `sorted(Path(ordner).glob('korrekturen-teil-*.csv'))`, `open(..., encoding='utf-8-sig', newline='')`, Werte mit `.strip()`; `dict` nach Name, am Ende nur Namen mit `careers_url`.

- [ ] **Step 4: Test ausführen, erwartet PASS**

- [ ] **Step 5: Commit** – `git -C <wt> add scraper/karriere_suche.py tests/test_karriere_suche.py && git -C <wt> commit -m "ChatGPT-Import: Korrektur-CSVs lesen"`

### Task 2: Prüfen und übernehmen

**Files:**
- Modify: `scraper/karriere_suche.py` (`kandidaten` Zeilen 33–39 → Hilfsfunktion; neue Funktion `chatgpt`; `__main__`)
- Test: `tests/test_karriere_suche.py`

**Interfaces:**
- Consumes: `lies_chatgpt` (Task 1); vorhandene `pruefe_antwort(antwort, buendel)`, `belegt(antwort, firma, holen)`, `uebernehmen(modus, funde, pfad, db)`, `such_hash`, `sperrhosts`, `hostname`, `lade_unternehmen`, `wende_korrekturen_an`; DB: `db.db_firmen()`, `db.oeffentliche_firmennamen()`, `db.firmen_diagnosen()`, `db.setze_einrichtung`, `db.speichere_suchstand` (Fakes wie `umgebung()` im Test).
- Produces: `_vergeben(f, diagnosen) -> bool` (wahr, wenn Status nicht offen, Diagnose `keine_stellen_de` oder `anbieter_*`; `kandidaten` ruft sie auf, Verhalten unverändert); `chatgpt(ordner, db=datenbank, holen=http.hole, heute=None, korrektur_pfad='data/firmen_korrekturen.csv', ausgabe=None, budget_min=100) -> int`; Kommandozeile `python -m scraper.karriere_suche chatgpt <ordner> [<ausgabe>]`.

- [ ] **Step 1: Tests schreiben** (Fakes `umgebung`, `belege`, `FIRMA`, `ANTWORT` wiederverwenden; CSV je Test über `lies_chatgpt`-Format in `tmp_path / 'chatgpt'`)

```python
def test_chatgpt_privat_in_db_oeffentlich_als_korrekturzeilen(tmp_path, capsys):
    # Firmen: 'Beispiel' (öffentlich, in companies.csv), 'Privat' (nur DB), 'OhneWebsite' (nur DB, website '')
    # CSV: Beispiel careers_url https://jobs.beispiel.example; Privat careers_url …; OhneWebsite website https://ohne.example + careers_url https://ohne.example/jobs
    # holen: belege() für beispiel/privat; für ohne.example Seite mit Firmenname 'OhneWebsite' im Text und Link auf /jobs
    assert k.chatgpt(ordner, db=db, holen=holen, heute=date(2026, 12, 20), korrektur_pfad=pfad, ausgabe=tmp_path / 'aus.csv') == 0
    assert patches == [('Privat', {...}), ('OhneWebsite', {'website': 'https://ohne.example', 'careers_url': 'https://ohne.example/jobs', 'status_grund': '', 'status': 'offen'})]
    assert db.staende['Privat']['hash'] == k.such_hash({**private, 'careers_url': ANTWORT['careers_url']})
    assert (tmp_path / 'aus.csv').read_text(encoding='utf-8-sig') == 'name,feld,wert,quelle\nBeispiel,website,https://beispiel.example,ChatGPT 2026-12-20: https://beispiel.example/karriere\nBeispiel,careers_url,https://jobs.beispiel.example,ChatGPT 2026-12-20: https://beispiel.example/karriere\n'
    assert not pfad.exists()  # data/firmen_korrekturen.csv bleibt unberührt
    assert 'ChatGPT-Import: geprüft 3, privat 2, öffentlich 1, abgelehnt 0, übersprungen 0, vertagt 0' in capsys.readouterr().out

def test_chatgpt_lehnt_ab_und_ueberspringt(tmp_path, capsys):
    # 'Fremd' careers_url https://fremde.example/jobs → abgelehnt (Regel); 'Unbelegt' → holen liefert Seite ohne Link → abgelehnt (Beleg)
    # 'Aktiv' status aktiv; 'Fertig' careers_url schon gleich; 'Unbekannt' nicht in DB → je übersprungen (aktiv|eingetragen|unbekannt)
    # 'Workday' mit diagnosen {'Workday': 'anbieter_workday'} → übersprungen (vergeben)
    aufrufe = []  # holen zählt; erwartet: nur 'Unbelegt' wird abgerufen
    assert k.chatgpt(...) == 0 and patches == [] and not (tmp_path / 'aus.csv').exists() and aufrufe == ['https://unbelegt.example/karriere']
    out = capsys.readouterr().out
    for zeile in ('abgelehnt (Regel): Fremd', 'abgelehnt (Beleg): Unbelegt', 'übersprungen (aktiv): Aktiv', 'übersprungen (eingetragen): Fertig',
                  'übersprungen (unbekannt): Unbekannt', 'übersprungen (vergeben): Workday'):
        assert 'ChatGPT-Import ' + zeile in out
    assert 'geprüft 6, privat 0, öffentlich 0, abgelehnt 2, übersprungen 4, vertagt 0' in out

def test_chatgpt_budget_vertagt(tmp_path, capsys):
    assert k.chatgpt(..., budget_min=0) == 0 and patches == [] and 'vertagt 1' in capsys.readouterr().out

# ausfall("firmenseite", "robots")
# ausfall("firmenseite", "403")
# ausfall("firmenseite", "timeout")
def test_chatgpt_firmenseite_ausfall_nur_diese_firma(tmp_path, capsys):
    # holen: 'A' → raise http.VerbotenDurchRobots, 'B' → raise OSError('403') (prüfen: welche Ausnahme wirft scraper/http.py bei 403/Timeout; belegt fängt OSError und VerbotenDurchRobots), 'C' → belege()
    assert k.chatgpt(...) == 0 and [p[0] for p in patches] == ['C']
    assert 'abgelehnt (Beleg): A' in out and 'abgelehnt (Beleg): B' in out

# ausfall("supabase", "5xx")
def test_chatgpt_supabase_ausfall_bricht_ab(tmp_path, capsys):
    def kaputt(*a):
        raise OSError('502')
    db.setze_einrichtung = kaputt
    assert k.chatgpt(...) == 1 and 'ChatGPT-Import fehlgeschlagen' in capsys.readouterr().out
```

- [ ] **Step 2: Tests ausführen, erwartet FAIL** – `python -B <wt>/pruefe_offline.py <wt>/tests/test_karriere_suche.py -k chatgpt` → `AttributeError: … 'chatgpt'`

- [ ] **Step 3: `_vergeben(f, diagnosen)` aus `kandidaten` herausziehen** (Zeilen 33–39: `status`-Prüfung, `diagnosen.get(name) or f.get('diagnose')`, `keine_stellen_de`, `anbieter_`), `kandidaten` ruft sie auf; `python -B <wt>/pruefe_offline.py <wt>/tests/test_karriere_suche.py` bleibt grün.

- [ ] **Step 4: `chatgpt(...)` implementieren** – Ablauf wie „Verhalten“ 2–7: Firmenlisten laden (wie `main`, beide Modi in einem Durchlauf), `frist = time.monotonic() + budget_min * 60`, je Antwort aus `lies_chatgpt`: Grund für Überspringen → Zeile und weiter; Frist verbraucht (`time.monotonic() >= frist`) → `vertagt`; `a = {name, website: csv or firma['website'], careers_url, quelle}`; `pruefe_antwort([a], [firma])` leer → `Regel`; `not belegt(a, firma, holen)` → `Beleg`; sonst `uebernehmen(modus, [dict(name=…, felder={'website': a['website'], 'careers_url': a['careers_url']}, quelle=f"ChatGPT {heute.isoformat()}: {a['quelle']}", gesperrt=sorted(sperrhosts(firma)), suchstand=staende.get(name, {}))], Path(ausgabe or korrektur_pfad), db)`, privat zusätzlich `db.speichere_suchstand(name, 'websuche_treffer', {'hash': such_hash(dict(firma, website=a['website'], careers_url=a['careers_url'])), 'am': heute.isoformat(), 'gesperrte_hosts': sorted(sperrhosts(firma))})`. Ganzer Durchlauf in `try/except (OSError, RuntimeError, ValueError)` wie `main`. Nur `print(..., flush=True)`.

- [ ] **Step 5: `__main__` erweitern** – `if len(sys.argv) >= 3 and sys.argv[1] == 'chatgpt': raise SystemExit(chatgpt(sys.argv[2], ausgabe=sys.argv[3] if len(sys.argv) > 3 else None))` vor dem bestehenden Aufruf.

- [ ] **Step 6: Tests ausführen, erwartet PASS** – `python -B <wt>/pruefe_offline.py <wt>/tests/test_karriere_suche.py <wt>/tests/test_karriere_workflow.py`

- [ ] **Step 7: Commit** – `git -C <wt> commit -am "ChatGPT-Import: Antworten prüfen, belegen und übernehmen"`

### Task 3: Privater Workflow und Steckbrief

**Files:**
- Create (privat): `.github/workflows/chatgpt-import.yml`
- Modify (öffentlich): `docs/laeufe.yml` (Eintrag `privat/chatgpt-import`), `tests/test_lauf_steckbrief.py:46` (private Einträge `== 9` → `== 10`)

**Interfaces:**
- Consumes: Kommandozeile aus Task 2; Marker-Kommentare aus Task 2 (`firmenseite` robots/403/timeout, `supabase` 5xx).

- [ ] **Step 1: Steckbrief-Test anpassen und ausführen, erwartet FAIL** – Zahl 9 → 10 in `test_jeder_oeffentliche_workflow_hat_steckbrief_und_umgekehrt`; `python -B <wt>/pruefe_offline.py <wt>/tests/test_lauf_steckbrief.py` → `assert 9 == 10`

- [ ] **Step 2: Eintrag in `docs/laeufe.yml`** (alphabetisch bei den `privat/`-Einträgen):

```yaml
privat/chatgpt-import:
  repo: privat
  umgebaut: true
  nachstart: melden  # nur Handstart (Q809); Wiederholung überspringt eingetragene und aktive Firmen
  dienste:
    supabase: {5xx: handlungsbedarf}
    firmenseite: {robots: teilweise, "403": teilweise, timeout: teilweise}
  grenzen: {budget_min: 100}
  mindestergebnis: "Logzeile 'ChatGPT-Import: geprüft N, …' und Block '--- chatgpt-korrekturen.csv ---'"
  fortsetzung: "Lauf erneut starten; eingetragene, aktive und vergebene Firmen werden übersprungen"
  speichern_schritte: ["Korrekturzeilen ausgeben"]
```

- [ ] **Step 3: Test ausführen, erwartet PASS**; Commit öffentlich – `git -C <wt> commit -am "Steckbrief privat/chatgpt-import"`

- [ ] **Step 4: Workflow im privaten Worktree anlegen** – `name: ChatGPT-Import Karriereseiten`; `on: workflow_dispatch` mit Eingabe `ordner` (type string, default `docs-privat/karriereseiten-chatgpt-2026-12-11`); `permissions: contents: read`; `concurrency: group: private-karriere-suche, cancel-in-progress: false` (nie gleichzeitig mit der Karriere-Suche, gleiche Firmeneinträge); Job `import`, `timeout-minutes: 120`; Schritte: Checkout öffentlich (`repository: testgaly99/jobradar`, `ref: main`, `persist-credentials: false`, Pin `3d3c42e5aac5ba805825da76410c181273ba90b1 # v7`), Checkout privat (`path: privat`, `persist-credentials: false`, gleicher Pin), `setup-python` 3.12 (Pin `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0`), `pip install -r requirements.txt`, Schritt „ChatGPT-Antworten prüfen und übernehmen“: `run: python -m scraper.karriere_suche chatgpt "privat/$ORDNER" chatgpt-korrekturen.csv` mit `env: ORDNER: ${{ inputs.ordner }}`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (Eingabe nur über die Umgebung, nie als Ausdruck im Skript); Schritt „Korrekturzeilen ausgeben“ mit `if: always()`: `echo '--- chatgpt-korrekturen.csv ---'; cat chatgpt-korrekturen.csv 2>/dev/null || echo '(keine)'; echo '--- Ende ---'`.

- [ ] **Step 5: Privat prüfen** – `python -m unittest werkzeuge.test_workflows` im privaten Worktree bleibt `6 OK` (neue Datei wird dort nicht geprüft); `python -c "import yaml,sys; yaml.safe_load(open(sys.argv[1], encoding='utf-8'))" <wt-privat>/.github/workflows/chatgpt-import.yml` ohne Fehler; Sperrprüfung `python -I jobradar-privat/docs-privat/scan_pr.py <wt> jobradar-privat/docs-privat/sperrbegriffe.txt` 0/0 für den öffentlichen Worktree.

- [ ] **Step 6: Commit privat** – `git -C <wt-privat> add .github/workflows/chatgpt-import.yml && git -C <wt-privat> commit -m "ChatGPT-Import: Handlauf (Q809)"`

### Task 4: Doku und Abnahme

**Files:**
- Modify: `docs/STATUS.md` (To-do 72, P6), `docs/ENTSCHEIDUNGEN.md`, `docs/agenten-protokoll.md` (Testzahlen), `HANDOFF.md`

- [ ] **Step 1: Volle Offline-Suite** – `python -B <wt>/pruefe_offline.py --ignore=<wt>/tests/test_google_token.py` mit `PYTHONTZPATH=…` (HANDOFF 5); Zahlen ins Agentenprotokoll.
- [ ] **Step 2: Doku** – To-do 72: Zusatz gebaut, Ablauf nach Teil 6; ENTSCHEIDUNGEN: Q820 mit Nicht-Zielen (Verhalten 8).
- [ ] **Step 3: Abnahme nach Teil 6 (je Klickfrage):** (a) CSVs Teil 1–6 vorher per Hand: Q305-Firmen (Russland) und Q365-Dubletten (gleiche `careers_url` über alle Teile) entfernen bzw. auf einen Eintrag kürzen; Offline-Prüfung `pruefen_offline.py` je Teil ohne „fehlen“/„unbekannte Namen“; dann CSV-Ordner ins private Repo committen und hochladen. (b) Zweige hochladen und mergen (öffentlich PR, privat PR). (c) Handstart `chatgpt-import.yml` (Frage nennt „Steckbrief geprüft: Dienste supabase/firmenseite, Ausfälle 5xx/robots/403/timeout, Grenzen budget_min 100“). (d) Log lesen: Abschlusszeile, Ablehnliste (Anteil `Regel` → Frage, ob die Host-Regel gelockert werden soll), Block `--- chatgpt-korrekturen.csv ---` → Zeilen an `data/firmen_korrekturen.csv` anhängen, PR öffentlich per Klickfrage. (e) Nächste Sicherung: übernommene Firmen `status offen` mit `careers_url`; nach der nächsten Einrichtung Anzahl neu aktiver Firmen in HANDOFF.

**Definition von fertig:** Tasks 1–3 committet, Suite grün, Steckbrief-Test grün, Sperrprüfung 0/0, Doku aktuell; Hochladen, Lauf und PR nur nach Klickfragen in Task 4 Step 3.
