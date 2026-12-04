"""Erfundene Firmen/Adressen, ausschließlich künstliche HTTP-Antworten."""
from datetime import date
import json
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from scraper import http, standorte as s


def antwort(daten, url='https://suche.example.invalid/search', status=200):
    r = requests.Response()
    r.status_code, r.url, r.encoding = status, url, 'utf-8'
    r._content = (daten if isinstance(daten, str) else json.dumps(daten)).encode()
    r._content_consumed = True
    return r


def treffer(name='Beispiel GmbH', stadt='München', **kw):
    return {'name': name, 'class': 'office', 'lat': '48.14', 'lon': '11.56',
            'address': {'road': 'Musterweg', 'house_number': '19', 'postcode': '80000', 'city': stadt}, **kw}


class Zeit:
    def __init__(self):
        self.jetzt, self.pausen = 100.0, []

    def uhr(self):
        return self.jetzt

    def schlaf(self, sek):
        self.pausen.append(sek)
        self.jetzt += sek


def abruf(tmp_path, hole):
    zeit = Zeit()
    return s.Abruf(hole=hole, cache=tmp_path / 'cache.sqlite', basis='https://suche.example.invalid',
                   uhr=zeit.uhr, schlaf=zeit.schlaf), zeit


def test_anzeige_struktur_und_standortname():
    assert s.adresse_aus_anzeige({'jobLocation': {'address': {
        'streetAddress': 'Musterweg 19', 'postalCode': '80000', 'addressLocality': 'München'}}}) == 'Musterweg 19, 80000 München'
    assert s.adresse_aus_anzeige({'ort': 'Munich – Arnulfstraße 19'}) == 'Arnulfstraße 19'
    assert s.adresse_aus_anzeige({'ort': 'München'}) is None


def test_osm_firmenname_und_stadt(tmp_path):
    hole, _ = abruf(tmp_path, lambda url: antwort([treffer()], url))
    z = s.suche_osm('Beispiel', 'München', hole)
    assert z and (z.quelle, z.adresse, z.lat, z.lon) == ('osm', 'Musterweg 19, 80000 München', 48.14, 11.56)


@pytest.mark.parametrize('daten', [
    [treffer(name='Beispielbau AG')], [treffer(stadt='Berlin')], [treffer(lat='nan')],
    [treffer(lon='181')], [treffer(address={'city': 'München'})], [treffer(**{'class': 'place'})],
    [treffer(), treffer(lat='48.15', address={'road': 'Andererweg', 'house_number': '2', 'city': 'München'})],
    [treffer(name=None)], [treffer(name=99)], [treffer(name={})],
    [{k: v for k, v in treffer().items() if k != 'name'}],
    [treffer(address={'road': 'Musterweg', 'house_number': '19', 'city': 'München', 'country_code': 'at'})],
])
def test_osm_unsichere_treffer_weg(daten, tmp_path):
    hole, _ = abruf(tmp_path, lambda url: antwort(daten, url))
    assert s.suche_osm('Beispiel', 'München', hole) is None


def test_anzeige_vorrang_und_geokodierung(tmp_path):
    urls = []
    def transport(url):
        urls.append(url)
        return antwort([treffer()], url)
    hole, _ = abruf(tmp_path, transport)
    z = s.finde_buero('Beispiel', 'München', {'jobLocation': {'address': {
        'streetAddress': 'Musterweg 19', 'postalCode': '80000', 'addressLocality': 'München'}}},
        'https://firma.example.invalid/jobs', hole)
    assert z and z.quelle == 'anzeige' and len(urls) == 1
    assert 'Musterweg 19' in parse_qs(urlsplit(urls[0]).query)['q'][0]


def test_impressum_gleicher_ort_und_robots(tmp_path):
    urls = []
    def transport(url):
        urls.append(url)
        if urlsplit(url).hostname == 'firma.example.invalid':
            return antwort('<h1>Beispiel GmbH</h1><p>Musterweg 19</p><p>80000 München</p>', url)
        return antwort([treffer()], url)
    hole, _ = abruf(tmp_path, transport)
    assert s.suche_impressum('https://firma.example.invalid/jobs', 'München', hole).quelle == 'impressum'
    assert urls[0] == 'https://firma.example.invalid/impressum'
    assert s.suche_impressum('https://firma.example.invalid/jobs', 'Berlin', hole) is None
    def verboten(url):
        raise http.VerbotenDurchRobots('synthetisch')
    assert s.suche_impressum('https://firma.example.invalid/jobs', 'München', verboten) is None


