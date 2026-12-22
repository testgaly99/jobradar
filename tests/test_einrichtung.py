from pathlib import Path
from types import SimpleNamespace

import pytest

from scraper import einrichtung as e, http
from scraper.ats import sitemap
from scraper.ranglisten_holen import schreibe_firmen

FIX = Path(__file__).parent / 'fixtures/quellen'


@pytest.fixture(autouse=True)
def ohne_live_db(monkeypatch):
    from scraper import db
    monkeypatch.setattr(db,'herkunft_da',lambda:False)


def seite(name):
    return SimpleNamespace(text=(FIX / name).read_text(encoding='utf-8'))


def firma():
    return dict(name='Beispiel', website='https://beispiel.example', status='offen', quellen=['dax'])


def test_suche_und_probe_auch_fuer_oeffentliche_firmen_ip_gepinnt():
    gesehen = []
    def holen(*a, **kw):
        gesehen.append(http._ipbindung.get() and bool(http._zielpruefungen.get()))
        return seite('karriere_ein_portal.html')
    def probe(*a, **kw):
        gesehen.append(http._ipbindung.get() and bool(http._zielpruefungen.get()))
        return [dict(titel='Engineer', ort='München', remote=False)]
    r = e.richte_ein(firma(), holen=holen, adapter={'greenhouse': probe})
    assert r['aktiv'] == 'ja' and gesehen and all(gesehen)
    assert not http._ipbindung.get()


@pytest.mark.parametrize('ort,status', [('München', 'aktiv'), ('New York, USA', 'keine_stellen_de')])
def test_ein_portal_und_probe(ort, status):
    result = e.richte_ein(firma(), holen=lambda _: seite('karriere_ein_portal.html'),
                         adapter={'greenhouse': lambda _: [dict(titel='Engineer', ort=ort, remote=False)]})
    assert result['status'] == status and result['ats_id'] == 'beispielag'
    assert result['aktiv'] == ('ja' if status == 'aktiv' else 'nein')


def test_mehrere_portale_keine_automatische_wahl():
    result = e.richte_ein(firma(), holen=lambda _: seite('karriere_zwei_portale.html'), adapter={})
    assert result['status'] == 'offen' and 'mehrere Portale' in result['status_grund']
    assert len(e.portal_links(seite('karriere_ein_portal.html').text, firma()['website'])) == 1


def test_ohne_portal_und_robots():
    r = e.richte_ein(firma(), holen=lambda _: seite('karriere_kein_portal.html'), adapter={})
    assert r['status'] == 'offen' and 'nicht gefunden' in r['status_grund']
    def verboten(_):
        raise http.VerbotenDurchRobots('nicht protokollieren')
    r = e.richte_ein(firma(), holen=verboten)
    assert r['status_grund'] == 'robots.txt verbietet Abruf'


def test_budget_und_fortsetzen(tmp_path, monkeypatch):
    schreibe_firmen(tmp_path / 'companies.csv', [firma()])
    calls = []
    def richten(f):
        calls.append(f['name'])
        return dict(f, status='offen', status_grund='Karriereseite nicht gefunden', aktiv='nein')
    monkeypatch.setattr(e, 'richte_ein', richten)
    e.lauf(tmp_path, budget_s=0)
    assert not calls and not (tmp_path / 'einrichtung_stand.json').exists()
    e.lauf(tmp_path)
    e.lauf(tmp_path)
    assert calls == ['Beispiel']
    assert 'Karriereseite nicht gefunden' in (tmp_path / 'karriereseite_nicht_gefunden.md').read_text(encoding='utf-8')


@pytest.mark.parametrize('url,art', [('https://firma.wd3.myworkdayjobs.com/de', 'workday'),
                                   ('https://career5.successfactors.eu/jobs', 'successfactors'),
                                   ('https://jobs.sap.com', 'successfactors'),
                                   ('https://evilworkday.example', None),
                                   ('https://lever.co.evil.example', None)])
def test_portal_art_mit_hostgrenzen(url, art):
    assert e.portal_art(url) == art


def test_portal_statistik():
    firmen = [dict(name='A', status='portal_nicht_unterstuetzt', careers_url='https://firma.myworkdayjobs.com'),
              dict(name='B', status='portal_nicht_unterstuetzt', careers_url='https://jobs.sap.com'),
              dict(name='C', status='portal_nicht_unterstuetzt', careers_url='https://example.org')]
    assert {a: v['anzahl'] for a, v in e.portal_statistik(firmen, {}).items()} == {'workday': 1, 'successfactors': 1, 'sonstige': 1}


def test_workday_rechtlich_ausgesetzt_q708():
    # Q708: Workday-Bedingungen verbieten Robots → auch der frühere Sitemap-Weg (Q76) ruft nichts mehr ab
    calls = []
    f = dict(firma(), website='https://firma.myworkdayjobs.com/de')
    def holen(url):
        calls.append(url)
        return SimpleNamespace(text='User-agent: *\nAllow: /\nSitemap: https://firma.myworkdayjobs.com/sitemap.xml\n')
    r = e.richte_ein(f, holen=holen, adapter={'sitemap': lambda _: [dict(titel='Engineer', ort='Berlin', remote=False)]})
    assert r['status'] == 'portal_nicht_unterstuetzt' and r['status_grund'] == 'workday' and 'ats_typ' not in r
    assert calls == []


