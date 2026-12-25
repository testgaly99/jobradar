"""Messlauf Erreichbarkeit (Plan docs/superpowers/plans/2026-12-25-erreichbarkeit-teil1-messlauf.md), nur gespeicherte Antworten."""
import json
import socket
from types import SimpleNamespace

import pytest
import requests

from scraper import erreichbarkeit as m


@pytest.fixture(autouse=True)
def ohne_live_db(monkeypatch):
    from scraper import db
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)


def _fehler(code):
    antwort = requests.Response()
    antwort.status_code = code
    return requests.HTTPError(str(code), response=antwort)


def _web(seiten, aufrufe=None):
    """seiten: URL -> Text oder Ausnahme; unbekannte URL = HTTP 404."""
    def holen(url):
        if aufrufe is not None:
            aufrufe.append(url)
        wert = seiten.get(url, _fehler(404))
        if isinstance(wert, Exception):
            raise wert
        return SimpleNamespace(text=wert, content=wert.encode('utf-8'), url=url)
    return holen


def _jp(titel='Data Analyst'):
    return '<html><script type="application/ld+json">' + json.dumps({'@type': 'JobPosting', 'title': titel}) + '</script></html>'


def test_praefix():
    assert m._praefix(['https://k.example/karriere/stellen/a-1', 'https://k.example/karriere/stellen/b-2']) == '/karriere/stellen/'
    assert m._praefix(['https://k.example/a/x', 'https://k.example/b/y']) == ''


def test_links_gruppen_groesste_zuerst_ohne_fremde_hosts():
    seite = 'https://k.example/jobs'
    links = [f'https://k.example/jobs/stelle-{i}' for i in range(4)] + ['https://k.example/news/a', 'https://k.example/news/b', 'https://k.example/news/c', 'https://fremd.example/jobs/x', 'https://k.example/jobs', 'https://k.example/jobs/stelle-0#top']
    gruppen = m._links_gruppen(links, seite)
    assert gruppen[0][0] == '/jobs/' and len(gruppen[0][1]) == 4
    assert [g[0] for g in gruppen] == ['/jobs/', '/news/']


def test_links_gruppen_www_ist_derselbe_host():
    links = [f'https://www.k.example/jobs/stelle-{i}' for i in range(3)] + ['https://jobs.k.example/jobs/x']
    assert m._links_gruppen(links, 'https://k.example/jobs') == [('/jobs/', links[:3])]


def test_links_gruppen_mit_schluss_schraegstrich():
    links = [f'https://k.example/job/analyst-{i}/' for i in range(3)]
    assert m._links_gruppen(links, 'https://k.example/karriere') == [('/job/', links)]
    assert m._praefix(links) == '/job/'


def test_feed_und_jobposting_auf_liste():
    html = '<link rel="alternate" type="application/rss+xml" href="/jobs.rss">' + \
           '<script type="application/ld+json">{"@type":"ItemList","itemListElement":[{"item":{"@type":"JobPosting","title":"A"}},{"item":{"@type":"JobPosting","title":"B"}}]}</script>' + \
           '<script type="application/ld+json">{kaputt</script>'
    assert m._feed(html, 'https://k.example/jobs') == 'https://k.example/jobs.rss'
    assert m._jobposting_auf_liste(html) == 2
    assert m._feed('<html></html>', 'https://k.example/') is None and m._jobposting_auf_liste('<html></html>') == 0