def test_impressum_fremder_link_nicht_abgerufen(tmp_path):
    urls = []
    def transport(url):
        urls.append(url)
        return antwort('<a href="https://fremd.example.invalid/impressum">Impressum</a>', url)
    hole, _ = abruf(tmp_path, transport)
    assert s.suche_impressum('https://firma.example.invalid/jobs', 'München', hole) is None
    assert all(urlsplit(url).hostname == 'firma.example.invalid' for url in urls)


def test_wikidata_nur_belegter_buerostandort(tmp_path):
    row = {'firma': {'value': 'http://www.wikidata.org/entity/Q900000001'}, 'name': {'value': 'Beispiel GmbH'},
           'stadt': {'value': 'München'}, 'adresse': {'value': 'Musterweg 19, 80000 München'},
           'gebaeude_adresse': {'value': 'Musterweg 19, 80000 München'},
           'koord': {'value': 'Point(11.56 48.14)'}, 'gebaeude': {'value': 'http://www.wikidata.org/entity/Q900000002'}}
    def transport(url):
        return antwort({'results': {'bindings': [row]}}, url)
    hole, _ = abruf(tmp_path, transport)
    z = s.suche_wikidata('Beispiel', 'München', hole)
    assert z and z.quelle == 'wikidata' and (z.lat, z.lon) == (48.14, 11.56)
    row['stadt']['value'] = 'Berlin'
    assert s.suche_wikidata('Beispiel', 'München', hole) is None
    row['stadt']['value'] = 'München'
    del row['adresse']
    assert s.suche_wikidata('Beispiel', 'München', hole) is None


def test_dauerhafter_cache_auch_leere_antwort_und_15s(tmp_path):
    urls = []
    def transport(url):
        urls.append(url)
        return antwort([], url)
    hole, zeit = abruf(tmp_path, transport)
    s.suche_osm('Beispiel', 'München', hole)
    s.suche_osm('Beispiel', 'München', hole)
    s.suche_osm('Andere', 'München', hole)
    assert len(urls) == 2 and zeit.pausen == [15.0]
    neu = s.Abruf(hole=lambda _: pytest.fail('Cache fehlt'), cache=tmp_path / 'cache.sqlite',
                  basis='https://suche.example.invalid', uhr=zeit.uhr, schlaf=zeit.schlaf)
    assert s.suche_osm('Beispiel', 'München', neu) is None


def test_transienter_fehler_keine_negative_dauersperre(tmp_path):
    count = []
    def transport(url):
        count.append(url)
        if len(count) == 1:
            raise requests.Timeout('synthetisch')
        return antwort([treffer()], url)
    hole, zeit = abruf(tmp_path, transport)
    assert s.suche_osm('Beispiel', 'München', hole) is None
    assert s.suche_osm('Beispiel', 'München', hole)
    assert zeit.pausen == [15.0]


def test_haus_http_robots_und_suche_werden_getrennt_getaktet(tmp_path, monkeypatch):
    zeit, aufrufe = Zeit(), []
    def get(basis, url):
        aufrufe.append((url, zeit.uhr()))
        return antwort('User-agent: *\nAllow: /' if url.endswith('/robots.txt') else [], url)
    monkeypatch.setattr(http, '_robots', {})
    monkeypatch.setattr(http, '_get', get)
    hole = s.Abruf(cache=tmp_path / 'cache.sqlite', basis='https://suche.example.invalid', uhr=zeit.uhr, schlaf=zeit.schlaf)
    s.suche_osm('Beispiel', 'München', hole)
    s.suche_osm('Andere', 'München', hole)
    assert [t for _, t in aufrufe] == [100, 115, 130]


def test_403_stoppt_weitere_hostabrufe(tmp_path):
    urls = []
    def transport(url):
        urls.append(url)
        return antwort({}, url, status=403)
    hole, _ = abruf(tmp_path, transport)
    assert s.suche_osm('Beispiel', 'München', hole) is None
    assert s.suche_osm('Andere', 'München', hole) is None
    assert len(urls) == 1
    urls.clear()
    assert s.suche_impressum('https://firma.example.invalid/jobs', 'München', hole) is None
    assert len(urls) == 1


