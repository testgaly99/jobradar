import pytest
import json
from types import SimpleNamespace

from scraper import ranglisten_holen as rh
from scraper.quellen import kandidat


@pytest.fixture(autouse=True)
def ohne_website_abgleich(monkeypatch):
    # Der Website-Schritt (Plan 2026-11-24) hat eigene Tests in test_websites.py; hier nie Netz, nie Wartezeit
    from scraper.quellen import websites
    monkeypatch.setattr(websites, 'websites_zu_namen', lambda namen, *a, **k: {})


def test_monatssperre_und_keine_rohdaten(tmp_path, monkeypatch):
    k = kandidat('A', 'dax'); k.update(wikidata_id='Q1', website='https://example.org')
    monkeypatch.setattr(rh, 'QUELLEN', {'dax': ('https://example.org/dax', lambda _: [k])})
    calls = []
    def holen(url):
        calls.append(url)
        return SimpleNamespace(content=b'ROHDATEN NICHT SPEICHERN')
    assert rh.lauf('2026-11-20', tmp_path, holen)['geholt'] == ['dax']
    assert rh.lauf('2026-11-21', tmp_path, holen)['geholt'] == []
    assert len(calls) == 1
    assert not any(b'ROHDATEN NICHT SPEICHERN' in p.read_bytes() for p in tmp_path.rglob('*') if p.is_file())
    assert json.loads((tmp_path / 'ranglisten/dax.json').read_text())['firmen'][0]['unternehmen'] == 'A'


def test_kaputte_quelle_erhaelt_alte_ausgabe(tmp_path, monkeypatch):
    k = kandidat('A', 'dax'); k['website'] = 'https://example.org'
    monkeypatch.setattr(rh, 'QUELLEN', {'dax': ('https://example.org/dax', lambda _: [k]),
                                     'mdax': ('https://example.org/mdax', lambda _: [dict(k, liste_id='mdax')])})
    rh.lauf('2026-10-20', tmp_path, lambda _: SimpleNamespace(content=b''))
    vorher = (tmp_path / 'ranglisten/dax.json').read_bytes()
    def hole(url):
        if url.endswith('/dax'):
            raise ValueError('Quelle kaputt')
        return SimpleNamespace(content=b'')
    bericht = rh.lauf('2026-11-20', tmp_path, hole)
    assert bericht['fehler'] and bericht['geholt'] == ['mdax']
    assert (tmp_path / 'ranglisten/dax.json').read_bytes() == vorher
    assert 'dax' in (tmp_path / 'companies.csv').read_text(encoding='utf-8')


def test_abgelaufene_quelle_haelt_firma_nicht_aktiv(tmp_path, monkeypatch):
    k = kandidat('A', 'dax'); k['website'] = 'https://example.org'
    monkeypatch.setattr(rh, 'QUELLEN', {'dax': ('https://example.org/dax', lambda _: [k])})
    rh.lauf('2025-01-01', tmp_path, lambda _: SimpleNamespace(content=b''))
    def kaputt(_):
        raise ValueError('kaputt')
    rh.lauf('2026-11-20', tmp_path, kaputt)
    assert not (tmp_path / 'ranglisten/dax.json').exists()
    from scraper.companies import lade_unternehmen
    assert lade_unternehmen(tmp_path / 'companies.csv')[0]['quellen'] == []


def test_epa_raenge_nie_in_oeffentlichen_dateien(tmp_path, monkeypatch):
    # Design: EPA-Ränge nur für den Admin, bis die Lizenz geklärt ist; data/ranglisten/ liegt im öffentlichen Repo
    k = kandidat('A', 'epa-patente'); k.update(rang=1, website='https://example.org')
    monkeypatch.setattr(rh, 'QUELLEN', {'epa-patente': ('https://example.org/epa', lambda _: [k])})
    rh.lauf('2026-11-20', tmp_path, lambda _: SimpleNamespace(content=b''))
    a = json.loads((tmp_path / 'ranglisten/epa-patente.json').read_text())
    assert [f['rang'] for f in a['firmen']] == [None] and a['firmen'][0]['unternehmen'] == 'A'


