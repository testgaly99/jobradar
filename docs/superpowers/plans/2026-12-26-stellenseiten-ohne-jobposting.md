# Stellenseiten ohne JobPosting lesen – Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Der Sitemap- und der Listen-Leser lesen Stellenseiten ohne `JobPosting` (Überschrift + Bewerbungs-Signal), die Einrichtung erkennt solche Quellen, und ortlose Stellen deutscher Seiten/Firmen bleiben erhalten.

**Architecture:** Neues Modul `scraper/stellenseite.py` liest eine HTML-Seite ohne Etikett in das bekannte Stellen-Dict. `sitemap.hole_stellen` und `liste.hole_stellen` rufen es als Rückfall nach `KeinJobPosting`/Avature; `einrichtung._stellenseite` nutzt es als dritte Bestätigung. Eine gemeinsame Regel `filter.relevant_fuer_firma` behandelt „Ort unbekannt“ in `run.py` und `einrichtung._probe` gleich. `SUCHVERSION` 2→3 macht alle nicht aktiven Firmen einmal neu fällig.

**Tech Stack:** Python 3.12, `re`, `html`, bestehende Helfer `abschnitte.text_aus_html`, `abschnitte.abschnitte`, `filter.deutsche_staedte`, `sitemap.ort_aus_url`; pytest mit Fixtures (kein Netz).

**Spec:** `docs/superpowers/specs/2026-12-26-stellenseiten-ohne-jobposting-design.md` (f9f300d)

## Global Constraints

- Kein Netz in Tests; Fixtures synthetisch, **keine echten Firmennamen** in neuen Fixtures/Tests (Sperrprüfung).
- Keine neue Spalte in `jobs`, kein neuer `ats_typ`, keine Änderung an `web/` oder `supabase/`.
- `MAX_NEU = 300` unverändert; keine zusätzliche Anfrage je Stelle gegenüber heute.
- Rückfall greift **nur**, wenn `_jobposting` `KeinJobPosting` wirft; nie in `eightfold.py`/`phenom.py` (sie nutzen `sitemap._stelle` weiter unverändert).
- Hilfsschlüssel `ort_unbekannt`, `sprache` verlassen `run.py` nie Richtung Datenbank.
- Textmindestlänge 200 Zeichen, Ortsfeld-Wert ≤ 80 Zeichen, Titelanhang nur abschneiden, wenn Rest ≥ 8 Zeichen (Spec §5.1).
- Commits deutsch, Suite nur über `.pruefung/suite.py` (`python -B .pruefung/suite.py <worktree>` mit `PYTHONTZPATH`), `python` = `C:\Users\markg\AppData\Local\Programs\Python\Python312\python.exe`; kein `cd` in den Worktree (absolute Pfade).

## Review Focus

1. Seite mit `JobPosting` **und** Bewerben-Knopf: Rückfall darf nicht greifen (Felder aus JSON-LD bleiben). → Task 3 Test `test_jobposting_hat_vorrang_vor_rueckfall`.
2. Bewerben-Signal nur im Footer („Initiativbewerbung“) auf einer Teamseite mit langem Text: landet als Stelle. Erwartung: Titelfilter `stellenart` und Textlänge begrenzen den Schaden; Stichprobe nach erster Nacht (Spec §5.6). → Task 1 Test `test_initiativbewerbung_im_footer_zaehlt_als_signal` dokumentiert das bewusst (kein Schutz, Verhalten festgehalten).
3. Ortsfeld mit mehreren Orten („Berlin, München, Hamburg“) → Wert ≤ 80 Zeichen ist der Ort; `deutsche_staedte` im Lauf splittet wie heute. → Task 1 Test `test_ortsfeld_mit_mehreren_orten`.
4. `<h1>` leer oder nur Firmenname, `og:title` vorhanden → `og:title`. → Task 1 Test `test_titel_rueckfall_og_title`.
5. Firma ohne `hauptsitz`, Karriereadresse `.com`, Seite ohne `lang`, deutscher Text → Heuristik ≥ 3 Signalwörter → `sprache='de'` → behalten. → Task 1 Test `test_sprache_heuristik_ohne_lang`, Task 2 Test `test_relevant_ohne_hauptsitz_mit_deutscher_seite`.

---

