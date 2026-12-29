from pathlib import Path
from types import SimpleNamespace

import pytest

from scraper import einrichtung as e, http
from scraper.ats import sitemap
from scraper.ranglisten_holen import lies_json, schreibe_firmen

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

ROBOTS_MS = 'User-agent: *\nDisallow: /\nAllow: /careers\nAllow: /careerhub/explore/jobs\nAllow: /api/pcsx\n'


def _ms_netz(monkeypatch, robots=ROBOTS_MS, status_careers=200):
    """Fake-Netz für apply.careers.microsoft.com; liefert die Liste der abgerufenen Adressen."""
    abgerufen = []

    class A:
        headers, url = {}, ''
        def __init__(s, text, status=200): s.text, s.content, s.status_code = text, text.encode(), status
        def raise_for_status(s):
            if s.status_code >= 400:
                err = http.requests.HTTPError(str(s.status_code))
                err.response = s
                raise err
        def close(s): pass
        def json(s): return {'data': {}}

    def get(url):
        abgerufen.append(url)
        if url.endswith('/robots.txt'):
            return A(robots)
        return A('<html></html>', status_careers if url.endswith('/careers') else 200)
    monkeypatch.setattr(http, '_robots', {})
    monkeypatch.setattr(http, '_get_gepinnt', get)
    monkeypatch.setattr(http.time, 'sleep', lambda s: None)
    monkeypatch.setattr(e, 'pruefe_ziel', lambda u: None)
    return abgerufen


def _ms_firma(**zusatz):
    return dict(name='MICROSOFT', website='https://www.microsoft.com', status='offen',
                careers_url='https://apply.careers.microsoft.com/careers', **zusatz)


KORR_MS = dict(ats_typ='eightfold', ats_id='https://apply.careers.microsoft.com#microsoft.com')
PCSX = 'https://apply.careers.microsoft.com/api/pcsx/search?domain=microsoft.com&start=0'


def _ms_probe(proben):
    return lambda ats_id: proben.append(http.hole(PCSX)) or [dict(titel='Engineer', ort='Berlin', remote=False)]


@pytest.mark.parametrize('robots,erlaubt', [
    (ROBOTS_MS, True),
    (ROBOTS_MS.replace('Allow: /api/pcsx\n', ''), False),  # echt verbotener API-Pfad: Sperre bleibt, nie abgerufen
    (ROBOTS_MS.replace('Allow: /api/pcsx\n', 'Disallow: /api/\n'), False),
])
def test_quellenkorrektur_eightfold_robots(monkeypatch, robots, erlaubt):
    """Microsoft 22.12.: Die Suche rät Pfade wie `/` (verboten); dieses Urteil darf die Probe der per Quellenkorrektur
    genannten Quelle nicht sperren, ein echtes Verbot des API-Pfads aber schon."""
    abgerufen, proben = _ms_netz(monkeypatch, robots), []
    r = e.richte_ein(_ms_firma(), adapter={'eightfold': _ms_probe(proben)}, ats_korrektur=KORR_MS)
    if erlaubt:
        assert r['status_grund'] == '' and r['aktiv'] == 'ja', (r['status_grund'], abgerufen)
    else:
        assert r['status_grund'] == 'robots.txt verbietet Abruf' and r['aktiv'] == 'nein'
        assert not proben and not any('/api/pcsx' in u for u in abgerufen)


def test_quellenkorrektur_eightfold_403_bleibt_gesperrt(monkeypatch):
    """Q288: Lehnt die Karriere-Adresse ab (403) und sah die Suche zugleich ein robots-Verbot, bleibt die Absage gültig."""
    abgerufen, proben = _ms_netz(monkeypatch, status_careers=403), []
    r = e.richte_ein(_ms_firma(), adapter={'eightfold': _ms_probe(proben)}, ats_korrektur=KORR_MS)
    assert r['status_grund'].startswith(('lehnt Abruf ab (403)', 'robots.txt verbietet Abruf')) and r['aktiv'] == 'nein'
    assert not proben and not any('/api/pcsx' in u for u in abgerufen)


def test_gespeicherte_robots_sperre_bleibt_trotz_quellenkorrektur(monkeypatch):
    abgerufen, proben = _ms_netz(monkeypatch), []
    r = e.richte_ein(_ms_firma(status_grund='robots.txt verbietet Abruf'), adapter={'eightfold': _ms_probe(proben)},
                     ats_korrektur=KORR_MS)
    assert r['status_grund'] == 'robots.txt verbietet Abruf' and not proben and abgerufen == []


def test_microsoft_datenreset_synthetisch_bis_zum_adapter(monkeypatch, tmp_path):
    """Datenreset (synthetische Kopien in tmp_path, nie die lebenden Nachtdaten): zurückgesetzte Zeile ist fällig,
    gesperrt sind keine Hosts, und die Einrichtung kommt bis zum erlaubten Probeabruf /api/pcsx."""
    from datetime import date
    (tmp_path / 'companies.csv').write_text(
        'name,careers_url,ats_typ,ats_id,groesse_klasse,mitarbeitende_ca,kategorie,hauptsitz,aktiv,notiz,website,wikidata_id,quellen,status,status_grund\n'
        'MICROSOFT,https://apply.careers.microsoft.com/careers,eightfold,https://apply.careers.microsoft.com#microsoft.com,'
        '1.000+,228000,Tech & Software,Redmond,nein,,https://www.microsoft.com/,,epa-patente,offen,Karriereseite nicht gefunden\n',
        encoding='utf-8')
    (tmp_path / 'firmen_korrekturen.csv').write_text(
        'name,feld,wert,quelle\n' + ''.join(f'MICROSOFT,{k},{v},test\n' for k, v in
        dict(careers_url='https://apply.careers.microsoft.com/careers', **KORR_MS).items()), encoding='utf-8')
    (tmp_path / 'einrichtung_stand.json').write_text('{}', encoding='utf-8')
    abgerufen, proben = _ms_netz(monkeypatch), []
    roh = {f['name']: f for f in e.lade_unternehmen(tmp_path / 'companies.csv')}
    f = e.wende_korrekturen_an(list(roh.values()), tmp_path / 'firmen_korrekturen.csv')[0]
    korr = e._quellenkorrekturen(tmp_path / 'firmen_korrekturen.csv')['MICROSOFT']
    assert e.faellig(f, lies_json(tmp_path / 'einrichtung_stand.json', {}).get('MICROSOFT'), date.today(), 'neu')
    assert not e.sperrhosts(roh['MICROSOFT'])
    r = e.richte_ein(f, adapter={'eightfold': _ms_probe(proben)}, ats_korrektur={k: korr[k] for k in KORR_MS})
    assert proben and r['status_grund'] == '' and r['aktiv'] == 'ja'


def test_links_ueberstehen_marken_von_word_und_altem_internet_explorer():
    link = '<a href="https://a.example/jobs">Jobs</a>'
    for marke in ('<![ endif]-->', '<![abc]>', '<![CDATA[ x ]]>', '<!--[if lt IE 9]><script src="x"></script><![endif]-->'):
        assert e._Links(marke + link, 'https://a.example').links == ['https://a.example/jobs'], marke
    e._Links('<!<![<' + link, 'https://a.example')  # verschluckt den Link wie ein Browser, darf aber nicht abbrechen