def test_finde_buero_uebernimmt_keine_andere_impressumsfirma(tmp_path):
    def transport(url):
        if urlsplit(url).hostname == 'suche.example.invalid':
            return antwort([], url)
        if urlsplit(url).hostname == 'firma.example.invalid':
            return antwort('<h1>Beispielbau GmbH</h1><p>Musterweg 19</p><p>80000 München</p>', url)
        return antwort({'results': {'bindings': []}}, url)
    hole, _ = abruf(tmp_path, transport)
    assert s.finde_buero('Beispiel', 'München', {}, 'https://firma.example.invalid/jobs', hole) is None


def test_robots_nicht_erreichbar_bleibt_unbekannt(tmp_path):
    def transport(url):
        raise http.RobotsNichtErreichbar('synthetisch', 503)
    hole, _ = abruf(tmp_path, transport)
    assert s.finde_buero('Beispiel', 'München', {'ort': 'Munich – Musterweg 19'},
                        'https://firma.example.invalid/jobs', hole) is None


def test_fremde_stadt_im_anzeigentext_keine_geokodierung_als_jobort(tmp_path):
    queries = []
    def transport(url):
        if urlsplit(url).hostname == 'suche.example.invalid':
            queries.append(parse_qs(urlsplit(url).query)['q'][0])
            return antwort([treffer()] if 'Musterweg' in queries[-1] else [], url)
        if urlsplit(url).hostname == 'firma.example.invalid':
            return antwort('', url)
        return antwort({'results': {'bindings': []}}, url)
    hole, _ = abruf(tmp_path, transport)
    assert s.finde_buero('Beispiel', 'München', {'ort': 'München', 'staedte': ['München', 'Berlin'],
        'text': 'Musterweg 19, 80000 Berlin'}, 'https://firma.example.invalid/jobs', hole) is None
    assert not any('Musterweg' in q for q in queries)


def test_personaladresse_aus_text_ist_auch_in_selber_stadt_kein_arbeitsort(tmp_path):
    queries = []
    def transport(url):
        if urlsplit(url).hostname == 'suche.example.invalid':
            queries.append(parse_qs(urlsplit(url).query)['q'][0])
            return antwort([treffer()] if 'Musterweg' in queries[-1] else [], url)
        if urlsplit(url).hostname == 'firma.example.invalid':
            return antwort('', url)
        return antwort({'results': {'bindings': []}}, url)
    hole, _ = abruf(tmp_path, transport)
    job = {'ort': 'München', 'staedte': ['München'],
           'text': 'Arbeitsort München. Bewerbung bitte an die Personalabteilung, Musterweg 19, 80000 München.'}
    assert s.adresse_aus_anzeige(job) is None
    assert s.finde_buero('Beispiel', 'München', job, 'https://firma.example.invalid/jobs', hole) is None
    assert not any('Musterweg' in q for q in queries)


def test_sqlite_datei_nach_treffer_cachehit_und_fehler_sofort_frei(tmp_path):
    hole, _ = abruf(tmp_path, lambda url: antwort([], url))
    assert s.suche_osm('Beispiel', 'München', hole) is None
    assert s.suche_osm('Beispiel', 'München', hole) is None
    hole.cache.rename(tmp_path / 'alt.sqlite')
    (tmp_path / 'alt.sqlite').unlink()
    hole.hole = lambda _: (_ for _ in ()).throw(requests.Timeout('synthetisch'))
    assert s.suche_osm('Beispiel', 'München', hole) is None
    hole.cache.unlink()


def test_leere_nominatim_antwort_nach_90_tagen_erneut(tmp_path):
    calls = []
    def transport(url):
        calls.append(url)
        return antwort([] if len(calls) == 1 else [treffer()], url)
    hole, zeit = abruf(tmp_path, transport)
    assert s.suche_osm('Beispiel', 'München', hole) is None
    zeit.jetzt += 90 * 86400 - 1
    assert s.suche_osm('Beispiel', 'München', hole) is None
    assert len(calls) == 1
    zeit.jetzt += 1
    assert s.suche_osm('Beispiel', 'München', hole)
    assert len(calls) == 2
    zeit.jetzt += 365 * 86400
    assert s.suche_osm('Beispiel', 'München', hole)
    assert len(calls) == 2