### Task 1: Modul `scraper/stellenseite.py`

**Files:**
- Create: `scraper/stellenseite.py`
- Create: `tests/test_stellenseite.py`
- Create: `tests/fixtures/stellenseite_bewerben.html`, `tests/fixtures/stellenseite_blog.html`, `tests/fixtures/stellenseite_cookie.html` (synthetisch: Firma „Muster GmbH“, Ort „Musterstadt“ nur, wo kein deutscher Ort gewollt ist; deutsche Städte aus `filter.deutsche_staedte` wie „München“ für Orts-Tests)

**Interfaces:**
- Produces: `stelle_aus_html(seite: str, url: str) -> dict | None` mit Schlüsseln `titel, ort, remote, url, beschreibung_kurz, text, abschnitte, abteilung, arbeitsmodell, arbeitsorte, vertragsart, ort_unbekannt, sprache` (kein `ext_id`); `ist_stellenseite(seite: str, url: str) -> bool`; `HILFSSCHLUESSEL = ("ort_unbekannt", "sprache")`.
- Consumes: `scraper.abschnitte.text_aus_html`, `scraper.abschnitte.abschnitte`, `scraper.filter.deutsche_staedte`, `scraper.ats.sitemap.ort_aus_url` (Import innerhalb der Funktion, um Zirkelimport `sitemap → stellenseite → sitemap` zu vermeiden).

- [ ] **Step 1: Fixtures und fehlschlagende Tests schreiben** (`tests/test_stellenseite.py`)

```python
from pathlib import Path
import pytest
from scraper import stellenseite as st
FIX = Path(__file__).parent / "fixtures"
URL = "https://karriere.muster.example/stellen/4711-data-analyst"

def test_h1_bewerben_ort_text():
    s = st.stelle_aus_html((FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8"), URL)
    assert s["titel"] == "Data Analyst (m/w/d)"           # h1, Anhang " | Muster GmbH" abgeschnitten
    assert s["ort"] == "München" and s["ort_unbekannt"] is False and s["sprache"] == "de"
    assert len(s["text"]) >= 200 and "Cookie" not in s["text"] and s["beschreibung_kurz"] == s["text"][:300]
    assert s["vertragsart"] == "Vollzeit" and s["remote"] is False and s["arbeitsorte"] == [] and s["abteilung"] == ""
    assert isinstance(s["abschnitte"], list) and s["url"] == URL and "ext_id" not in s

def test_blog_ohne_bewerben_ist_keine_stelle():
    assert st.stelle_aus_html((FIX / "stellenseite_blog.html").read_text(encoding="utf-8"), URL) is None

def test_cookie_h1_uebersprungen_og_title_greift():
    s = st.stelle_aus_html((FIX / "stellenseite_cookie.html").read_text(encoding="utf-8"), URL)
    assert s["titel"] == "Controller (w/m/d)"

def test_titel_rueckfall_og_title():
    seite = '<html lang="de"><head><meta property="og:title" content="Buchhalter (m/w/d) - Muster GmbH"></head><body><h1></h1>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == "Buchhalter (m/w/d)"

@pytest.mark.parametrize("html, ort, unbekannt", [
    ('<div class="job-location">Shanghai</div>', "Shanghai", False),            # Ortsfeld, Ausland zählt
    ('<p><strong>Standort:</strong> Hamburg</p>', "Hamburg", False),           # Beschriftung
    ('<p>Standort: Berlin, München, Hamburg</p>', "Berlin, München, Hamburg", False),
    ('<h1>Analyst (m/w/d) in Köln</h1>', "Köln", False),                        # deutsche Stadt in h1
    ('<footer>Muster GmbH, Essener Str. 1, 80331 München</footer>', "", True),  # Footer zählt nicht
])
def test_ortsfeld_mit_mehreren_orten(html, ort, unbekannt):  # Name deckt alle Ortsfälle ab
    seite = '<html lang="de"><body>' + ('<h1>Analyst (m/w/d)</h1>' if '<h1>' not in html else '') + html + _bewerben() + _text() + '</body></html>'
    s = st.stelle_aus_html(seite, "https://karriere.muster.example/stellen/4711")
    assert (s["ort"], s["ort_unbekannt"]) == (ort, unbekannt)

def test_ort_aus_url_zuerst():
    seite = '<html lang="de"><body><h1>Analyst (m/w/d)</h1>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, "https://karriere.muster.example/job/analyst-in-76131-karlsruhe/1")["ort"] == "Karlsruhe"

def test_sprache_heuristik_ohne_lang():
    seite = '<html><body><h1>Analyst (m/w/d)</h1>' + _bewerben() + '<main>' + ("Ihre Aufgaben und Ihr Profil: Wir bieten eine Stelle mit Bewerbung. " * 10) + '</main></body></html>'
    s = st.stelle_aus_html(seite, URL)
    assert s["sprache"] == "de" and s["ort_unbekannt"] is True

def test_englische_seite_ohne_ort():
    seite = '<html lang="en"><body><h1>Analyst</h1>' + _bewerben("Apply now") + _text("We are hiring an analyst. ") + '</body></html>'
    s = st.stelle_aus_html(seite, URL)
    assert s["sprache"] == "en" and s["ort_unbekannt"] is True and s["ort"] == ""

def test_zu_wenig_text_ist_keine_stelle():
    assert st.stelle_aus_html('<html lang="de"><body><h1>Jobs</h1>' + _bewerben() + '<main>kurz</main></body></html>', URL) is None

def test_remote_und_vertragsart():
    s = st.stelle_aus_html('<html lang="de"><body><h1>Analyst (m/w/d) – Remote</h1>' + _bewerben() + _text("Teilzeit möglich. ") + '</body></html>', URL)
    assert s["remote"] is True and s["arbeitsmodell"] == "Remote" and s["vertragsart"] == "Teilzeit"

def test_initiativbewerbung_im_footer_zaehlt_als_signal():
    # bewusst festgehalten (Spec §7): das Signal unterscheidet nicht nach Lage; Stichprobe nach der ersten Nacht entscheidet
    s = st.stelle_aus_html('<html lang="de"><body><h1>Unser Team</h1>' + _text() + '<footer><a href="/initiativbewerbung">Initiativbewerbung</a></footer></body></html>', URL)
    assert s is not None

def test_ist_stellenseite():
    assert st.ist_stellenseite((FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8"), URL) is True
    assert st.ist_stellenseite((FIX / "stellenseite_blog.html").read_text(encoding="utf-8"), URL) is False

def _bewerben(text="Jetzt bewerben"):
    return f'<a class="btn" href="/bewerben/4711">{text}</a>'

def _text(satz="Sie analysieren Daten und berichten an die Leitung. "):
    return '<main><h2>Ihre Aufgaben</h2><p>' + satz * 8 + '</p><h2>Ihr Profil</h2><p>' + satz * 4 + '</p></main>'
```

