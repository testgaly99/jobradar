# Zeitwecker (P181) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans (Bau durch die Sitzung selbst, Freigabe Q1071).

**Goal:** Keine Netzanfrage und kein Hänger hält den Täglichen Lauf mehr unbegrenzt auf.

**Architecture:** `zeitgrenze.hoechstens` begrenzt die Gesamtdauer jeder Anfrage (Daemon-Thread); `run` hat zusätzlich eine
Notbremse per `signal.setitimer` mit Aufrufliste per `faulthandler`.

**Tech Stack:** Python 3.12, nur Standardbibliothek + `requests`.

**Spec:** `docs/superpowers/specs/2026-12-26-zeitwecker-design.md`

## Global Constraints

- KI 120 s, Firmenabruf 300 s, Datenbank 300 s; `NOTBREMSE_MIN = LAUF_BUDGET_MIN + 2`, Aufrufliste 1 min davor, Wiederholung 2 min.
- Ein Hänger, den erst die Notbremse beendet, endet immer rot. Keine Namen, URLs oder Schlüssel im Protokoll.
- Keine neue Abhängigkeit, kein Live-Abruf in Tests.

## Review Focus

- `fn` wirft selbst `TimeoutError` (gepinnte Verbindung): kommt unverändert an, wird nicht zu `Gesamtgrenze`.
- Kontextvariablen (Zielschutz) gelten auch im Thread.
- Eine Phase fängt die Notbremse mit `except Exception`: Ergebnis trotzdem rot.
- Notbremse und Speichern: Wecker ist vor dem Endbericht aus.
- Normaler Lauf: Wecker nach `main` aus, kein später Abbruch.

### Task 1: Obergrenze je Anfrage

**Files:** Create `scraper/zeitgrenze.py`, `tests/test_zeitgrenze.py`; Modify `scraper/ki.py` (`anfrage`), `scraper/http.py` (`_get`),
`scraper/db.py` (`_req`), `scraper/lauf.py` (`_NETZ`), `tests/test_lauf_ausgang.py`.

**Interfaces:** Produces `hoechstens(sekunden, fn, *args, **kw)`, `class Gesamtgrenze(requests.ReadTimeout)`;
Konstanten `ki.ANFRAGE_S = 120`, `http.ANFRAGE_S = 300`, `db.ANFRAGE_S = 300`.

- [x] Tests: Ergebnis/Ausnahme/eigener `TimeoutError`/Kontext; tröpfelnder Server auf 127.0.0.1; je ein Hänger in `ki.anfrage`,
  `http._get`, `db._req`; Lauf mit hängender Titel-Vorprüfung endet `teilweise` mit Endbericht (`# ausfall("groq", "haenger")`)
- [x] Rot sehen, bauen, grün sehen, Commit

### Task 2: Notbremse

**Files:** Modify `scraper/run.py`; Create `tests/test_notbremse.py`.

**Interfaces:** Produces `run.NOTBREMSE_MIN`, `run.LaufUeberzug(Exception)`, `run._notbremse_an()`, `run._notbremse_aus()`.

- [x] Tests (nur mit `signal.setitimer`): Hänger in einer Phase → Exit 1, Endbericht gespeichert, Aufrufliste auf stderr;
  Phase fängt ab → Exit 1; normaler Lauf → `getitimer` = 0. Überall: ohne `setitimer` läuft `main` normal.
- [x] Rot sehen, bauen, grün sehen, Commit

### Task 3: Steckbrief und Gesamtprüfung

**Files:** Modify `docs/laeufe.yml`, `tests/test_lauf_steckbrief.py`.

- [x] Test: `grenzen.notbremse_min == run.NOTBREMSE_MIN` und kleiner als das Schritt-Limit in `taeglich.yml`
- [x] Suite über `.pruefung/suite.py`, Sperrprüfung, Review des Zweigs, Commit