@pytest.mark.parametrize('titel, href, erwartet', [
    ('Firma &raquo; Feed', '/feed/', None),
    ('Firma &raquo; Feed', 'https://jobs.k.example/feed/', None),  # Stellenwort nur im Host
    ('Firma &raquo; Karriere Kommentar-Feed', '/karriere/feed/', None),
    ('Offene Stellen', '/feed/?post_type=x', 'https://k.example/feed/?post_type=x'),
    ('Firma', '/feed/?post_type=job', 'https://k.example/feed/?post_type=job'),
    ('Firma', '/karriere/rss.xml', 'https://k.example/karriere/rss.xml'),
])
def test_feed_nur_mit_stellenwort(titel, href, erwartet):
    blog = '<link rel="alternate" type="application/rss+xml" title="Firma" href="/feed/">'
    html = blog + f'<link rel="alternate" type="application/rss+xml" title="{titel}" href="{href}">'
    assert m._feed(html, 'https://k.example/karriere') == erwartet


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
    (dict(gruppe_praefix='/jobs/', gruppe_groesse=5, gruppe_stichproben=2), 'K'),
    (dict(js_hinweise=['spa-marker']), 'H'),
    (dict(), 'I'),
    # K nur bei stellenartigem Präfix und geladener Stichprobe, sonst weiter zu H/I
    (dict(gruppe_praefix='/karriere/stellen/', gruppe_groesse=5, gruppe_stichproben=2, js_hinweise=['spa-marker']), 'K'),
    (dict(gruppe_praefix='/stellenangebote/', gruppe_groesse=5, gruppe_stichproben=1), 'K'),
    (dict(gruppe_praefix='/', gruppe_groesse=6, gruppe_stichproben=2, js_hinweise=['spa-marker']), 'H'),
    (dict(gruppe_praefix='/', gruppe_groesse=6, gruppe_stichproben=2), 'I'),
    (dict(gruppe_praefix='/karriere/', gruppe_groesse=6, gruppe_stichproben=2, js_hinweise=['mehr-laden']), 'H'),
    (dict(gruppe_praefix='/jobs/', gruppe_groesse=5, gruppe_stichproben=0, js_hinweise=['spa-marker']), 'H'),
    (dict(gruppe_praefix='/jobs/', gruppe_groesse=5, gruppe_stichproben=0), 'I'),
    (dict(gruppe_praefix='/jobs/', gruppe_groesse=5, gruppe_stichproben=1, js_hinweise=['host-abgewiesen']), 'I'),
    (dict(gruppe_praefix='/jobs/', gruppe_groesse=5, gruppe_stichproben=1, js_hinweise=['spa-marker', 'host-abgewiesen']), 'H'),
    (dict(js_hinweise=['unterseite-geladen']), 'I'),
    # Reihenfolge F vor G, Schwelle der Sitemap
    (dict(feed='https://k.example/jobs.rss', anbieter='greenhouse'), 'F'),
    (dict(sitemap_bestaetigt=1, sitemap_stellen=2), 'I'),
    (dict(sitemap_bestaetigt=1, sitemap_stellen=3), 'A'),
])
def test_klasse(b, erwartet):
    assert m.klasse({**m.LEERE_BELEGE, **b}) == erwartet


def _sitemap(urls):
    return '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{u}</loc></url>' for u in urls) + '</urlset>'

def test_sitemap_kandidaten_robots_und_standardnamen():
    robots = 'User-agent: *\nSitemap: https://jobs.k.example/sitemap-jobs.xml\nSitemap: https://fremd.example/s.xml\nSitemap: http://k.example/unsicher.xml'
    k = m._sitemap_kandidaten('https://karriere.k.example', robots)
    assert k[0] == 'https://jobs.k.example/sitemap-jobs.xml' and 'https://fremd.example/s.xml' not in k
    assert k[1:] == ['https://karriere.k.example' + n for n in m.SITEMAP_NAMEN]
    # nur robots-Zeilen nach Stellenwort sortiert; Geratenes immer dahinter, auch /sitemap-jobs.xml
    k = m._sitemap_kandidaten('https://k.example', 'Sitemap: https://k.example/seiten.xml\nSitemap: https://k.example/stellen.xml')
    assert k == ['https://k.example' + n for n in ('/stellen.xml', '/seiten.xml', *m.SITEMAP_NAMEN)]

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

def test_sitemap_index_stellen_kind_zuerst_trotz_job_host():
    basis = 'https://jobs.k.example'  # "job" im Host darf nicht jedes Kind bevorzugen
    kinder = [f'{basis}/{n}.xml' for n in ('pages', 'news', 'jobs')]
    index = '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<sitemap><loc>{u}</loc></sitemap>' for u in kinder) + '</sitemapindex>'
    aufrufe = []
    m._sitemap_stellen([basis + '/sitemap.xml'], _web({basis + '/sitemap.xml': index}, aufrufe))
    assert aufrufe == [basis + '/sitemap.xml', kinder[2], kinder[0], kinder[1]]

def test_stellen_sitemap_aus_robots_wird_vor_den_anderen_geladen():
    basis, stellen = 'https://k.example', [f'https://k.example/job/analyst-{i}' for i in range(10)]
    namen = ('seiten', 'news', 'bilder', 'stellen-sitemap')
    seiten = {basis + '/jobs': _liste([]), basis + '/robots.txt': '\n'.join(f'Sitemap: {basis}/{n}.xml' for n in namen),
              **{f'{basis}/{n}.xml': _sitemap([f'{basis}/{n}']) for n in namen[:3]},
              basis + '/stellen-sitemap.xml': _sitemap(stellen), **{u: _jp() for u in stellen}}
    e = m.klassifiziere(firma, _web(seiten))
    assert e['klasse'] == 'A' and e['belege']['sitemaps_gefunden'] == [basis + '/stellen-sitemap.xml']

def test_sitemap_stellen_ohne_bestaetigung_probiert_naechste():
    basis = 'https://k.example'
    alt, neu = [f'{basis}/job/alt-{i}' for i in range(5)], [f'{basis}/job/neu-{i}' for i in range(4)]
    seiten = {basis + '/a.xml': _sitemap(alt), basis + '/b.xml': _sitemap(neu), **{u: '<html>abgelaufen</html>' for u in alt}}
    e = m._sitemap_stellen([basis + '/a.xml', basis + '/b.xml'], _web({**seiten, **{u: _jp() for u in neu}}))
    assert e['sitemap_stellen'] == 4 and e['sitemap_bestaetigt'] == 3 and e['sitemap_dateien'] == 2
    e = m._sitemap_stellen([basis + '/a.xml', basis + '/b.xml'], _web(seiten))  # nirgends bestätigt: erster Fund bleibt
    assert e['sitemap_stellen'] == 5 and e['sitemap_bestaetigt'] == 0 and e['sitemap_dateien'] == 2