Fixture `stellenseite_bewerben.html`: `<html lang="de">`, `<title>Data Analyst (m/w/d) | Muster GmbH</title>`, `<header><nav>…</nav></header>`, `<div class="cookie-banner"><h2>Cookies</h2>…</div>`, `<h1>Data Analyst (m/w/d) | Muster GmbH</h1>`, `<div class="job-location">München</div>`, `<main>` mit ≥ 400 Zeichen deutschem Text inkl. „Vollzeit“, `<a href="/bewerben/4711">Jetzt bewerben</a>`, `<footer>`. `stellenseite_blog.html`: `<h1>Unser Sommerfest</h1>`, langer Text, keine Bewerben-Links/-Formulare. `stellenseite_cookie.html`: erste `<h1>` „Wir respektieren Ihre Privatsphäre“ in `<div id="consent">`, `og:title` „Controller (w/m/d) – Muster GmbH“, Bewerben-Link, langer Text.

- [ ] **Step 2: Tests laufen lassen, erwartet FAIL** (`ModuleNotFoundError: scraper.stellenseite`)

Run: `python -B -m pytest "<wt>/tests/test_stellenseite.py" -q --rootdir "<wt>" -p no:cacheprovider`

- [ ] **Step 3: `scraper/stellenseite.py` implementieren**