def _http_fehler(status, retry_after=None):
    import requests
    antwort = requests.Response()
    antwort.status_code = status
    if retry_after is not None:
        antwort.headers['Retry-After'] = str(retry_after)
    return requests.HTTPError(f'HTTP {status}', response=antwort)


def _zeile(q, name):
    return {'firma': {'value': 'http://www.wikidata.org/entity/' + q}, 'namen': {'value': name},
            'land': {'value': 'http://www.wikidata.org/entity/Q183'}, 'website': {'value': 'https://' + q.lower() + '.example'}}


def test_abgleich_in_sammelabfragen_zu_zehn(monkeypatch):
    abfragen, bericht = [], []
    def suche(namen, holen):
        abfragen.append(list(namen))
        return {'results': {'bindings': [_zeile(f'Q{n[1:]}', n) for n in namen]}}
    monkeypatch.setattr(rh.wikidata, 'suche_namen', suche)
    kandidaten = [{'name': f'F{i}', 'land': 'DE'} for i in range(25)] + [{'name': 'Schon da', 'wikidata_id': 'Q9'}]
    rh._anreichern(kandidaten, None, bericht, warte=lambda s: None)
    assert [len(a) for a in abfragen] == [10, 10, 5]
    assert kandidaten[0]['wikidata_id'] == 'Q0' and kandidaten[24]['website'] == 'https://q24.example'
    assert not bericht


def test_wikidata_drosselung_kostet_nicht_die_ganze_quelle(monkeypatch):
    # Live 2026-11-24: QLever antwortete beim Abgleich von ~300 Namen mit 429/500, und die ganze
    # Scoreboard-/EPA-Liste wurde verworfen. Jetzt: einmal warten und neu versuchen, sonst nur diese Gruppe auslassen.
    aufrufe, pausen, bericht = [], [], []
    def suche(namen, holen):
        aufrufe.append(namen[0])
        if namen[0] == 'Gedrosselt' and aufrufe.count('Gedrosselt') == 1:
            raise _http_fehler(429, retry_after=7)
        if namen[0] == 'Kaputt':
            raise _http_fehler(500)
        return {'results': {'bindings': []}}
    monkeypatch.setattr(rh.wikidata, 'suche_namen', suche)
    monkeypatch.setattr(rh, 'GRUPPE', 1)
    kandidaten = [{'name': n} for n in ('Gedrosselt', 'Kaputt', 'Normal')]
    rh._anreichern(kandidaten, None, bericht, warte=pausen.append)
    assert aufrufe == ['Gedrosselt', 'Gedrosselt', 'Kaputt', 'Kaputt', 'Normal']
    assert pausen[0] == 7 and len(pausen) == 2
    assert any('Kaputt' in z and 'nicht erreichbar' in z for z in bericht)


def test_wikidata_abgleich_bricht_nach_fuenf_fehlern_in_folge_ab(monkeypatch):
    aufrufe, bericht = [], []
    def suche(namen, holen):
        aufrufe.append(tuple(namen))
        raise _http_fehler(500)
    monkeypatch.setattr(rh.wikidata, 'suche_namen', suche)
    rh._anreichern([{'name': f'F{i}'} for i in range(90)], None, bericht, warte=lambda s: None)
    assert len(set(aufrufe)) == 5
    assert any('abgebrochen' in z for z in bericht)


def test_quelle_bleibt_erhalten_wenn_wikidata_ausfaellt(tmp_path, monkeypatch):
    monkeypatch.setattr(rh, 'QUELLEN', {'scoreboard-world': ('https://example.invalid/s', lambda b: [
        dict(kandidat('Firma A', 'scoreboard-world'), rang=1, land='DE')])})
    monkeypatch.setattr(rh.wikidata, 'suche_namen', lambda namen, holen: (_ for _ in ()).throw(_http_fehler(429)))
    monkeypatch.setattr(rh.time, 'sleep', lambda s: None)
    b = rh.lauf('2026-11-24', tmp_path, holen=lambda url: SimpleNamespace(content=b''))
    assert b['geholt'] == ['scoreboard-world'] and not b['fehler']


