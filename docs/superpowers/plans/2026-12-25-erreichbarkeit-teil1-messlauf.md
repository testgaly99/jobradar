# Erreichbarkeit Teil 1: Messlauf (Stufe M) – Bauplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ein einmaliger, nur lesender Lauf im privaten Repo klassifiziert die 433 Firmen mit bekannter, aber unlesbarer Karriereseite in die Klassen A–K des Entwurfs und liefert JSON + Markdown als privates Workflow-Artefakt.

**Architecture:** Neues Modul `scraper/erreichbarkeit.py` (öffentliches Repo) nutzt die vorhandenen Helfer aus `scraper/einrichtung.py` (`_Robots`, `_Links`, `_stellenseite`, `_stellenadressen`, `_merkmal`, `_gleiche_firma`, `anbieter_im_quelltext`, `host_pruefung`, `sperrhosts`), `scraper/ats/liste._blaetterseite` und `scraper/ats/sitemap` (`xml_aus`, `_LD`, `_objekte`). Je Firma höchstens 12 Anfragen über `http.hole` (robots.txt, ehrlicher User-Agent, 1,0 s Pause bleiben automatisch). Ein neuer privater Workflow `erreichbarkeit-messung.yml` startet den Lauf per Hand und lädt die Ausgabe als Artefakt hoch. Keine Schreibzugriffe auf die Datenbank, keine KI.

**Tech Stack:** Python 3.12 (stdlib + `requests` wie bisher), pytest über `py -B -m pruefe_offline`, GitHub Actions (private Repo), Supabase nur lesend über `scraper/db.py`.

**Spec:** `docs/superpowers/specs/2026-12-25-erreichbarkeit-design.md` (Abschnitte 3, 4, 6.1, 8). Teilpläne 2–4 (W1 Leser verbreitern, W2 Claude-Rezepte, K kleine Systeme) folgen nach dem Messbericht.

## Global Constraints

- `robots.txt` und Weiterleitungen auf Jobportale respektiert `http.hole` selbst (wirft `http.VerbotenDurchRobots` bzw. `http.Jobportal`); nie umgehen, keine zweite HTTP-Schicht.
- Je Firma **höchstens 12 Anfragen** (Zähler im Abruf-Wrapper; Überschreitung beendet die Firma, kein Fehler).
- **Nur lesen:** kein `db.setze_*`, kein `_upsert`, kein `apply_migration`; Ausgabe nur in das Verzeichnis `--ausgabe`.
- **Keine Firmennamen oder Adressen in stdout/Log**, nur Zähler; Namen stehen nur in den Ausgabedateien (privates Artefakt).
- Tests ohne Netz (`py -B -m pruefe_offline …`), Fake-Hosts enden auf `.example`, keine echten Firmen in Fixtures.
- Zeitbudget `--budget-min 80` (Standard); Workflow-Zeitgrenze 95 min (Budget + 15 min Puffer, `docs/laeufe.yml`).
- Echte Läufe, Push/Merge in beiden Repos nur per Klick-OK; vor dem öffentlichen PR Sperrprüfung `py -I <privat>/docs-privat/scan_pr.py <worktree> <privat>/docs-privat/sperrbegriffe.txt` (Änderungen vorher stagen).
- Commit-Nachrichten deutsch, Schlusszeile `Co-Authored-By: Claude Fable 5.1 <noreply@anthropic.com>`.
- Kein `cd` in die Arbeitskopie `.pruefung/wt-erreichbarkeit`; absolute Pfade und `git -C`.

## Review Focus

1. Karriereseite leitet auf ein Jobportal weiter (`http.Jobportal`): Firma wird Klasse `I` mit Hinweis `portal-weiterleitung`, keine weitere Anfrage (Test in Task 3).
2. Karriereseite liegt auf einem fremden Host (42 Firmen): Sitemap-Kandidaten kommen vom Host der Karriereseite, auch wenn `_gleiche_firma` zur Website falsch ist (Test in Task 2).
3. Riesige Sitemap (über 5.000 Adressen): höchstens 3 Sitemap-Dateien laden, Adressen auf 5.000 kappen, Lauf endet trotzdem (Test in Task 2).
4. HTTP 429/5xx bei Stichproben: nur das Scheitern der **ersten** Seite ergibt `J`; Fehler bei Stichproben zählen als „nicht bestätigt“ (Test in Task 3).
5. Kaputtes JSON-LD oder Seite ohne `<a>`: Hilfsfunktionen liefern 0/leer statt Ausnahme (Test in Task 1).

---

### Task 1: Reine Hilfsfunktionen und Klassenregel

**Files:**
- Create: `scraper/erreichbarkeit.py`
- Test: `tests/test_erreichbarkeit.py`