Signaturen: `stelle_aus_html(seite, url)`, `ist_stellenseite(seite, url)`, `HILFSSCHLUESSEL`; private Helfer `_bereinigt(seite) -> str` (entfernt `script|style|nav|header|footer|aside` und Elemente mit `cookie|consent` in Klasse/ID; **Titel-, Orts- und Textsuche arbeiten auf dem bereinigten HTML**, nur das Bewerben-Signal auf dem ganzen), `_titel(seite)`, `_bewerben(seite) -> bool`, `_ort(seite, url, titel) -> tuple[str, bool]`, `_sprache(seite, text) -> str`, `_haupttext(seite) -> str` (roh-HTML des Hauptbereichs im bereinigten HTML; `<main>`, sonst `<article>`, sonst Block mit meistem Text; Blockwahl per Regex über `<(main|article|section|div)[^>]*>(.*?)</\1>` mit `re.S`, größter `len(text_aus_html(...))`), `_vertragsart(text) -> str`. Rückgabe `None` bei leerem Titel, fehlendem Signal oder `len(text) < 200`. Cookie-Überschriften: Muster `privacy|cookie|consent|datenschutz|privatsphäre` (wie `browser_seite.py:22`). Signalmuster: `bewerb|apply|candidatar|postuler|application` in Linktext, `href` oder `<form action>`. Titelanhang: `re.split(r'\s[|–-]\s', titel)[0]`, nur wenn Rest ≥ 8 Zeichen.

- [ ] **Step 4: Tests laufen lassen, erwartet PASS**
- [ ] **Step 5: Commit** `git -C <wt> add scraper/stellenseite.py tests/test_stellenseite.py tests/fixtures/stellenseite_*.html && git -C <wt> commit -m "Stellenseite ohne JobPosting lesen: Titel, Bewerben-Signal, Ort in drei Stufen, Text (Q1060/Q1062)"`

### Task 2: Gemeinsame Relevanzregel `filter.relevant_fuer_firma`

**Files:**
- Modify: `scraper/filter.py` (nach `ist_relevant`, Zeile 82–91)
- Test: `tests/test_filter.py`

**Interfaces:**
- Produces: `relevant_fuer_firma(stelle: dict, firma: dict) -> tuple[bool, str]`; Grund `"ort unbekannt, deutsch"` bei behaltenem Ort-unbekannt-Fall, sonst wie `ist_relevant`.
- Consumes: `ist_relevant`, `deutsche_staedte`.

- [ ] **Step 1: Tests**

```python
from scraper.filter import relevant_fuer_firma

def _s(**k):
    return {"titel": "Data Analyst (m/w/d)", "ort": "", "remote": False, "ort_unbekannt": True, "sprache": "en", **k}

def test_ort_unbekannt_deutsche_seite_bleibt():
    assert relevant_fuer_firma(_s(sprache="de"), {"hauptsitz": "", "careers_url": "https://x.example/jobs"}) == (True, "ort unbekannt, deutsch")

def test_ort_unbekannt_sitz_deutschland_bleibt():
    assert relevant_fuer_firma(_s(), {"hauptsitz": "München", "careers_url": "https://x.example"})[0] is True

def test_relevant_ohne_hauptsitz_mit_deutscher_seite():
    assert relevant_fuer_firma(_s(sprache="de"), {})[0] is True

def test_ort_unbekannt_de_adresse_bleibt():
    assert relevant_fuer_firma(_s(), {"careers_url": "https://karriere.x.de/stellen"})[0] is True

def test_ort_unbekannt_englisch_ausland():
    assert relevant_fuer_firma(_s(), {"hauptsitz": "New York", "careers_url": "https://x.com/careers"}) == (False, "Ausland")

def test_ort_unbekannt_titelfilter_greift_trotzdem():
    assert relevant_fuer_firma(_s(sprache="de", titel="Reinigungskraft (m/w/d)"), {})[0] is False

def test_ohne_hilfsschluessel_wie_ist_relevant():
    assert relevant_fuer_firma({"titel": "Analyst", "ort": "Paris", "remote": False}, {"hauptsitz": "München"}) == (False, "Ausland")
    assert relevant_fuer_firma({"titel": "Analyst", "ort": "Berlin", "remote": False}, {}) == (True, "")
```