def _bestandsfirma(name, liste, website, q):
    # Gebaut wie die aktiven Zeilen von PR #37 (Daiichi Sankyo, Becton Dickinson): Website per Korrektur auf die
    # Firmendomain gesetzt, Wikidata-Kennung aus der Nachteinrichtung, Portal eingerichtet.
    from scraper.companies import SPALTEN
    f = {s: '' for s in SPALTEN}
    f.update(name=name, website=website, wikidata_id=q, quellen=[liste], aktiv='ja', status='aktiv',
             ats_typ='sitemap', ats_id=website + 'sitemap.xml#/job/', kategorie=['Sonstige'])
    return f


@pytest.mark.parametrize('wikidata_treffer, gleiche_firma', [('Q101', True), ('Q999', False)])
def test_korrigierte_website_trennt_gleiche_firma_nicht(tmp_path, monkeypatch, wikidata_treffer, gleiche_firma):
    # PR #37 (2026-12-05): Namensabgleich „nicht eindeutig“, der Website-Abgleich fand dieselbe Wikidata-Kennung mit
    # anderer Website als die korrigierte Bestandszeile → neue inaktive Zeile „Name (domain)“, die aktive verlor
    # ihre Quelle. Gleiche Kennung = gleiche Firma; eine andere Kennung bleibt eine getrennte Firma.
    from scraper.quellen import websites
    from scraper.companies import lade_unternehmen
    bestand = [_bestandsfirma('ALPHA PHARMA COMPANY LIMITED', 'scoreboard-world', 'https://www.alpha.example/', 'Q101'),
               _bestandsfirma('BETA, GAMMA', 'epa-patente', 'https://www.beta.example/', 'Q202')]
    rh.schreibe_firmen(tmp_path / 'companies.csv', bestand)
    (tmp_path / 'firmen_korrekturen.csv').write_text(
        'name,feld,wert,quelle\nALPHA PHARMA COMPANY LIMITED,website,https://www.alpha.example/,Test\n'
        '"BETA, GAMMA",website,https://www.beta.example/,Test\n', encoding='utf-8')
    monkeypatch.setattr(rh, 'QUELLEN', {
        'scoreboard-world': ('https://example.invalid/s', lambda b: [
            dict(kandidat('ALPHA PHARMA COMPANY LIMITED', 'scoreboard-world'), rang=94, land='JP')]),
        'epa-patente': ('https://example.invalid/e', lambda b: [
            dict(kandidat('BETA, GAMMA', 'epa-patente'), rang=50, land='US')])})
    monkeypatch.setattr(rh.wikidata, 'suche_namen', lambda namen, holen: {'results': {'bindings': []}})
    gefunden = {'ALPHA PHARMA COMPANY LIMITED': {'website': 'https://www.alpha.example.jp', 'wikidata_id': wikidata_treffer},
                'BETA, GAMMA': {'website': 'https://www.betabio.example', 'wikidata_id': 'Q202' if gleiche_firma else 'Q998'}}
    monkeypatch.setattr(websites, 'websites_zu_namen', lambda namen, *a, **k: {n: gefunden[n] for n in namen})
    b = rh.lauf('2026-12-05', tmp_path, holen=lambda url: SimpleNamespace(content=b''))
    firmen = {f['name']: f for f in lade_unternehmen(tmp_path / 'companies.csv')}
    namen = {liste: json.loads((tmp_path / f'ranglisten/{liste}.json').read_text(encoding='utf-8'))['firmen'][0]['unternehmen']
             for liste in ('scoreboard-world', 'epa-patente')}
    if gleiche_firma:
        assert set(firmen) == {'ALPHA PHARMA COMPANY LIMITED', 'BETA, GAMMA'}
        assert [firmen['ALPHA PHARMA COMPANY LIMITED'][s] for s in ('aktiv', 'quellen', 'status_grund', 'website')] == \
            ['ja', ['scoreboard-world'], '', 'https://www.alpha.example/']
        assert [firmen['BETA, GAMMA'][s] for s in ('aktiv', 'quellen', 'status_grund')] == ['ja', ['epa-patente'], '']
        assert namen == {'scoreboard-world': 'ALPHA PHARMA COMPANY LIMITED', 'epa-patente': 'BETA, GAMMA'}
        assert not any('Name mehrfach' in h for h in b['hinweise'])
    else:  # gewollte Trennung: andere Wikidata-Kennung trotz gleichem Namen
        assert len(firmen) == 4 and sum('Name mehrfach' in h for h in b['hinweise']) == 2
        assert namen == {'scoreboard-world': 'ALPHA PHARMA COMPANY LIMITED (alpha.example.jp)',
                         'epa-patente': 'BETA, GAMMA (betabio.example)'}