def test_sitemap_stellen_kappt_auf_max_locs():
    basis = 'https://k.example'
    seiten = {basis + '/sitemap.xml': _sitemap([f'{basis}/job/analyst-{i}' for i in range(6000)])}
    e = m._sitemap_stellen([basis + '/sitemap.xml'], _web(seiten))
    assert e['sitemap_stellen'] == 5000


firma = dict(name='Beispiel', website='https://k.example', careers_url='https://k.example/jobs', status='offen',
             status_grund='Karriereseite nicht gefunden')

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

NAV = [f'https://k.example/{p}' for p in ('unternehmen', 'produkte', 'kontakt', 'impressum', 'datenschutz', 'presse')]
KARRIERESEITE = 'https://k.example/karriere'

def _seite(links, extra='', **weitere):
    """Karriereseite mit Links; alle Linkziele laden ohne JobPosting, sofern `weitere` nichts anderes sagt."""
    return {KARRIERESEITE: _liste(links, extra), **{l: '<html>kein JobPosting</html>' for l in links}, **weitere}

def test_navigation_ist_nicht_k():
    f = dict(firma, careers_url=KARRIERESEITE)
    e = m.klassifiziere(f, _web(_seite(NAV)))
    assert e['klasse'] == 'I' and e['belege']['gruppe_praefix'] == '/' and e['belege']['gruppe_stichproben'] == 2
    assert m.klassifiziere(f, _web(_seite(NAV, '<div id="root"></div><button>Mehr laden</button>')))['klasse'] == 'H'

def test_untermenue_der_karriereseite_verdeckt_stellenliste_nicht():
    menue = [f'{KARRIERESEITE}/{p}' for p in ('benefits', 'team', 'ausbildung', 'studium', 'faq')]
    f = dict(firma, careers_url=KARRIERESEITE)
    assert m.klassifiziere(f, _web(_seite(menue)))['klasse'] == 'I'
    e = m.klassifiziere(f, _web(_seite(menue + [f'https://k.example/jobs/stelle-{i}' for i in range(3)])))
    assert e['klasse'] == 'K' and e['belege']['gruppe_praefix'] == '/jobs/'

def test_belege_gruppen_und_unterseite():
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(4)]
    unterseite = 'https://www.k.example/karriere/stellenangebote'
    links = [KARRIERESEITE + '#oben', 'https://fremd.example/stellenangebote', *NAV, unterseite, *stellen]
    aufrufe = []
    b = m.klassifiziere(dict(firma, careers_url=KARRIERESEITE), _web(_seite(links), aufrufe))['belege']
    assert b['gruppen'] == [{'praefix': '/jobs/', 'groesse': 4, 'beispiele': stellen[2:]},
                            {'praefix': '/', 'groesse': 6, 'beispiele': [NAV[3], NAV[4]]}]
    assert b['unterseite'] == unterseite and aufrufe.count(unterseite) == 1
    assert len(m.LEERE_BELEGE) == 20 and set(b) == set(m.LEERE_BELEGE) and m.LEERE_BELEGE['gruppen'] == []

@pytest.mark.parametrize('link, erwartet', [
    ('https://jobs.k.example/stellenangebote#top', 'https://jobs.k.example/stellenangebote'),  # andere Unteradresse, gleiche Firma
    ('https://k.example/stellenangebote', 'https://k.example/stellenangebote'),
    ('https://fremd.example/stellenangebote', None),
])
def test_belege_unterseite_auf_unteradresse_derselben_firma(link, erwartet):
    seite = 'https://www.k.example/karriere'
    b = m.klassifiziere(dict(firma, careers_url=seite), _web({seite: _liste(['https://www.k.example/kontakt', link])}))['belege']
    assert b['unterseite'] == erwartet

def test_zwei_robots_karten_stellen_in_der_zweiten_reichen_die_anfragen():
    basis, stellen = 'https://k.example', [f'https://k.example/offer/{i}' for i in range(5)]
    inhalte = [f'{basis}/inhalt/{i}' for i in range(3)]
    menue = [f'{basis}/unternehmen/{i}' for i in range(7)]
    seiten = _seite(NAV + menue, **{basis + '/robots.txt': f'Sitemap: {basis}/a.xml\nSitemap: {basis}/b.xml', basis + '/a.xml': _sitemap(inhalte),
                                    basis + '/b.xml': _sitemap(stellen), **{u: 'x' for u in inhalte}, **{u: _jp() for u in stellen}})
    e = m.klassifiziere(dict(firma, careers_url=KARRIERESEITE), _web(seiten))
    assert e['klasse'] == 'A' and e['anfragen'] == m.MAX_ANFRAGEN