def test_successfactors_weiter_nur_sitemap_aus_robots():
    f = dict(firma(), website='https://firma.successfactors.eu/de')
    holen = lambda url: SimpleNamespace(text='User-agent: *\nAllow: /\nSitemap: https://firma.successfactors.eu/sitemap.xml\n')
    r = e.richte_ein(f, holen=holen, adapter={'sitemap': lambda _: [dict(titel='Engineer', ort='Berlin', remote=False)]})
    assert r['status'] == 'aktiv' and r['ats_id'].endswith('sitemap.xml#/job/')


def test_workday_ort_vorfilter():
    assert sitemap.ort_aus_url('https://x/job/Vietnam-Hanoi/Engineer') == 'Vietnam Hanoi'
    assert sitemap._vorgefiltert('https://x/job/Vietnam-Hanoi/Engineer')
    assert not sitemap._vorgefiltert('https://x/job/Germany-Munich/Engineer')
    assert not sitemap._vorgefiltert('https://x/job/US-WA-Remote/Engineer')
    assert sitemap.ort_aus_url('https://x/offer/123') is None


def test_unterstuetztes_und_fremdes_portal_keine_automatische_wahl():
    html = '<a href="https://boards.greenhouse.io/beispiel">Jobs</a><a href="https://jobs.lever.co/andere">Weitere Jobs</a>'
    r = e.richte_ein(firma(), holen=lambda _: SimpleNamespace(text=html),
                    adapter={'greenhouse': lambda _: [dict(titel='Engineer', ort='Berlin', remote=False)]})
    assert r['status'] == 'offen' and 'mehrere Portale' in r['status_grund']


def test_firmeneigener_karrierehost_mit_sitemap():
    f = dict(firma(), website='https://karriere.beispiel.example')
    def holen(url):
        if url.endswith('/robots.txt'):
            return SimpleNamespace(text='User-agent: *\nAllow: /\nSitemap: https://karriere.beispiel.example/sitemap.xml\n')
        return SimpleNamespace(text='<a href="/job/Germany-Berlin/Engineer">Engineer</a>')
    r = e.richte_ein(f, holen=holen, adapter={'sitemap': lambda _: [dict(titel='Engineer', ort='Berlin', remote=False)]})
    assert r['status'] == 'aktiv' and r['ats_typ'] == 'sitemap'


def test_robots_einmal_je_seite_und_404_ist_kein_fehlschlag():
    import requests
    calls = []
    f = dict(firma(), website='https://karriere.beispiel.example')
    def holen(url):
        calls.append(url)
        if url.endswith('/robots.txt'):
            raise requests.HTTPError('404', response=SimpleNamespace(status_code=404))
        return SimpleNamespace(text=''.join(f'<a href="/job/Germany-Berlin/Stelle-{i}">x</a>' for i in range(20)))
    r = e.richte_ein(f, holen=holen, adapter={})
    assert not r['status_grund'].startswith('Probe fehlgeschlagen')
    robots = [u for u in calls if u.endswith('/robots.txt')]
    assert robots and len(robots) == len(set(robots))  # je Host höchstens einmal (auch über Unteradressen)


@pytest.mark.parametrize('website', ['https://www.linkedin.com/company/beispiel', 'https://de.indeed.com/cmp/beispiel'])
def test_jobportal_als_website_wird_nie_abgerufen(website):
    def holen(url):
        raise AssertionError('Jobportal abgerufen: ' + url)
    r = e.richte_ein(dict(firma(), website=website), holen=holen, adapter={})
    assert r['status'] == 'offen' and 'Jobportal' in r['status_grund']


def test_probe_mit_echtem_sitemap_adapter_404_und_gueltige_stelle(monkeypatch):
    # Q501: die Probe ruft den Sitemap-Adapter ohne verworfen auf; eine 404-Seite darf dort keinen Marker ohne Titel erzeugen
    import json
    import requests
    karte = 'https://firma.successfactors.eu/sitemap.xml'
    gut, weg = (f'https://firma.successfactors.eu/de/job/Berlin/Data-Engineer_{i}' for i in (1, 2))
    jp = {'@type': 'JobPosting', 'title': 'Data Engineer', 'jobLocation': {'address': {'addressLocality': 'Berlin'}}}
    inhalte = {karte: '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                      f'<url><loc>{gut}</loc></url><url><loc>{weg}</loc></url></urlset>',
               gut: f'<html><script type="application/ld+json">{json.dumps(jp)}</script></html>'}

    def hole(url):
        if url not in inhalte:
            antwort = requests.Response()
            antwort.status_code = 404
            raise requests.HTTPError('404', response=antwort)
        return SimpleNamespace(content=inhalte[url].encode(), text=inhalte[url],
                               headers={'content-type': 'text/html; charset=utf-8'})
    monkeypatch.setattr(http, 'hole', hole)
    f = dict(firma(), website='https://firma.successfactors.eu/de')
    r = e.richte_ein(f, holen=lambda _: SimpleNamespace(text=f'User-agent: *\nAllow: /\nSitemap: {karte}\n'))
    assert r['ats_typ'] == 'sitemap' and r['status'] == 'aktiv', r.get('status_grund')