**Interfaces:**
- Consumes: `scraper.einrichtung._merkmal(url) -> str`, `scraper.einrichtung.LISTENENDE`, `scraper.einrichtung.NICHT_FOLGEN`, `scraper.ats.sitemap._LD`, `scraper.ats.sitemap._objekte`, `scraper.ats.sitemap._ATTR`.
- Produces (alle in `scraper/erreichbarkeit.py`):
  - `KLASSEN: dict[str, str]` = `{'A': 'sitemap_jobposting', 'B': 'liste_lesbar_heute', 'C': 'liste_ohne_blaettern', 'D': 'liste_ohne_stellenwort', 'E': 'jobposting_auf_liste', 'F': 'feed', 'G': 'anbieter_embed', 'H': 'js_vermutet', 'K': 'stellenlinks_ohne_jobposting', 'I': 'erreichbar_ohne_stellen', 'J': 'fehler_neu'}`
  - `MAX_ANFRAGEN = 12`, `MAX_SITEMAP_DATEIEN = 3`, `MAX_LOCS = 5000`, `SITEMAP_NAMEN = ('/sitemap.xml', '/sitemap_index.xml', '/sitemap-index.xml', '/sitemaps.xml', '/sitemap-jobs.xml', '/jobs/sitemap.xml', '/karriere/sitemap.xml')`
  - `_praefix(urls: list[str]) -> str` – gemeinsames Verzeichnis der Pfade mit Schluss-`/` (`'/karriere/stellen/'`), `''` wenn kein gemeinsames Verzeichnis.
  - `_links_gruppen(links: list[str], seiten_url: str) -> list[tuple[str, list[str]]]` – nur Links desselben Hosts, ohne `seiten_url`, ohne `LISTENENDE`/`NICHT_FOLGEN`-Treffer, ohne Fragment-Dubletten; gruppiert nach Elternverzeichnis; nur Gruppen ≥ 3; größte zuerst; je Gruppe `(praefix, links)`.
  - `_feed(html: str, seiten_url: str) -> str | None` – erste `<link rel="alternate" type="application/rss+xml|atom+xml" href>`, absolut per `urljoin`.
  - `_jobposting_auf_liste(html: str) -> int` – Zahl der Objekte mit `@type == 'JobPosting'` in allen `ld+json`-Blöcken, auch in `itemListElement[].item`; kaputtes JSON → 0.
  - `_js_hinweise(html: str, links_firma: int) -> list[str]` – Teilmenge von `['mehr-laden', 'spa-marker', 'noscript', 'wenige-links']`: Text `mehr laden|load more|weitere stellen` (ohne Groß/Klein) → `mehr-laden`; `id="root"|id="app"|data-reactroot|__NEXT_DATA__|ng-app|__nuxt` → `spa-marker`; `<noscript>` mit „JavaScript“ → `noscript`; `links_firma < 3` → `wenige-links`.
  - `klasse(b: dict) -> str` – Reihenfolge: `J` wenn `b['fehler']`; `A` wenn `b['sitemap_bestaetigt'] >= 1 and b['sitemap_stellen'] >= 3`; `B` wenn `b['gruppe_bestaetigt'] >= 1 and b['gruppe_stellenwort'] and b['blaettern']`; `C` wie B ohne `blaettern`; `D` wenn `b['gruppe_bestaetigt'] >= 1 and not b['gruppe_stellenwort']`; `E` wenn `b['jobposting_auf_liste'] >= 1`; `F` wenn `b['feed']`; `G` wenn `b['anbieter']`; `K` wenn `b['gruppe_groesse'] >= 3 and b['gruppe_bestaetigt'] == 0 and b['gruppe_stichproben'] >= 1`; `H` wenn `b['js_hinweise']`; sonst `I`.

- [ ] **Step 1: Failing Tests schreiben** (`tests/test_erreichbarkeit.py`; Kopf wie `tests/test_einrichtung_suche.py`: `SimpleNamespace`, `requests`, autouse-Fixture `ohne_live_db`)

```python
from scraper import erreichbarkeit as m

def test_praefix():
    assert m._praefix(['https://k.example/karriere/stellen/a-1', 'https://k.example/karriere/stellen/b-2']) == '/karriere/stellen/'
    assert m._praefix(['https://k.example/a/x', 'https://k.example/b/y']) == ''

def test_links_gruppen_groesste_zuerst_ohne_fremde_hosts():
    seite = 'https://k.example/jobs'
    links = [f'https://k.example/jobs/stelle-{i}' for i in range(4)] + ['https://k.example/news/a', 'https://k.example/news/b', 'https://k.example/news/c', 'https://fremd.example/jobs/x', 'https://k.example/jobs', 'https://k.example/jobs/stelle-0#top']
    gruppen = m._links_gruppen(links, seite)
    assert gruppen[0][0] == '/jobs/' and len(gruppen[0][1]) == 4
    assert [g[0] for g in gruppen] == ['/jobs/', '/news/']

def test_feed_und_jobposting_auf_liste():
    html = '<link rel="alternate" type="application/rss+xml" href="/jobs.rss">' + \
           '<script type="application/ld+json">{"@type":"ItemList","itemListElement":[{"item":{"@type":"JobPosting","title":"A"}},{"item":{"@type":"JobPosting","title":"B"}}]}</script>' + \
           '<script type="application/ld+json">{kaputt</script>'
    assert m._feed(html, 'https://k.example/jobs') == 'https://k.example/jobs.rss'
    assert m._jobposting_auf_liste(html) == 2
    assert m._feed('<html></html>', 'https://k.example/') is None and m._jobposting_auf_liste('<html></html>') == 0

def test_js_hinweise():
    assert m._js_hinweise('<div id="root"></div><noscript>Bitte JavaScript aktivieren</noscript><button>Mehr laden</button>', 1) == ['mehr-laden', 'spa-marker', 'noscript', 'wenige-links']
    assert m._js_hinweise('<a href="/a">x</a>', 5) == []

@pytest.mark.parametrize('b, erwartet', [
    (dict(fehler='HTTP 403'), 'J'),
    (dict(sitemap_bestaetigt=1, sitemap_stellen=40), 'A'),
    (dict(gruppe_bestaetigt=2, gruppe_stellenwort=True, blaettern=True), 'B'),
    (dict(gruppe_bestaetigt=1, gruppe_stellenwort=True, blaettern=False), 'C'),
    (dict(gruppe_bestaetigt=1, gruppe_stellenwort=False), 'D'),
    (dict(jobposting_auf_liste=3), 'E'),
    (dict(feed='https://k.example/jobs.rss'), 'F'),
    (dict(anbieter='greenhouse'), 'G'),
    (dict(gruppe_groesse=5, gruppe_bestaetigt=0, gruppe_stichproben=2), 'K'),
    (dict(js_hinweise=['spa-marker']), 'H'),
    (dict(), 'I'),
])
def test_klasse(b, erwartet):
    assert m.klasse({**m.LEERE_BELEGE, **b}) == erwartet
```