def test_belege_gruppen_hoechstens_zehn_und_unterseite_nie_die_seite_selbst():
    seite = 'https://k.example/stellenangebote'
    links = [seite, *(f'https://k.example/bereich-{i}/{j}' for i in range(12) for j in range(3))]
    b = m.klassifiziere(dict(firma, careers_url=seite), _web({seite: _liste(links)}))['belege']
    assert len(b['gruppen']) == 10 and b['unterseite'] is None

UNTERSEITE = 'https://k.example/karriere/stellenangebote'

def _mit_unterseite(links, inhalt, **weitere):
    """Erste Seite: Navigation und „Alle Stellen“; Unterseite: dieselbe Navigation und ihre eigenen Links."""
    return {**_seite(NAV + [UNTERSEITE]), UNTERSEITE: _liste(NAV + links, inhalt), **{l: '<html>kein JobPosting</html>' for l in links}, **weitere}

def _miss(seiten):
    aufrufe = []
    return m.klassifiziere(dict(firma, careers_url=KARRIERESEITE), _web(seiten, aufrufe)), aufrufe

@pytest.mark.parametrize('praefix, inhalt, erwartet', [
    ('/karriere/sachbearbeiter-', '', 'D'),
    ('/jobs/analyst-', '', 'C'),
    ('/jobs/analyst-', f'<a href="{UNTERSEITE}?page=2">2</a>', 'B'),  # Blättern zählt auf der Seite mit der Liste
])
def test_unterseite_mit_stellenliste_wird_gelesen(praefix, inhalt, erwartet):
    stellen = [f'https://k.example{praefix}{i}' for i in range(5)]
    e, aufrufe = _miss(_mit_unterseite(stellen, inhalt, **{u: _jp() for u in stellen}))
    b = e['belege']
    assert e['klasse'] == erwartet and b['js_hinweise'] == ['unterseite-geladen'] and e['seiten_url'] == KARRIERESEITE
    assert b['gruppe_groesse'] == 5 and b['gruppe_bestaetigt'] == 2 and b['gruppen'][0]['beispiele'] == stellen[2:4]
    assert b['unterseite'] == UNTERSEITE and b['links_gesamt'] == 11 + bool(inhalt)
    assert aufrufe[:6] == [KARRIERESEITE, NAV[3], NAV[4], UNTERSEITE, *stellen[2:4]]  # Navigation nicht doppelt
    assert e['anfragen'] == len(aufrufe) <= m.MAX_ANFRAGEN

def test_unterseite_nur_wenn_die_erste_seite_nichts_bestaetigt():
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    e, aufrufe = _miss(_seite([UNTERSEITE, *stellen], **{u: _jp() for u in stellen}))
    assert e['klasse'] == 'C' and e['belege']['unterseite'] == UNTERSEITE and e['belege']['js_hinweise'] == []
    assert UNTERSEITE not in aufrufe

def test_ohne_unterseite_kein_zusatzabruf():
    e, aufrufe = _miss(_seite(NAV))
    assert e['belege']['unterseite'] is None and e['belege']['js_hinweise'] == []
    assert aufrufe[:4] == [KARRIERESEITE, NAV[3], NAV[4], 'https://k.example/robots.txt']

@pytest.mark.parametrize('code, hinweise', [(404, []), (403, ['host-abgewiesen']), (429, ['host-abgewiesen'])])
def test_unterseite_nicht_ladbar_klasse_aus_der_ersten_seite(code, hinweise):
    e, aufrufe = _miss({**_mit_unterseite([], ''), UNTERSEITE: _fehler(code)})
    assert e['klasse'] == 'I' and e['belege']['fehler'] is None and e['belege']['js_hinweise'] == hinweise
    assert (aufrufe[-1] == UNTERSEITE) is bool(hinweise)  # 404: Sitemap-Suche läuft weiter

def test_unterseite_als_letzte_erlaubte_anfrage(monkeypatch):
    monkeypatch.setattr(m, 'MAX_ANFRAGEN', 4)
    stellen = [f'https://k.example/jobs/analyst-{i}' for i in range(5)]
    e, aufrufe = _miss(_mit_unterseite(stellen, '', **{u: _jp() for u in stellen}))
    b = e['belege']
    assert aufrufe[-1] == UNTERSEITE and len(aufrufe) == 4 and b['anfragen_grenze'] is True
    assert e['klasse'] == 'I' and b['js_hinweise'] == ['unterseite-geladen']
    assert b['gruppe_praefix'] == '/jobs/' and b['gruppe_stichproben'] == 0  # mehr Stellenlinks, aber keiner geladen