- [ ] **Step 2: Run → FAIL** (`ImportError`)
- [ ] **Step 3: Implementieren**: deutsch = `stelle.get("sprache") == "de" or bool(deutsche_staedte(firma.get("hauptsitz") or "")) or (urlsplit(firma.get("careers_url") or "").hostname or "").endswith(".de")`; bei `ort_unbekannt and deutsch`: `ok, grund = ist_relevant(titel, "", True)`; `return (ok, "ort unbekannt, deutsch") if ok else (ok, grund)`; sonst `ist_relevant(titel, stelle.get("ort",""), stelle.get("remote", False))`.
- [ ] **Step 4: Run → PASS**; **Step 5: Commit** `"Relevanzregel für Stellen ohne Ort: deutsche Seite oder Sitz in Deutschland (Q1062)"`

### Task 3: Rückfall im Sitemap-Leser

**Files:**
- Modify: `scraper/ats/sitemap.py` (`hole_stellen`, Zeilen 349–364: `try`-Block um `_stelle`)
- Test: `tests/test_sitemap.py`

**Interfaces:**
- Consumes: `stellenseite.stelle_aus_html` (Import im Modulkopf von `sitemap.py` ist erlaubt, weil `stellenseite` `sitemap` nur innerhalb von Funktionen importiert).
- Produces: Zähler `zaehler["ohne_jobposting"]` (per Rückfall geladen) und `zaehler["kein_bewerben"]` (Rückfall ergab `None`, Seite wird wie heute als `verworfen`-Marker gemeldet).

- [ ] **Step 1: Tests** (Hilfen `_standard`, `_fake`, `Antwort`, `_lies`, `SCHLUESSEL` aus der Datei)

```python
OHNE_JP = "https://www.dm-jobs.de/job/analyst-ohne-etikett/273770/"

def test_rueckfall_liest_seite_ohne_jobposting(monkeypatch, capsys):
    seite = (FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8")
    _standard(monkeypatch, **{SITEMAP: _lies("sitemap_jobs.xml").replace(DM, OHNE_JP), OHNE_JP: seite})
    stellen = [s for s in ADAPTER["sitemap"](ATS_ID, verworfen=frozenset()) if "titel" in s]
    s = next(s for s in stellen if s["url"] == OHNE_JP)
    assert s["titel"] == "Data Analyst (m/w/d)" and s["ort"] == "München" and s["ext_id"] == sitemap._ext_id(OHNE_JP)
    assert set(s) >= SCHLUESSEL and "ohne_jobposting: 1" in capsys.readouterr().out

def test_rueckfall_ohne_bewerben_wird_verworfen(monkeypatch, capsys):
    blog = (FIX / "stellenseite_blog.html").read_text(encoding="utf-8")
    _standard(monkeypatch, **{SITEMAP: _lies("sitemap_jobs.xml").replace(DM, OHNE_JP), OHNE_JP: blog})
    stellen = ADAPTER["sitemap"](ATS_ID, verworfen=frozenset())
    assert {"ext_id": sitemap._ext_id(OHNE_JP), "verworfen": True} in stellen
    assert "kein_bewerben: 1" in capsys.readouterr().out

def test_jobposting_hat_vorrang_vor_rueckfall(monkeypatch):
    seite = _lies("sitemap_dm.html").replace("</body>", '<a href="/bewerben">Jetzt bewerben</a></body>')
    _standard(monkeypatch, **{DM: seite})
    s = next(s for s in ADAPTER["sitemap"](ATS_ID) if s.get("url") == DM)
    assert "ort_unbekannt" not in s  # JSON-LD-Pfad, kein Rückfall

def test_stelle_selbst_bleibt_ohne_rueckfall():
    # eightfold/phenom nutzen _stelle direkt: dort kein Rückfall
    with pytest.raises(sitemap.KeinJobPosting):
        sitemap._stelle((FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8"), OHNE_JP, "x", "2026-12-26")
```

- [ ] **Step 2: Run → FAIL**
- [ ] **Step 3: Implementieren** in `hole_stellen`: `try: s = _stelle(seite, url, ext_id, heute) except KeinJobPosting: s = stelle_aus_html(seite, url); if s is None: zaehler["kein_bewerben"] += 1; raise; s["ext_id"] = ext_id; zaehler["ohne_jobposting"] += 1` (innerhalb des bestehenden äußeren `try`, damit `ohne_jp`-Marker und Fehlserie unverändert bleiben).
- [ ] **Step 4: Run gesamte `tests/test_sitemap.py` → PASS**; **Step 5: Commit** `"Sitemap-Leser: Rückfall auf Stellenseite ohne JobPosting (Q1061)"`