- [ ] **Step 2: Tests laufen lassen, Fehlschlag sehen**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py -k "praefix or gruppen or feed or js or klasse"`
Expected: FAIL mit `ModuleNotFoundError: No module named 'scraper.erreichbarkeit'`

- [ ] **Step 3: Modul anlegen** – `scraper/erreichbarkeit.py` mit Docstring (Zweck, Klassen, „nur lesen“), den Konstanten aus Interfaces, `LEERE_BELEGE: dict` (alle Schlüssel aus Task 3 mit Nullwerten: Zahlen 0, Listen `[]`, Strings `None`, `blaettern`/`gruppe_stellenwort` False) und den sechs Funktionen. `_links_gruppen` nutzt `urlsplit`, `urldefrag` und `einrichtung.LISTENENDE`/`NICHT_FOLGEN`; `_jobposting_auf_liste` nutzt `sitemap._LD` und `json.JSONDecoder(strict=False).raw_decode` wie `sitemap._jobposting`.

- [ ] **Step 4: Tests grün**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py -k "praefix or gruppen or feed or js or klasse"`
Expected: `15 passed`

- [ ] **Step 5: Commit**

```bash
git -C <wt> add scraper/erreichbarkeit.py tests/test_erreichbarkeit.py
git -C <wt> commit -m "Erreichbarkeit: Hilfsfunktionen und Klassenregel für den Messlauf"
```

---

### Task 2: Sitemap-Kandidaten und Stichproben

**Files:**
- Modify: `scraper/erreichbarkeit.py`
- Test: `tests/test_erreichbarkeit.py`

**Interfaces:**
- Consumes: `einrichtung._Robots(holen).text(basis) -> str | None`, `einrichtung._gleiche_firma(a, b) -> bool`, `einrichtung._stellenadressen(locs) -> list[str]`, `einrichtung._stellenseite(holen, url) -> bool`, `sitemap.xml_aus(content)` (ElementTree-Wurzel; `sitemapindex` oder `urlset`).
- Produces:
  - `_sitemap_kandidaten(basis: str, robots_text: str | None) -> list[str]` – `Sitemap:`-Zeilen aus `robots_text` (nur `https`, Host gleiche Firma wie `basis` per `_gleiche_firma` **oder** gleicher Host), danach `basis + name` für `SITEMAP_NAMEN`; Reihenfolge erhalten, Dubletten entfernt.
  - `_sitemap_stellen(kandidaten: list[str], holen) -> dict` – lädt höchstens `MAX_SITEMAP_DATEIEN` Dateien insgesamt (Index: Kinder mit `job|stelle|position|career|vacanc` zuerst), kappt Adressen auf `MAX_LOCS`, ermittelt `stellen = _stellenadressen(locs)`; bestätigt per `_stellenseite` höchstens 3 Adressen (aus `stellen`, sonst aus `locs` ab Pfadtiefe 2). Rückgabe `{'sitemaps_gefunden': [geladene URLs], 'sitemap_stellen': len(stellen) oder len(locs) wenn ohne Regex bestätigt, 'sitemap_bestaetigt': int, 'sitemap_dateien': int}`. Fehler beim Laden einer Datei → nächste Kandidatin.

- [ ] **Step 1: Failing Tests**