def test_unterseite_belege_werden_zusammengefuehrt():
    greenhouse = '<script src="https://boards.greenhouse.io/embed/job_board/js?for=beispiel"></script>'
    e, _ = _miss(_mit_unterseite([], greenhouse))
    assert e['klasse'] == 'G' and e['belege']['gruppe_praefix'] == '/' and e['belege']['links_gesamt'] == 7  # M2 der ersten Seite
    stellen = [f'https://k.example/jobs/analyst-{i}' for i in range(5)]
    e, _ = _miss(_mit_unterseite(stellen, '<button>Mehr laden</button>'))
    assert e['klasse'] == 'K' and e['belege']['js_hinweise'] == ['mehr-laden', 'unterseite-geladen']

@pytest.mark.parametrize('oben, unten_stellen', [('', []), ('<button>Mehr laden</button>', [f'https://k.example/jobs/analyst-{i}' for i in range(5)])])
def test_js_hinweise_beider_seiten_zaehlen(oben, unten_stellen):
    """JavaScript-Liste auf der Unterseite, oder JS-Hinweis oben und mehr Stellenlinks unten, die nicht laden: H, nicht I."""
    seiten = _mit_unterseite(unten_stellen, '' if oben else '<button>Mehr laden</button>',
                             **{KARRIERESEITE: _liste(NAV + [UNTERSEITE], oben)}, **{u: _fehler(404) for u in unten_stellen})
    e, _ = _miss(seiten)
    assert e['klasse'] == 'H' and e['belege']['js_hinweise'] == ['mehr-laden', 'unterseite-geladen']

def test_unterseite_auf_jobhost_prueft_dort_verlinkte_stellen():
    """Seite 1 verlinkt Stellen auf jobs.k.example (fremder Host, nicht gruppiert); die Unterseite dort zeigt dieselben: C, nicht I."""
    unter = 'https://jobs.k.example/stellenangebote'
    stellen = [f'https://jobs.k.example/jobs/analyst-{i}' for i in range(5)]
    seiten = {**_seite(NAV + [unter] + stellen), unter: _liste(stellen), **{u: _jp() for u in stellen}}
    e, _ = _miss(seiten)
    assert e['belege']['unterseite'] == unter and e['klasse'] == 'C' and e['belege']['gruppe_bestaetigt'] == 2

def test_unterseite_auf_jobportal_wird_markiert():
    e, aufrufe = _miss({**_mit_unterseite([], ''), UNTERSEITE: m.http.Jobportal('Weiterleitung auf Jobportal')})
    assert e['klasse'] == 'I' and e['belege']['js_hinweise'] == ['portal-weiterleitung']
    assert 'https://k.example/robots.txt' in aufrufe  # Sitemap-Suche läuft weiter

def test_unterseite_mit_gleichem_menue_kostet_die_sitemap_nicht():
    menue = [f'https://k.example/unternehmen/{i}' for i in range(7)]
    stellen = [f'https://k.example/offer/{i}' for i in range(5)]
    seiten = {**_seite(NAV + menue + [UNTERSEITE]), UNTERSEITE: _liste([KARRIERESEITE] + NAV + menue),
              'https://k.example/sitemap.xml': _sitemap(stellen), **{u: _jp() for u in stellen}}
    e, aufrufe = _miss(seiten)
    assert e['klasse'] == 'A' and len(set(aufrufe)) == len(aufrufe) == 11

def test_unterseite_kaputt_wird_markiert(monkeypatch):
    echt = m._js_hinweise
    def hinweise(html, links_firma):
        if 'kaputt' in html:
            raise ValueError
        return echt(html, links_firma)
    monkeypatch.setattr(m, '_js_hinweise', hinweise)
    e, _ = _miss(_mit_unterseite([], 'kaputt'))
    assert e['klasse'] == 'I' and e['belege']['js_hinweise'] == ['unterseite-geladen', 'analyse-abbruch']

def test_nicht_geladene_stichproben_sind_kein_k():
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(5)]
    e = m.klassifiziere(firma, _web({'https://k.example/jobs': _liste(stellen)}))  # alle Stichproben 404
    assert e['klasse'] == 'I' and e['belege']['gruppe_stichproben'] == 0

def test_stichproben_treffen_stellen_neben_navigation_und_untermenue():
    menue = [f'https://k.example/unternehmen/{i}' for i in range(7)]
    stellen = [f'{KARRIERESEITE}/sachbearbeiter-{i}' for i in range(5)]
    aufrufe = []
    seiten = _seite(NAV + menue + stellen, **{u: _jp() for u in stellen})
    e = m.klassifiziere(dict(firma, careers_url=KARRIERESEITE), _web(seiten, aufrufe))
    assert e['klasse'] == 'D' and e['belege']['gruppe_praefix'] == '/karriere/' and e['belege']['gruppe_bestaetigt'] == 2
    assert aufrufe[1:3] == [stellen[2], stellen[3]]