### Task 4: Rückfall im Listen-Leser

**Files:**
- Modify: `scraper/ats/liste.py` (Zeilen 118–121: `except ValueError: s = _avature(...) if "article__content" in seite else None`)
- Test: `tests/test_liste.py`

- [ ] **Step 1: Test** (Hilfen `_fake`, `_liste`, `_detail` aus der Datei)

```python
def test_rueckfall_ohne_jobposting_nach_avature(monkeypatch):
    seite = (Path(__file__).parent / "fixtures" / "stellenseite_bewerben.html").read_text(encoding="utf-8")
    _fake(monkeypatch, {START: _liste(["1"]), _detail("1"): seite})   # START/_detail wie in den bestehenden Tests
    stellen = [s for s in ADAPTER["liste"](ATS_ID) if "titel" in s]
    assert stellen and stellen[0]["titel"] == "Data Analyst (m/w/d)" and stellen[0]["ext_id"]
```

- [ ] **Step 2: Run → FAIL**; **Step 3:** `except ValueError: s = _avature(...) if "article__content" in seite else stellenseite.stelle_aus_html(seite, url); if s and "ext_id" not in s: s["ext_id"] = ext_id`
- [ ] **Step 4: Run → PASS**; **Step 5: Commit** `"Listen-Leser: Rückfall auf Stellenseite ohne JobPosting nach Avature"`

### Task 5: Lauf nutzt die gemeinsame Regel und streift Hilfsschlüssel

**Files:**
- Modify: `scraper/run.py` (Zeile 170 `ok, grund = ist_relevant(...)`; `behalten.append({**s, ...})`)
- Test: `tests/test_run.py` (Muster `test_stelle_hat_neue_felder_und_bericht`, Fixture `aufbau`, `run.ADAPTER["a"] = lambda _, **k: [...]`)

- [ ] **Step 1: Test**

```python
def test_ort_unbekannt_deutsch_wird_gespeichert_ohne_hilfsschluessel(aufbau, monkeypatch):
    geschrieben = []
    monkeypatch.setattr(run.db, "schreibe", lambda name, behalten, *a, **k: geschrieben.extend(behalten) or (len(behalten), 0))
    run.ADAPTER["a"] = lambda _, **k: [dict(stelle("7"), ort="", remote=False, ort_unbekannt=True, sprache="de")]
    zeile = <Firmenlauf wie im Musters-Test mit Firma hauptsitz="">   # z. B. run.lauf_firma(...) wie dort
    assert geschrieben and "ort_unbekannt" not in geschrieben[0] and "sprache" not in geschrieben[0]
    assert zeile["gruende"].get("Ausland", 0) == 0

def test_ort_unbekannt_englisch_ausland(aufbau, monkeypatch):
    run.ADAPTER["a"] = lambda _, **k: [dict(stelle("8"), ort="", remote=False, ort_unbekannt=True, sprache="en")]
    zeile = <Firmenlauf mit hauptsitz="New York", careers_url "https://a.example">
    assert zeile["gruende"] == {"Ausland": 1}
```

- [ ] **Step 2: Run → FAIL**; **Step 3:** `ok, grund = relevant_fuer_firma(s, f)`; vor `behalten.append` die Schlüssel aus `stellenseite.HILFSSCHLUESSEL` entfernen (`{k: v for k, v in s.items() if k not in HILFSSCHLUESSEL}`); `gruende["ort unbekannt, deutsch"]` nur zählen, wenn `ok and grund` (Statistik, keine Verwerfung).
- [ ] **Step 4: Run `tests/test_run.py` → PASS**; **Step 5: Commit** `"Täglicher Lauf: Relevanz je Firma, Hilfsschlüssel nie in die Datenbank"`

### Task 6: Einrichtung bestätigt Rückfall-Seiten, Probe nutzt die Regel, SUCHVERSION 3

**Files:**
- Modify: `scraper/einrichtung.py` (`_stellenseite` Z. 178–188; `_probe` Z. 601; `SUCHVERSION` Z. 55)
- Test: `tests/test_einrichtung_suche.py`