```python
def _sitemap(urls):
    return '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{u}</loc></url>' for u in urls) + '</urlset>'

def test_sitemap_kandidaten_robots_und_standardnamen():
    robots = 'User-agent: *\nSitemap: https://jobs.k.example/sitemap-jobs.xml\nSitemap: https://fremd.example/s.xml\nSitemap: http://k.example/unsicher.xml'
    k = m._sitemap_kandidaten('https://karriere.k.example', robots)
    assert k[0] == 'https://jobs.k.example/sitemap-jobs.xml' and 'https://fremd.example/s.xml' not in k
    assert k[1] == 'https://karriere.k.example/sitemap.xml' and len(k) == 1 + len(m.SITEMAP_NAMEN)

def test_sitemap_stellen_fremder_host_und_stichprobe():
    basis = 'https://jobs.fremdhost.example'  # Karriereseite auf fremdem Host: Kandidaten kommen von diesem Host
    stellen = [f'{basis}/offer/{i}' for i in range(10)]
    seiten = {basis + '/sitemap.xml': _sitemap(stellen), **{u: _jp() for u in stellen[:3]}}
    aufrufe = []
    e = m._sitemap_stellen(m._sitemap_kandidaten(basis, None), _web(seiten, aufrufe))
    assert e['sitemap_stellen'] == 10 and e['sitemap_bestaetigt'] == 3 and e['sitemap_dateien'] == 1
    assert len(aufrufe) == 4

def test_sitemap_stellen_riesig_hoechstens_drei_dateien():
    basis = 'https://k.example'
    index = '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<sitemap><loc>{basis}/teil-{i}.xml</loc></sitemap>' for i in range(10)) + '</sitemapindex>'
    gross = _sitemap([f'{basis}/seite-{i}' for i in range(6000)])
    seiten = {basis + '/sitemap.xml': index, **{f'{basis}/teil-{i}.xml': gross for i in range(10)}}
    aufrufe = []
    e = m._sitemap_stellen([basis + '/sitemap.xml'], _web(seiten, aufrufe))
    assert e['sitemap_dateien'] == 3 and len([a for a in aufrufe if a.endswith('.xml')]) == 3
    assert e['sitemap_stellen'] == 0 and e['sitemap_bestaetigt'] == 0
```

- [ ] **Step 2: Fehlschlag sehen**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py -k sitemap`
Expected: FAIL mit `AttributeError: … has no attribute '_sitemap_kandidaten'`

- [ ] **Step 3: Beide Funktionen implementieren** (Signaturen oben). Index-Kinder mit Stellenwort zuerst wie `einrichtung._sitemap_quelle`; Stichproben nur bei Seiten mit Pfadtiefe ≥ 2; Kappung mit `locs[:MAX_LOCS]`.

- [ ] **Step 4: Tests grün**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py -k sitemap`
Expected: `3 passed`

- [ ] **Step 5: Commit** – `git -C <wt> commit -m "Erreichbarkeit: Sitemap-Kandidaten und Stichproben"`

---

### Task 3: Klassifizierung einer Firma

**Files:**
- Modify: `scraper/erreichbarkeit.py`
- Test: `tests/test_erreichbarkeit.py`

**Interfaces:**
- Consumes: Task 1 und 2; `einrichtung._Links(html, basis).links`, `einrichtung._merkmal`, `einrichtung._stellenseite`, `einrichtung.anbieter_im_quelltext(html)`, `einrichtung.host_pruefung(sperrhosts(firma))`, `nachruesten.pruefe_ziel`, `http.zielschutz`, `http.ist_portal`, `liste._blaetterseite(link, start)`, `einrichtung.text_aus_html`.
- Produces:
  - `class AnfragenGrenze(Exception)`
  - `_zaehlend(holen, grenze: int = MAX_ANFRAGEN) -> tuple[callable, list]` – Wrapper, der jede Anfrage in einer Liste zählt und ab `grenze` `AnfragenGrenze` wirft.
  - `klassifiziere(firma: dict, holen=None) -> dict` – Ergebnis mit genau diesen Schlüsseln: `name`, `klasse`, `careers_url`, `seiten_url`, `belege` (= `LEERE_BELEGE`-Schlüssel: `links_gesamt`, `links_firma`, `gruppe_praefix`, `gruppe_groesse`, `gruppe_stichproben`, `gruppe_bestaetigt`, `gruppe_stellenwort`, `blaettern`, `sitemaps_gefunden`, `sitemap_stellen`, `sitemap_bestaetigt`, `sitemap_dateien`, `jobposting_auf_liste`, `feed`, `anbieter`, `js_hinweise`, `fehler`, `anfragen_grenze`), `anfragen`, `dauer_s`. Ablauf: Abruf in `with http.zielschutz(host_pruefung(sperrhosts(firma))), http.zielschutz(pruefe_ziel, gepinnt=True)` wie `einrichtung._finde_portal`; M1 Seite laden (`http.Jobportal` → `I` + `js_hinweise=['portal-weiterleitung']`, kein weiterer Abruf; `VerbotenDurchRobots`/`HTTPError`/`RequestException` → `fehler` = `'robots'`/`'HTTP <code>'`/Klassenname, Klasse `J`); Links, `_feed`, `_jobposting_auf_liste`, `anbieter_im_quelltext` (Typ oder `None`), `_js_hinweise`; M2 bis zu 2 Gruppen × 2 Stichproben, Abbruch nach der ersten Gruppe mit Bestätigung, `gruppe_stellenwort = bool(_merkmal(gruppe[0]))`; M4 `blaettern = any(_blaetterseite(l, seiten_url) for l in links)`; M3 `_sitemap_stellen(_sitemap_kandidaten(basis_der_seiten_url, robots.text(basis)), holen)`; `AnfragenGrenze` überall → `anfragen_grenze=True`, Klasse aus dem bis dahin Gesammelten.