def test_stichproben_aus_der_mitte_ueberspringen_initiativbewerbung():
    stellen = [f'https://k.example/jobs/analyst-{i}' for i in range(20)]
    links = ['https://k.example/jobs/initiativbewerbung', 'https://k.example/jobs/ausbildung'] + stellen
    e = m.klassifiziere(dict(firma, careers_url=KARRIERESEITE), _web(_seite(links, **{u: _jp() for u in stellen})))
    assert e['klasse'] == 'C' and e['belege']['gruppe_groesse'] == 22 and e['belege']['gruppe_bestaetigt'] == 2

@pytest.mark.parametrize('n, erwartet', [(3, [1, 2]), (4, [2, 3]), (5, [2, 3]), (22, [11, 14])])
def test_proben_sind_zwei_verschiedene(n, erwartet):
    assert m._proben(list(range(n))) == erwartet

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
    e = m.klassifiziere(firma, _web({'https://k.example/jobs': _fehler(429)}))
    assert e['klasse'] == 'J' and e['belege']['fehler'] == 'HTTP 429' and e['anfragen'] == 1
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    seiten = {'https://k.example/jobs': _liste(stellen), **{u: _fehler(429) for u in stellen}, 'https://k.example/robots.txt': _fehler(404)}
    aufrufe = []
    e = m.klassifiziere(firma, _web(seiten, aufrufe))
    assert e['klasse'] == 'I' and e['belege']['fehler'] is None and e['belege']['js_hinweise'] == ['host-abgewiesen']
    assert aufrufe == ['https://k.example/jobs', stellen[1]] and e['anfragen'] == 2  # nach der Absage kein Abruf mehr
    assert e['belege']['anfragen_grenze'] is False and m.LEERE_BELEGE['js_hinweise'] == []

def test_absage_nach_bestaetigter_stichprobe_behaelt_die_klasse():
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    aufrufe = []
    e = m.klassifiziere(firma, _web({'https://k.example/jobs': _liste(stellen), stellen[1]: _jp(), stellen[2]: _fehler(403)}, aufrufe))
    assert e['klasse'] == 'C' and e['belege']['js_hinweise'] == ['host-abgewiesen'] and len(aufrufe) == 3
    assert e['belege']['gruppe_stichproben'] == 1

def test_absage_bei_der_sitemap_beendet_die_firma_und_behaelt_belege():
    basis, stellen = 'https://k.example', [f'https://k.example/job/analyst-{i}' for i in range(3)]
    seiten = {basis + '/jobs': _liste([]), basis + '/sitemap-jobs.xml': _sitemap(stellen), stellen[0]: _fehler(403)}
    seiten[basis + '/robots.txt'] = f'Sitemap: {basis}/sitemap-jobs.xml'
    aufrufe = []
    e = m.klassifiziere(firma, _web(seiten, aufrufe))
    assert aufrufe[-1] == stellen[0] and e['klasse'] == 'H' and 'host-abgewiesen' in e['belege']['js_hinweise']
    assert e['belege']['sitemaps_gefunden'] == [basis + '/sitemap-jobs.xml'] and e['belege']['sitemap_stellen'] == 3

def test_403_auf_robots_und_sitemap_dateien_ist_nur_ein_ladefehler():
    # manche Server melden fehlende Dateien mit 403; die Suche geht dann mit der nächsten Datei weiter
    basis, stellen = 'https://k.example', [f'https://k.example/job/analyst-{i}' for i in range(3)]
    index = f'<sitemapindex><sitemap><loc>{basis}/jobs-alt.xml</loc></sitemap><sitemap><loc>{basis}/jobs-neu.xml</loc></sitemap></sitemapindex>'
    seiten = {basis + '/jobs': _liste([]), basis + '/sitemap_index.xml': index, basis + '/jobs-neu.xml': _sitemap(stellen),
              **{basis + n: _fehler(403) for n in ('/robots.txt', '/sitemap.xml', '/jobs-alt.xml')},
              **{u: _jp() for u in stellen}}
    aufrufe = []
    e = m.klassifiziere(firma, _web(seiten, aufrufe))
    assert e['klasse'] == 'A' and 'host-abgewiesen' not in e['belege']['js_hinweise'] and e['belege']['fehler'] is None
    assert basis + '/jobs-alt.xml' in aufrufe and e['belege']['sitemap_bestaetigt'] == 3

