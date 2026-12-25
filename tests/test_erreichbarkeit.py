"""Messlauf Erreichbarkeit (Plan docs/superpowers/plans/2026-12-25-erreichbarkeit-teil1-messlauf.md), nur gespeicherte Antworten."""
import json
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