- [ ] **Step 1: Failing Tests** (Fake-Web wie oben; `firma = dict(name='Beispiel', website='https://k.example', careers_url='https://k.example/jobs', status='offen', status_grund='Karriereseite nicht gefunden')`; `einrichtung.sperrhosts` liefert für diese Firma `set()`)

```python
def _liste(links, extra=''):
    return '<html><body><p>Offene Stellen</p>' + ''.join(f'<a href="{l}">Stelle</a>' for l in links) + extra + '</body></html>'

def test_klassifiziere_liste_ohne_blaettern_ist_c():
    basis, liste = 'https://k.example', 'https://k.example/jobs'
    stellen = [f'{basis}/jobs/stelle-{i}' for i in range(4)]
    seiten = {liste: _liste(stellen), **{u: _jp() for u in stellen}, basis + '/robots.txt': _fehler(404)}
    e = m.klassifiziere(firma, _web(seiten))
    assert e['klasse'] == 'C' and e['belege']['gruppe_praefix'] == '/jobs/' and e['belege']['gruppe_bestaetigt'] == 2
    assert e['anfragen'] <= m.MAX_ANFRAGEN

def test_klassifiziere_ohne_stellenwort_ist_d_und_mit_blaettern_b():
    basis, liste = 'https://k.example', 'https://k.example/karriere'
    stellen = [f'{basis}/karriere/sachbearbeiter-{i}' for i in range(3)]
    seiten = {liste: _liste(stellen), **{u: _jp() for u in stellen}, basis + '/robots.txt': _fehler(404)}
    assert m.klassifiziere(dict(firma, careers_url=liste), _web(seiten))['klasse'] == 'D'
    stellen2 = [f'{basis}/jobs/stelle-{i}' for i in range(3)]
    seiten2 = {basis + '/jobs': _liste(stellen2, '<a href="/jobs?page=2">2</a>'), **{u: _jp() for u in stellen2}, basis + '/robots.txt': _fehler(404)}
    assert m.klassifiziere(firma, _web(seiten2))['klasse'] == 'B'

def test_klassifiziere_sitemap_ist_a_vor_liste():
    basis, liste = 'https://k.example', 'https://k.example/jobs'
    stellen = [f'{basis}/offer/{i}' for i in range(5)]
    seiten = {liste: _liste([]), basis + '/robots.txt': f'Sitemap: {basis}/sitemap.xml', basis + '/sitemap.xml': _sitemap(stellen), **{u: _jp() for u in stellen}}
    e = m.klassifiziere(firma, _web(seiten))
    assert e['klasse'] == 'A' and e['belege']['sitemap_stellen'] == 5

def test_klassifiziere_fehler_nur_bei_erster_seite():
    seiten = {'https://k.example/jobs': _fehler(403)}
    e = m.klassifiziere(firma, _web(seiten))
    assert e['klasse'] == 'J' and e['belege']['fehler'] == 'HTTP 403' and e['anfragen'] == 1
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    seiten = {'https://k.example/jobs': _liste(stellen), **{u: _fehler(429) for u in stellen}, 'https://k.example/robots.txt': _fehler(404)}
    e = m.klassifiziere(firma, _web(seiten))
    assert e['klasse'] == 'K' and e['belege']['fehler'] is None

def test_klassifiziere_portal_weiterleitung_und_js():
    from scraper import http
    def holen(url):
        raise http.Jobportal('Weiterleitung auf Jobportal')
    e = m.klassifiziere(firma, holen)
    assert e['klasse'] == 'I' and e['belege']['js_hinweise'] == ['portal-weiterleitung'] and e['anfragen'] == 1
    seiten = {'https://k.example/jobs': '<html><body><div id="root"></div><noscript>JavaScript nötig</noscript></body></html>', 'https://k.example/robots.txt': _fehler(404)}
    assert m.klassifiziere(firma, _web(seiten))['klasse'] == 'H'

def test_klassifiziere_anfragen_grenze():
    basis = 'https://k.example'
    stellen = [f'{basis}/jobs/stelle-{i}' for i in range(4)]
    index = '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<sitemap><loc>{basis}/t{i}.xml</loc></sitemap>' for i in range(9)) + '</sitemapindex>'
    seiten = {basis + '/jobs': _liste(stellen), basis + '/robots.txt': f'Sitemap: {basis}/sitemap.xml', basis + '/sitemap.xml': index,
              **{f'{basis}/t{i}.xml': _sitemap([f'{basis}/x/y{j}' for j in range(10)]) for i in range(9)},
              **{f'{basis}/x/y{j}': '<html>kein JobPosting</html>' for j in range(10)}, **{u: '<html>kein JobPosting</html>' for u in stellen}}
    aufrufe = []
    e = m.klassifiziere(firma, _web(seiten, aufrufe))
    assert len(aufrufe) <= m.MAX_ANFRAGEN and e['anfragen'] <= m.MAX_ANFRAGEN
```