@pytest.mark.parametrize('datei', ['/robots.txt', '/stellen-karte.xml', '/sitemap-jobs.xml', '/kind.xml'])
def test_429_beendet_die_firma_auch_bei_dateien(datei):
    # robots.txt, Sitemap-Zeile daraus, Standardname, Index-Kind: „zu viele Anfragen“ gilt immer
    basis, stellen = 'https://k.example', [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    seiten = {basis + '/jobs': _liste(stellen), **{u: _jp() for u in stellen}, basis + '/robots.txt': f'Sitemap: {basis}/stellen-karte.xml',
              basis + '/sitemap.xml': f'<sitemapindex><sitemap><loc>{basis}/kind.xml</loc></sitemap></sitemapindex>', basis + datei: _fehler(429)}
    aufrufe = []
    e = m.klassifiziere(firma, _web(seiten, aufrufe))
    assert aufrufe[-1] == basis + datei and e['anfragen'] == len(aufrufe) < m.MAX_ANFRAGEN
    assert e['klasse'] == 'C' and e['belege']['js_hinweise'] == ['host-abgewiesen'] and e['belege']['fehler'] is None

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

def test_klassifiziere_grenze_waehrend_stichprobe(monkeypatch):
    # _stellenseite verschluckt AnfragenGrenze: nur das Flag des Zählers darf anfragen_grenze setzen
    monkeypatch.setattr(m, 'MAX_ANFRAGEN', 3)
    basis = 'https://k.example'
    stellen = [f'{basis}/jobs/stelle-{i}' for i in range(4)] + [f'{basis}/offer/{i}' for i in range(3)]
    seiten = {basis + '/jobs': _liste(stellen), **{u: '<html>kein JobPosting</html>' for u in stellen}}
    aufrufe = []
    e = m.klassifiziere(firma, _web(seiten, aufrufe))
    assert e['belege']['anfragen_grenze'] is True and e['anfragen'] == m.MAX_ANFRAGEN
    assert aufrufe == [basis + '/jobs', *stellen[2:4]]  # dritte Stichprobe abgewiesen, keine Sitemap-Suche
    assert e['klasse'] == 'K' and e['belege']['gruppe_stichproben'] == 2

def test_klassifiziere_kaputte_antwort_bricht_nicht_ab():
    basis, stellen = 'https://k.example', [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    seiten = {basis + '/jobs': _liste(stellen), **{u: _jp() for u in stellen}, basis + '/robots.txt': _fehler(404)}
    e = m.klassifiziere(firma, _web({**seiten, basis + '/sitemap.xml': _sitemap(['https://[kaputt', *stellen])}))
    assert e['klasse'] == 'A' and e['belege']['sitemap_stellen'] == 3  # übrige <loc> zählen weiter
    unbekannt = '<?xml version="1.0" encoding="gibtsnicht"?><urlset/>'
    e = m.klassifiziere(firma, _web({**seiten, basis + '/sitemap.xml': unbekannt}))
    assert e['klasse'] == 'C' and e['belege']['js_hinweise'] == []
    e = m.klassifiziere(firma, _web({basis + '/jobs': OSError('Name nicht auflösbar')}))
    assert e['klasse'] == 'J' and e['belege']['fehler'] == 'OSError' and e['seiten_url'] is None

def test_kaputte_adresse_wird_einzeln_uebersprungen():
    links = [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    assert m._links_gruppen([links[0], 'https://[kaputt', *links[1:]], 'https://k.example/jobs') == [('/jobs/', links)]
    feed = '<link rel="alternate" type="application/rss+xml" href="{}">'
    assert m._feed(feed.format('https://[kaputt'), 'https://k.example/') is None
    assert m._feed(feed.format('https://[kaputt') + feed.format('/jobs.rss'), 'https://k.example/') == 'https://k.example/jobs.rss'
    k = m._sitemap_kandidaten('https://k.example', 'Sitemap: https://[kaputt\nSitemap: https://k.example/s.xml')
    assert k[0] == 'https://k.example/s.xml' and len(k) == 1 + len(m.SITEMAP_NAMEN)

def test_sitemap_stellen_toter_host_probiert_standardnamen():
    basis, tot = 'https://k.example', 'https://tot.k.example/s.xml'
    aufrufe = []
    e = m._sitemap_stellen(m._sitemap_kandidaten(basis, 'Sitemap: ' + tot),
                           _web({tot: socket.gaierror('Name nicht auflösbar')}, aufrufe))
    assert aufrufe == [tot] + [basis + n for n in m.SITEMAP_NAMEN] and e['sitemap_dateien'] == 0

def test_klassifiziere_analyse_abbruch_wird_markiert(monkeypatch):
    def kaputt(*a):
        raise ValueError('Programmfehler')
    monkeypatch.setattr(m, '_js_hinweise', kaputt)
    e = m.klassifiziere(firma, _web({'https://k.example/jobs': _liste([])}))
    assert e['belege']['js_hinweise'] == ['analyse-abbruch'] and m.LEERE_BELEGE['js_hinweise'] == []
    assert e['klasse'] == 'I' and e['anfragen'] == 1 and set(e['belege']) == set(m.LEERE_BELEGE)

def test_klassifiziere_grenze_beim_robots_abruf(monkeypatch):
    # anders als in der Stichprobe erreicht die Ausnahme hier klassifiziere selbst
    monkeypatch.setattr(m, 'MAX_ANFRAGEN', 3)
    stellen = [f'https://k.example/jobs/stelle-{i}' for i in range(3)]
    e = m.klassifiziere(firma, _web({'https://k.example/jobs': _liste(stellen), **{u: _jp() for u in stellen}}))
    assert e['klasse'] == 'C' and e['belege']['anfragen_grenze'] is True and e['anfragen'] == 3

def test_firmen_auswahl_filter_und_dubletten():
    oeff = [dict(name='A', status='offen', status_grund=m.GRUND, careers_url='https://a.example/jobs'), dict(name='B', status='offen', status_grund=m.GRUND, careers_url=''), dict(name='C', status='aktiv', status_grund='', careers_url='https://c.example')]
    priv = [dict(name='D', status='offen', status_grund=m.GRUND, careers_url='https://d.example/k'), dict(name='A', status='offen', status_grund=m.GRUND, careers_url='https://a2.example')]
    assert [f['name'] for f in m.firmen_auswahl(oeff, priv, {'A', 'B', 'C'})] == ['A', 'D']

def test_firmen_laden_haengt_suchstand_an_beide_listen(monkeypatch):
    stand = {'gesperrte_hosts': ['k.example']}
    monkeypatch.setattr(m.companies, 'lade_unternehmen', lambda pfad: [dict(firma, name='A'), dict(firma, name='B')])
    monkeypatch.setattr(m.companies, 'wende_korrekturen_an', lambda firmen, pfad: firmen)
    monkeypatch.setattr(m.datenbank, 'db_firmen', lambda status: [dict(firma, name='P')])
    monkeypatch.setattr(m.datenbank, 'oeffentliche_firmennamen', lambda: {'A', 'B'})
    monkeypatch.setattr(m.datenbank, 'suchstaende', lambda: {'A': stand, 'P': stand})
    oeffentlich, privat, namen = m._firmen_laden('data/firmen_korrekturen.csv')
    assert [f['_suchstand'] for f in oeffentlich + privat] == [stand, {}, stand] and namen == {'A', 'B'}
    for f in m.firmen_auswahl(oeffentlich, privat, namen):
        aufrufe = []
        e = m.klassifiziere(f, _web({}, aufrufe))
        if f['name'] == 'B':
            assert e['belege']['fehler'] == 'HTTP 404' and len(aufrufe) == 1
        else:  # gespeicherte Hostsperre: keine echte Anfrage
            assert e['klasse'] == 'J' and e['belege']['fehler'] == 'robots' and aufrufe == []
    monkeypatch.setattr(m.datenbank, 'suchstaende', lambda: None)  # Sperren unbekannt: nicht blind abrufen
    with pytest.raises(ValueError):
        m._firmen_laden('data/firmen_korrekturen.csv')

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
    assert 'abgebrochen nach 3 von 5; Fortsetzung: --ab 3\n' in md
    assert len(json.loads((tmp_path / 'ergebnisse.json').read_text(encoding='utf-8'))) == 3

def test_main_sichert_zwischenstand(tmp_path):
    firmen = [dict(name=f'F{i:02}', status='offen', status_grund=m.GRUND, careers_url=f'https://f{i:02}.example/jobs') for i in range(30)]
    def holen(url):
        if 'f27.' in url:
            raise KeyboardInterrupt  # Lauf wird von außen beendet
        raise _fehler(404)
    ziel = tmp_path / 'neu' / 'ausgabe'
    with pytest.raises(KeyboardInterrupt):
        m.main(['messen', '--ausgabe', str(ziel)], holen=holen, firmen_laden=lambda pfad: ([], firmen, set()))
    daten = json.loads((ziel / 'ergebnisse.json').read_text(encoding='utf-8'))
    assert [d['name'] for d in daten] == [f'F{i:02}' for i in range(m.SCHREIB_ALLE)] and m.SCHREIB_ALLE == 25
    assert not (ziel / 'zusammenfassung.md').exists()

def test_main_firmenliste_nicht_ladbar(tmp_path, capsys):
    def kaputt(pfad):
        raise RuntimeError('DB weg')
    assert m.main(['messen', '--ausgabe', str(tmp_path)], firmen_laden=kaputt) == 1
    out = capsys.readouterr().out
    assert 'Firmenliste nicht ladbar (RuntimeError)' in out and 'DB weg' not in out

def test_main_ausnahme_einer_firma_bricht_den_lauf_nicht_ab(tmp_path, capsys):
    firmen = [dict(name=f'Geheim{i}', status='offen', status_grund=m.GRUND, careers_url=f'https://g{i}.example/jobs') for i in range(3)]
    def holen(url):
        if 'g1.' in url:
            raise RuntimeError('Geheim1 kaputt')
        raise _fehler(403)
    assert m.main(['messen', '--ausgabe', str(tmp_path)], holen=holen, firmen_laden=lambda pfad: ([], firmen, set())) == 0
    daten = json.loads((tmp_path / 'ergebnisse.json').read_text(encoding='utf-8'))
    assert [d['name'] for d in daten] == ['Geheim0', 'Geheim1', 'Geheim2']
    assert daten[1]['klasse'] == 'J' and daten[1]['belege']['fehler'] == 'RuntimeError' and set(daten[1]) == set(daten[0])
    ausgabe = capsys.readouterr()
    assert 'Geheim' not in ausgabe.out + ausgabe.err