def test_firma_doppelt_im_bestand_behaelt_beide_zeilen(tmp_path, monkeypatch):
    # PR #37: „CONTINENTAL AG“ (Scoreboard, ohne Kennung) und „Continental AG“ (DAX, Kennung) – gleiche Website,
    # gleiches Portal. Der Website-Abgleich traf beide Zeilen → neue Zeile „CONTINENTAL AG (continental.com)“,
    # die aktive Scoreboard-Zeile wurde abgeschaltet. Erwartet: jede Zeile behält ihre Liste, keine neue Zeile.
    from scraper.quellen import websites
    from scraper.companies import lade_unternehmen
    bestand = [_bestandsfirma('DELTA AG', 'scoreboard-world', 'https://www.delta.example/', ''),
               _bestandsfirma('Delta AG', 'dax', 'https://www.delta.example/', 'Q404')]
    rh.schreibe_firmen(tmp_path / 'companies.csv', bestand)
    monkeypatch.setattr(rh, 'QUELLEN', {
        'scoreboard-world': ('https://example.invalid/s', lambda b: [
            dict(kandidat('DELTA AG', 'scoreboard-world'), rang=7, land='DE')]),
        'dax': ('https://example.invalid/d', lambda b: [
            dict(kandidat('Delta AG', 'dax'), rang=3, wikidata_id='Q404', website='https://www.delta.example/')])})
    monkeypatch.setattr(rh.wikidata, 'suche_namen', lambda namen, holen: {'results': {'bindings': []}})
    monkeypatch.setattr(websites, 'websites_zu_namen', lambda namen, *a, **k: {
        n: {'website': 'https://www.delta.example', 'wikidata_id': 'Q404'} for n in namen})
    b = rh.lauf('2026-12-05', tmp_path, holen=lambda url: SimpleNamespace(content=b''))
    firmen = {f['name']: f for f in lade_unternehmen(tmp_path / 'companies.csv')}
    assert set(firmen) == {'DELTA AG', 'Delta AG'}
    assert [(f['aktiv'], f['quellen'], f['wikidata_id']) for f in firmen.values()] == \
        [('ja', ['scoreboard-world'], ''), ('ja', ['dax'], 'Q404')]
    assert json.loads((tmp_path / 'ranglisten/scoreboard-world.json').read_text(encoding='utf-8'))['firmen'][0]['unternehmen'] == 'DELTA AG'
    assert not any('mehrfach' in h or 'mehrdeutig' in h for h in b['hinweise'])


def test_gleicher_name_zweimal_in_einer_liste_bleibt_getrennt():
    # Gewollte Trennung (test_kandidaten): gleicher Name, verschiedene Domains in DERSELBEN Liste sind zwei Firmen –
    # auch wenn eine davon schon als Zeile mit dieser Liste besteht.
    from scraper import kandidaten
    alt = _bestandsfirma('Omega', 'scoreboard-world', 'https://omega.example/', '')
    a = dict(kandidat('Omega', 'scoreboard-world'), website='https://omega.example')
    firmen, bericht = kandidaten.zusammenfuehren([a, dict(a, website='https://andere-omega.example')], [alt])
    assert len(firmen) == 2 and any('Name mehrfach' in s for s in bericht)