- [ ] **Step 2: Fehlschlag sehen**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py -k klassifiziere`
Expected: FAIL mit `AttributeError: … 'klassifiziere'`

- [ ] **Step 3: `_zaehlend`, `AnfragenGrenze`, `klassifiziere` implementieren** (Ablauf in Interfaces). `anfragen` = Länge der Zählliste; `dauer_s` per `time.monotonic()`. Die Reihenfolge M1 → M2 → M4 → M3 ist fest, damit die 12 Anfragen zuerst der Liste zugutekommen.

- [ ] **Step 4: Tests grün**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py`
Expected: alle bisherigen Tests `passed` (24)

- [ ] **Step 5: Commit** – `git -C <wt> commit -m "Erreichbarkeit: Klassifizierung je Firma mit Anfragengrenze"`

---

### Task 4: Auswahl, Ausgabe und Einstieg

**Files:**
- Modify: `scraper/erreichbarkeit.py`
- Test: `tests/test_erreichbarkeit.py`

**Interfaces:**
- Consumes: `scraper.companies.lade_unternehmen(pfad)`, `scraper.companies.wende_korrekturen_an(firmen, korrektur_pfad)`, `scraper.db.db_firmen('offen')`, `scraper.db.oeffentliche_firmennamen()`, `scraper.run._schreibe_text(pfad, text)`.
- Produces:
  - `GRUND = 'Karriereseite nicht gefunden'`
  - `firmen_auswahl(oeffentlich: list[dict], privat: list[dict], db_namen: set[str]) -> list[dict]` – öffentliche nur mit `name in db_namen`, private nur mit `name not in db_namen`; Bedingung `status == 'offen' and status_grund == GRUND and careers_url`; Dubletten nach `name` weg; sortiert nach `name`.
  - `_firmen_laden(korrektur_pfad: str) -> tuple[list[dict], list[dict], set[str]]` – `(wende_korrekturen_an(lade_unternehmen(Path(korrektur_pfad).parent / 'companies.csv'), Path(korrektur_pfad)), datenbank.db_firmen('offen'), set(datenbank.oeffentliche_firmennamen()))`.
  - `zusammenfassung(ergebnisse: list[dict], gesamt: int, ab: int) -> str` – Markdown: Kopf „Erreichbarkeit – Messlauf“ mit Datum, Zeile „n von gesamt klassifiziert (ab ab)“, Tabelle `| Klasse | Bedeutung | Firmen | Anteil |` über alle `KLASSEN` in der Reihenfolge A B C D E F G H K I J, danach je Klasse bis 5 Zeilen `- name – careers_url` und, wenn `anfragen_grenze`-Fälle existieren, deren Zahl.
  - `main(argv: list[str], holen=http.hole, firmen_laden=_firmen_laden, jetzt=time.monotonic, korrektur_pfad='data/firmen_korrekturen.csv') -> int` – `argparse`: Unterbefehl `messen`, `--ab` (int, 0), `--anzahl` (int, 0 = alle), `--ausgabe` (Pfad, Pflicht), `--budget-min` (int, 80). Schreibt `ergebnisse.json` (Liste der `klassifiziere`-Ergebnisse, `ensure_ascii=False`, `indent=1`) und `zusammenfassung.md` in `--ausgabe`, auch bei Budget-Ende (dann zusätzlich Zeile „abgebrochen nach i von n; Fortsetzung: --ab <ab+i>“). stdout nur: `Erreichbarkeit: {n} Firmen ausgewählt (ab {ab})`, alle 25 Firmen `Erreichbarkeit: {i}/{n}, Klassen {zähler}`, am Ende `Erreichbarkeit: fertig, Klassen {zähler}` bzw. `Erreichbarkeit: Budget erreicht nach {i}/{n}`. Rückgabe 0; bei Ausnahme in `firmen_laden` Meldung `Erreichbarkeit: Firmenliste nicht ladbar` und 1.

- [ ] **Step 1: Failing Tests**