@pytest.mark.parametrize('umgekehrt', [False, True])
def test_stadtalias_doppelter_suchstand_nimmt_juengstes_datum(umgekehrt):
    class DB:
        def standort_kandidaten(self):
            return [{'firma': 'Beispiel', 'stadt': 'München', 'lat': 48.14, 'lon': 11.56}]
        def standorte(self):
            return []
        def standort_suchen(self):
            z = [{'firma': 'Beispiel', 'stadt': 'Munich', 'versucht_am': '2026-12-01'},
                 {'firma': 'Beispiel', 'stadt': 'München', 'versucht_am': '2026-09-01'}]
            return z[::-1] if umgekehrt else z
    assert s.faellige_suchen(DB(), [(48.14, 11.56)], date(2026, 12, 4)) == []


def test_strasse_im_ortsfeld_mit_passender_stadt_wird_geokodiert(tmp_path):
    hole, _ = abruf(tmp_path, lambda url: antwort([treffer()], url))
    z = s.finde_buero('Beispiel', 'München', {'ort': 'Munich – Musterweg 19'},
        'https://firma.example.invalid/jobs', hole)
    assert z and z.quelle == 'anzeige'


def test_fremde_gebaeude_koordinate_nicht_uebernommen(tmp_path):
    row = {'firma': {'value': 'http://www.wikidata.org/entity/Q900000001'}, 'name': {'value': 'Beispiel GmbH'},
        'stadt': {'value': 'München'}, 'adresse': {'value': 'Musterweg 19, 80000 München'},
        'koord': {'value': 'Point(0 0)'}, 'gebaeude': {'value': 'http://www.wikidata.org/entity/Q900000002'},
        'gebaeude_adresse': {'value': 'Andererweg 1, 80000 München'}}
    def transport(url):
        return antwort([treffer()] if urlsplit(url).hostname == 'suche.example.invalid' else {'results': {'bindings': [row]}}, url)
    hole, _ = abruf(tmp_path, transport)
    z = s.suche_wikidata('Beispiel', 'München', hole)
    assert z and (z.lat, z.lon) == (48.14, 11.56)


def test_nominatim_redirect_wird_vor_naechstem_abruf_verworfen(tmp_path, monkeypatch):
    zeit, urls = Zeit(), []
    def get(basis, url):
        urls.append(url)
        if url.endswith('/robots.txt'):
            return antwort('User-agent: *\nAllow: /', url)
        r = antwort({}, url, status=302)
        r.headers['Location'] = 'https://fremd.example.invalid/search'
        return r
    monkeypatch.setattr(http, '_robots', {})
    monkeypatch.setattr(http, '_get', get)
    hole = s.Abruf(cache=tmp_path / 'cache.sqlite', basis='https://suche.example.invalid', uhr=zeit.uhr, schlaf=zeit.schlaf)
    assert s.suche_osm('Beispiel', 'München', hole) is None
    assert len(urls) == 2 and all(urlsplit(url).hostname == 'suche.example.invalid' for url in urls)


def test_faellige_suchen_region_90_tage_und_existierendes_buero():
    class DB:
        def standort_kandidaten(self):
            return [{'firma': f, 'stadt': 'München', 'lat': lat, 'lon': 11.56}
                    for f, lat in [('Neu', 48.14), ('Kuerzlich', 48.14), ('Alt', 48.14), ('Bekannt', 48.14), ('Fern', 53.0)]]
        def standorte(self):
            return [{'firma': 'Bekannt', 'stadt': 'München'}]
        def standort_suchen(self):
            return [{'firma': 'Kuerzlich', 'stadt': 'München', 'versucht_am': '2026-12-01'},
                    {'firma': 'Alt', 'stadt': 'München', 'versucht_am': '2026-09-05'}]
    assert s.faellige_suchen(DB(), [(48.14, 11.56)], date(2026, 12, 4)) == [('Neu', 'München'), ('Alt', 'München')]