- [ ] **Step 1: Tests**

```python
def test_stellenseite_bestaetigt_rueckfall_und_nicht_suchseite():
    gut = (Path(__file__).parent / "fixtures" / "stellenseite_bewerben.html").read_text(encoding="utf-8")
    suche = '<html lang="de"><body><h1>Stellensuche</h1><form action="/jobs/suche"><input name="q"></form><main>' + "Filter Ergebnis " * 30 + '</main></body></html>'
    holen = lambda url: type("A", (), {"text": gut if url.endswith("/1") else suche})()
    assert e._stellenseite(holen, "https://k.example/stellen/1") is True
    assert e._stellenseite(holen, "https://k.example/stellen/suche") is False

def test_probe_behaelt_firma_mit_ort_unbekannt_deutsch(monkeypatch):
    adapter = {"sitemap": lambda ats_id: [{"titel": "Analyst (m/w/d)", "ort": "", "remote": False, "ort_unbekannt": True, "sprache": "de", "ext_id": "1"}]}
    r = e._probe(dict(name="Muster GmbH", website="https://muster.example", hauptsitz="", careers_url="https://karriere.muster.example", ats_typ="sitemap", ats_id="https://karriere.muster.example/sitemap.xml#/stellen/"), adapter)
    assert r["status"] == "aktiv"

def test_suchversion_3_macht_alte_staende_faellig():
    assert e.SUCHVERSION == 3
    assert e.faellig({"name": "A", "status": "offen", "aktiv": "nein"}, {"datum": "2026-12-20", "suche": 2}, date(2026, 12, 27)) is True
```

- [ ] **Step 2: Run → FAIL**; **Step 3:** `_stellenseite`: nach dem Avature-Rückfall `return stellenseite.ist_stellenseite(seite, url)` statt `False`; `_probe`: `relevant = any(relevant_fuer_firma(s, result)[0] for s in stellen)`; `SUCHVERSION = 3  # Q1053/Q1061 (26.12.2026): Stellenseiten ohne JobPosting werden lesbar, alle nicht aktiven Firmen einmal neu einrichten`.
- [ ] **Step 4: Run `tests/test_einrichtung_suche.py tests/test_einrichtung.py tests/test_einrichtung_korrekturen.py` → PASS**; **Step 5: Commit** `"Einrichtung: Stellenseiten ohne JobPosting bestätigen, Ort-unbekannt-Regel in der Probe, SUCHVERSION 3"`

### Task 7: Steckbrief, Suite, Review, Doku

**Files:**
- Modify: `docs/laeufe.yml` (Einträge `taeglicher-lauf` und `einrichtung`, Feld `mindestergebnis`: Satz „Stellenseiten ohne JobPosting werden per Rückfall (Überschrift + Bewerben-Signal) gelesen; Zähler ohne_jobposting/kein_bewerben im Hinweis“)
- Modify: `HANDOFF.md` (Kopfzeile: Stand, PR-Halt), `docs/STATUS.md` (neuer P-Punkt „Teilplan 2 live: Stichprobe nach erster Nacht, Fehltreffer ≤ 5 %“)

- [ ] **Step 1:** `docs/laeufe.yml` ergänzen; `python -B -m pytest "<wt>/tests/test_lauf_steckbrief.py" -q` → PASS
- [ ] **Step 2:** Volle Suite: `PYTHONTZPATH=C:/Users/markg/AppData/Roaming/Python/Python38/site-packages/tzdata/zoneinfo python -B .pruefung/suite.py "<wt>"` → alle grün (vorher 2859)
- [ ] **Step 3:** Sperrprüfung: `py -I ../jobradar-privat/docs-privat/scan_pr.py "<wt>" ../jobradar-privat/docs-privat/sperrbegriffe.txt` → 0 Treffer, 0 neue Sperrmuster
- [ ] **Step 4:** `/ponytail-review` über den Zweig; Befunde beheben, Commit
- [ ] **Step 5:** HANDOFF/STATUS nachführen, Commit `"Doku: Teilplan 2 gebaut, Halt PR"` → 🛑 Klickfrage PR + Merge (Steckbrief geprüft: keine neuen Dienste, keine neuen Ausfälle, Grenzen unverändert)