def test_quellenkorrektur_eightfold_robots_allow_pfade(monkeypatch):
    """Microsoft 22.12.: robots.txt `Disallow: /` + `Allow: /careers` + `/api/pcsx`. Die Suche rät Pfade wie `/` und `/jobs`
    (verboten); die Quellenkorrektur nennt die Quelle aber schon. Dieses Urteil darf die Probe nicht sperren."""
    ROBOTS = 'User-agent: *\nDisallow: /\nAllow: /careers\nAllow: /careerhub/explore/jobs\nAllow: /api/pcsx\n'
    abgerufen = []

    class A:
        status_code, headers, url = 200, {}, ''
        def __init__(s, text): s.text, s.content = text, text.encode()
        def raise_for_status(s): pass
        def close(s): pass
        def json(s): return {'data': {'count': 0, 'positions': []}}

    def get(url):
        abgerufen.append(url)
        return A(ROBOTS if url.endswith('/robots.txt') else '<html></html>')
    http._robots.clear()
    monkeypatch.setattr(http, '_get_gepinnt', get)
    monkeypatch.setattr(http.time, 'sleep', lambda s: None)
    monkeypatch.setattr(e, 'pruefe_ziel', lambda u: None)
    f = dict(name='MICROSOFT', website='https://www.microsoft.com', status='offen',
             careers_url='https://apply.careers.microsoft.com/careers')
    korr = dict(ats_typ='eightfold', ats_id='https://apply.careers.microsoft.com#microsoft.com')
    probe = lambda ats_id: http.hole('https://apply.careers.microsoft.com/api/pcsx/search?domain=microsoft.com&start=0') and [
        dict(titel='Engineer', ort='Berlin', remote=False)]
    r = e.richte_ein(f, adapter={'eightfold': probe}, ats_korrektur=korr)
    assert r['status_grund'] == '' and r['aktiv'] == 'ja', (r['status_grund'], abgerufen)


def test_microsoft_daten_zurueckgesetzt_naechste_nacht_prueft_bis_zum_adapter(monkeypatch):
    """Echte Daten (companies.csv, einrichtung_stand.json, firmen_korrekturen.csv): beide Microsoft-Zeilen sind fällig und
    kommen in der Einrichtung bis zum erlaubten Probeabruf /api/pcsx, ohne „Gespeicherte Hostsperre“."""
    from datetime import date
    from scraper.ranglisten_holen import lies_json
    d = Path(__file__).parent.parent / 'data'
    ROBOTS = 'User-agent: *\nDisallow: /\nAllow: /careers\nAllow: /careerhub/explore/jobs\nAllow: /api/pcsx\n'
    abgerufen = []

    class A:
        status_code, headers, url = 200, {}, ''
        def __init__(s, text): s.text, s.content = text, text.encode()
        def raise_for_status(s): pass
        def close(s): pass
        def json(s): return {'data': {}}

    def get(url):
        abgerufen.append(url)
        return A(ROBOTS if url.endswith('/robots.txt') else '<html></html>')
    monkeypatch.setattr(http, '_get_gepinnt', get)
    monkeypatch.setattr(http.time, 'sleep', lambda s: None)
    monkeypatch.setattr(e, 'pruefe_ziel', lambda u: None)
    roh = {f['name']: f for f in e.lade_unternehmen(d / 'companies.csv')}
    firmen = {f['name']: f for f in e.wende_korrekturen_an(list(roh.values()), d / 'firmen_korrekturen.csv')}
    korr = e._quellenkorrekturen(d / 'firmen_korrekturen.csv')
    stand = lies_json(d / 'einrichtung_stand.json', {})
    for name in ('MICROSOFT', 'MICROSOFT CORPORATION'):
        f = firmen[name]
        assert e.faellig(f, stand.get(name), date.today(), 'neu') and name not in stand
        assert not (e.sperrhosts(roh[name]) & {'apply.careers.microsoft.com', 'microsoft.com'})
        http._robots.clear()
        proben = []
        adapter = {'eightfold': lambda i: proben.append(http.hole('https://apply.careers.microsoft.com/api/pcsx/search?domain=microsoft.com&start=0')) or [
            dict(titel='Engineer', ort='Berlin', remote=False)]}
        r = e.richte_ein(f, adapter=adapter, ats_korrektur={k: korr[name][k] for k in ('ats_typ', 'ats_id') if k in korr[name]})
        assert proben and r['status_grund'] == '' and r['aktiv'] == 'ja', (name, r['status_grund'])