def test_korrektur_haelt_firma_ohne_rangliste_aktiv(tmp_path, monkeypatch):
    # Q567 (DLR): Fällt eine Firma aus ihrer offenen Rangliste, schaltet der Monatslauf sie ab – außer
    # firmen_korrekturen.csv setzt aktiv=ja. Die Korrekturen müssen deshalb NACH zusammenfuehren greifen.
    from scraper.companies import lade_unternehmen
    rh.schreibe_firmen(tmp_path / 'companies.csv', [
        _bestandsfirma('Forschung', 'top200-arbeitgeber', 'https://forschung.example/', 'Q1'),
        _bestandsfirma('Ohne Ausnahme', 'top200-arbeitgeber', 'https://ohne.example/', 'Q2')])
    (tmp_path / 'firmen_korrekturen.csv').write_text(
        'name,feld,wert,quelle\nForschung,aktiv,ja,Test\nForschung,status_grund,,Test\n', encoding='utf-8')
    monkeypatch.setattr(rh, 'QUELLEN', {'top200-arbeitgeber': ('https://example.invalid/t', lambda b: [
        dict(kandidat('Neu', 'top200-arbeitgeber'), wikidata_id='Q3', website='https://neu.example')])})
    rh.lauf('2026-12-05', tmp_path, holen=lambda url: SimpleNamespace(content=b''))
    firmen = {f['name']: f for f in lade_unternehmen(tmp_path / 'companies.csv')}
    assert [firmen['Forschung'][s] for s in ('aktiv', 'quellen', 'status_grund')] == ['ja', [], '']
    assert [firmen['Ohne Ausnahme'][s] for s in ('aktiv', 'status_grund')] == ['nein', 'keine aktuelle Rangliste']


def test_bayern_ausgabe_angemeldet_kategorie_bayern(tmp_path, monkeypatch):
    k = kandidat('Beispiel Bayern', 'bayern-arbeitgeber'); k.update(wikidata_id='Q1', website='https://bayern.example', rang=1)
    monkeypatch.setattr(rh, 'QUELLEN', {'bayern-arbeitgeber': ('https://example.invalid/b', lambda _: [k])})
    assert rh.lauf('2026-12-15', tmp_path, lambda _: SimpleNamespace(content=b''))['geholt'] == ['bayern-arbeitgeber']
    a = json.loads((tmp_path / 'ranglisten/bayern-arbeitgeber.json').read_text(encoding='utf-8'))
    assert a['liste'] == {'id': 'bayern-arbeitgeber', 'name': 'Top 100 Arbeitgeber Bayern', 'herausgeber': 'Wikidata',
                          'aktiv': True, 'kategorie': 'Bayern'}
    assert (a['ausgabe']['sichtbarkeit'], a['ausgabe']['lizenz']) == ('angemeldet', 'CC0')
    assert a['firmen'] == [{'unternehmen': 'Beispiel Bayern', 'rang': 1}]


def test_firma_in_top200_und_bayern_bleibt_eine_zeile(tmp_path, monkeypatch):
    from scraper.companies import lade_unternehmen
    def k(liste):
        x = kandidat('Beispiel', liste); x.update(wikidata_id='Q1', website='https://beispiel.example', rang=1); return x
    monkeypatch.setattr(rh, 'QUELLEN', {l: ('https://example.invalid/' + l, lambda _, l=l: [k(l)])
                                        for l in ('top200-arbeitgeber', 'bayern-arbeitgeber')})
    rh.lauf('2026-12-15', tmp_path, lambda _: SimpleNamespace(content=b''))
    firmen = lade_unternehmen(tmp_path / 'companies.csv')
    assert len(firmen) == 1 and set(firmen[0]['quellen']) == {'top200-arbeitgeber', 'bayern-arbeitgeber'}


def test_bayern_quelle_fragt_qlever_mit_bayern_vorlage():
    from urllib.parse import parse_qs, urlsplit
    url = rh.QUELLEN['bayern-arbeitgeber'][0]
    assert urlsplit(url).hostname == 'qlever.dev' and 'wd:Q980' in parse_qs(urlsplit(url).query)['query'][0]