```python
def test_firmen_auswahl_filter_und_dubletten():
    oeff = [dict(name='A', status='offen', status_grund=m.GRUND, careers_url='https://a.example/jobs'), dict(name='B', status='offen', status_grund=m.GRUND, careers_url=''), dict(name='C', status='aktiv', status_grund='', careers_url='https://c.example')]
    priv = [dict(name='D', status='offen', status_grund=m.GRUND, careers_url='https://d.example/k'), dict(name='A', status='offen', status_grund=m.GRUND, careers_url='https://a2.example')]
    assert [f['name'] for f in m.firmen_auswahl(oeff, priv, {'A', 'B', 'C'})] == ['A', 'D']

def test_main_schreibt_dateien_und_nennt_keine_namen(tmp_path, capsys):
    firmen = [dict(name=f'Geheim{i}', status='offen', status_grund=m.GRUND, careers_url=f'https://g{i}.example/jobs') for i in range(3)]
    seiten = {f'https://g{i}.example/jobs': _fehler(403) for i in range(3)}
    rc = m.main(['messen', '--ausgabe', str(tmp_path), '--ab', '1'], holen=_web(seiten), firmen_laden=lambda pfad: ([], firmen, set()))
    assert rc == 0
    daten = json.loads((tmp_path / 'ergebnisse.json').read_text(encoding='utf-8'))
    assert [d['name'] for d in daten] == ['Geheim1', 'Geheim2'] and all(d['klasse'] == 'J' for d in daten)
    md = (tmp_path / 'zusammenfassung.md').read_text(encoding='utf-8')
    assert '| J | fehler_neu | 2 |' in md and 'Geheim1' in md
    out = capsys.readouterr().out
    assert 'Geheim' not in out and 'Erreichbarkeit: 2 Firmen ausgewählt (ab 1)' in out

def test_main_budget_ende_schreibt_fortsetzung(tmp_path):
    firmen = [dict(name=f'F{i}', status='offen', status_grund=m.GRUND, careers_url=f'https://f{i}.example/jobs') for i in range(5)]
    zeiten = iter([0, 0, 1, 2, 79 * 60 + 1, 79 * 60 + 2, 79 * 60 + 3, 79 * 60 + 4, 10_000, 10_001])
    rc = m.main(['messen', '--ausgabe', str(tmp_path), '--budget-min', '80'], holen=_web({}), firmen_laden=lambda pfad: ([], firmen, set()), jetzt=lambda: next(zeiten))
    assert rc == 0
    md = (tmp_path / 'zusammenfassung.md').read_text(encoding='utf-8')
    assert 'Fortsetzung: --ab' in md and len(json.loads((tmp_path / 'ergebnisse.json').read_text(encoding='utf-8'))) < 5

def test_main_firmenliste_nicht_ladbar(tmp_path, capsys):
    def kaputt(pfad):
        raise RuntimeError('DB weg')
    assert m.main(['messen', '--ausgabe', str(tmp_path)], firmen_laden=kaputt) == 1
    assert 'Firmenliste nicht ladbar' in capsys.readouterr().out
```

- [ ] **Step 2: Fehlschlag sehen**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py -k "auswahl or main"`
Expected: FAIL mit `AttributeError: … 'firmen_auswahl'`

- [ ] **Step 3: Implementieren** (Signaturen oben; Budgetprüfung vor jeder Firma: `jetzt() - start >= budget_min * 60 - 60` → abbrechen; `if __name__ == '__main__': raise SystemExit(main(sys.argv[1:]))`).

- [ ] **Step 4: Alle Tests grün, Suite ohne Regression**

Run: `py -B -m pruefe_offline tests/test_erreichbarkeit.py` → `28 passed`
Run: `py -B -m pruefe_offline` → alle grün (Zahl im Agentenprotokoll festhalten)

- [ ] **Step 5: Commit** – `git -C <wt> commit -m "Erreichbarkeit: Firmenauswahl, Ausgabe und Einstieg messen"`

---

### Task 5: Privater Workflow, Steckbrief, Doku, Halte-Punkte

**Files:**
- Create (privates Repo, eigener Zweig `erreichbarkeit-messung` ab `origin/main`): `jobradar-privat/.github/workflows/erreichbarkeit-messung.yml`
- Modify: `docs/laeufe.yml` (Eintrag `privat/erreichbarkeit-messung`), `HANDOFF.md` (höchstens 3 Zeilen), `docs/STATUS.md` (ein P-Punkt „Messlauf Handstart ausstehend“)
- Test: `tests/test_lauf_steckbrief.py` (bestehend)

**Interfaces:**
- Consumes: Task 4 (`python -m scraper.erreichbarkeit messen …`), Secrets des privaten Repos `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` (wie `karriere-suche.yml`).
- Produces: Artefakt `erreichbarkeit-messung-<run_id>` mit `ergebnisse.json` und `zusammenfassung.md`, 14 Tage.

- [ ] **Step 1: Workflow-Datei anlegen** (Vorbild `karriere-suche.yml`; Aktionen mit denselben gepinnten SHAs wie dort bzw. `actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2` aus `.github/workflows/groq-probe.yml`):

```yaml
name: Erreichbarkeit messen
on:
  workflow_dispatch:
    inputs:
      ab:     {description: "Erste Firma (0-basiert), für die Fortsetzung", default: "0"}
      anzahl: {description: "Höchstens so viele Firmen (0 = alle)", default: "0"}
permissions: {contents: read}
concurrency: {group: private-erreichbarkeit-messung, cancel-in-progress: false}
jobs:
  messen:
    runs-on: ubuntu-latest
    timeout-minutes: 95
    steps:
      - uses: actions/checkout@<SHA wie karriere-suche.yml> # v7
        with: {repository: testgaly99/jobradar, ref: main, persist-credentials: false}
      - uses: actions/setup-python@<SHA wie karriere-suche.yml> # v6
        with: {python-version: '3.12'}
      - run: pip install -r requirements.txt
      - name: Karriereseiten klassifizieren
        run: python -m scraper.erreichbarkeit messen --ab "${{ inputs.ab }}" --anzahl "${{ inputs.anzahl }}" --budget-min 80 --ausgabe "$RUNNER_TEMP/messung"
        env: {SUPABASE_URL: "${{ secrets.SUPABASE_URL }}", SUPABASE_SERVICE_KEY: "${{ secrets.SUPABASE_SERVICE_KEY }}"}
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2
        if: always()
        with: {name: "erreichbarkeit-messung-${{ github.run_id }}", path: "${{ runner.temp }}/messung", retention-days: 14, if-no-files-found: warn}
```

- [ ] **Step 2: Steckbrief** in `docs/laeufe.yml` ergänzen (alphabetisch bei den `privat/`-Einträgen):

```yaml
privat/erreichbarkeit-messung:
  repo: privat
  umgebaut: false
  nachstart: ja  # nur Handstart, kein Zeitplan; Budget 80 min + 15 min Puffer = Zeitgrenze 95
```

- [ ] **Step 3: Steckbrief-Test**

Run: `py -B -m pruefe_offline tests/test_lauf_steckbrief.py`
Expected: `passed`

- [ ] **Step 4: Doku** – HANDOFF-Kopf: „Teilplan 1 gebaut (Commit …), Halte: öffentlicher PR, privater Push, Handstart“; STATUS: P-Punkt mit Nachprüfung „Artefakt gelesen, Bericht in `docs-privat/erreichbarkeit-messung-<datum>.md`“.

- [ ] **Step 5: Sperrprüfung und Commits**

Run: `git -C <wt> add -A docs/laeufe.yml HANDOFF.md docs/STATUS.md && py -I <privat>/docs-privat/scan_pr.py <wt> <privat>/docs-privat/sperrbegriffe.txt`
Expected: `0` Treffer
Commits: öffentlich `Erreichbarkeit: Steckbrief Messlauf und Doku`; privat `Workflow: Erreichbarkeit messen (Handstart, Artefakt 14 Tage)`.

- [ ] **Step 6: Halte-Punkte (je eine Klickfrage, in dieser Reihenfolge)**
  1. 🛑 Öffentlicher PR `erreichbarkeit` → `main` öffnen und mergen? (Der private Workflow lädt `testgaly99/jobradar@main`; ohne Merge fehlt das Modul.) Nach dem Merge: `LESERVERSION` wird hier **nicht** erhöht (kommt in Teilplan 2).
  2. 🛑 Privaten Zweig `erreichbarkeit-messung` pushen und mergen?
  3. 🛑 Handstart `erreichbarkeit-messung.yml` (Eingaben leer)? Fragetext enthält: „Steckbrief geprüft: Dienste Supabase (lesend), Firmen-Websites; Ausfälle: HTTP-Fehler je Firma = Klasse J, Budget-Ende = Teilergebnis mit Fortsetzung; Grenzen: 12 Anfragen je Firma, 80 min, ~433 Firmen ≈ 60–75 min.“ Risiko für den Nutzer: Abrufe nur von GitHub-Servern mit dem bekannten User-Agent, keine Daten auf dem PC.
  4. Nach dem Lauf (Claude, ohne Klick): `gh run download <id> -R <privat> -n erreichbarkeit-messung-<id> -D <scratchpad>`; `zusammenfassung.md` nach `jobradar-privat/docs-privat/erreichbarkeit-messung-<datum>.md` kopieren (Commit privat); Klassenverteilung dem Nutzer vorstellen; 🛑 Klickfrage „W1-Auswahl“ (welche Klassen ≥ 15 Firmen gebaut werden) → Teilplan 2.

---

## Selbstprüfung (ausgeführt beim Schreiben)

- **Spec-Abdeckung 6.1:** Eingabe aus DB + CSV (Task 4), ≤ 12 Anfragen (Task 3), M1–M5 (Task 1–3), Klassen A–K inkl. K (Task 1), Ausgabe JSON + Markdown als Artefakt, Log nur Zähler (Task 4/5), keine DB-Schreibzugriffe (Global), Budget 80 min mit Fortsetzung `--ab` (Task 4), Abnahme und W1-Schwelle (Task 5 Schritt 6). Nicht in diesem Teilplan: W1, W2, K (eigene Teilpläne, Spec 6.2–6.4).
- **Abweichung vom Entwurf, bewusst:** M2 prüft bis zu 2 Gruppen × 2 Stichproben (statt „höchstens 3 Adressen“ einer Gruppe), damit eine Navigationsgruppe die Stellengruppe nicht verdeckt; Anfragenbudget bleibt 12. Klasse A verlangt 1 bestätigte Stichprobe bei ≥ 3 Stellenadressen (Messung, nicht Aktivierung). Neu seit der Endprüfung (Q1026, 25.12.): M2b lädt eine Unterseite mit Stellensuche, wenn die erste Seite nichts bestätigt; das Budget von 12 bleibt.
- **Typen:** `klassifiziere` liefert `belege` mit genau den `LEERE_BELEGE`-Schlüsseln; `klasse()` liest nur diese; `zusammenfassung()` nutzt `KLASSEN`.
- **Review Focus:** 1 → Task 3 Test `portal_weiterleitung`; 2 → Task 2 Test `fremder_host`; 3 → Task 2 Test `riesig`; 4 → Task 3 Test `fehler_nur_bei_erster_seite`; 5 → Task 1 Test `feed_und_jobposting_auf_liste`.
- **Proportion:** Plan ≈ Entwurfslänge; Code nur in Tests und einer YAML-Vorlage.
