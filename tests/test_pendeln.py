"""Künstlicher Fahrplan und DB; kein Netzwerk und keine persönlichen Daten."""
from copy import deepcopy
from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

import pytest

from scraper import pendeln as p, db
from scraper.fehler import DatenbankFehler
from tests.test_gemeinden import GEM, KRS, _mini_gpkg

HEUTE = date(2026, 12, 4)
START = {'owner_id': 'konto-a', 'haltestelle_id': 'S1', 'haltestelle_name': 'Start',
         'lat': 48.10, 'lon': 11.50, 'fussweg_min': 0}


@pytest.fixture
def feed(tmp_path):
    quelle = Path(__file__).parent / 'fixtures/gtfs_mini'
    ziel = tmp_path / 'fahrplan.zip'
    with zipfile.ZipFile(ziel, 'w') as z:
        for datei in quelle.iterdir():
            text = datei.read_text(encoding='utf-8')
            if datei.name == 'stops.txt':
                text = text.replace('S2,Mitte,', 'S2,München Mitte,').replace('S3,Ziel,', 'S3,Garching Ziel,')
            z.writestr(datei.name, text)
    return ziel


def buero(id=1, stadt='München', lat=48.14, lon=11.58, quelle='anzeige'):
    return {'id': id, 'firma': 'Beispiel', 'stadt': stadt, 'adresse': 'Musterweg 1',
            'lat': lat, 'lon': lon, 'quelle': quelle, 'quelle_url': 'https://firma.example.invalid/jobs', 'gefunden_am': '2026-12-01'}


class DB:
    def __init__(self):
        self.daten = {'starts': [deepcopy(START)], 'firmen': [{'name': 'Beispiel', 'fuer_alle': True, 'aktiv': True, 'careers_url': 'https://firma.example.invalid/jobs'}],
            'jobs': [{'id': 'job-a', 'unternehmen': 'Beispiel', 'ort': 'München', 'staedte': ['München'], 'remote': False,
                'arbeitsorte': [{'streetAddress': 'Musterweg 1', 'addressLocality': 'München'}]}],
            'sichtbarkeit': [], 'standorte': [buero()], 'suchen': [], 'zeiten': []}
        self.zeiten, self.katalog, self.gesucht, self.weg = [], [], [], []
    def pendel_daten(self):
        return deepcopy(self.daten)
    def admin_ids(self):
        return [{'user_id': 'konto-admin'}]
    def schreibe_haltestellen(self, rows):
        self.katalog = rows
    def pendel_haltestellen_da(self):
        return bool(self.katalog)
    def pendel_start_ids(self):
        return {s['haltestelle_id'] for s in self.daten['starts']}
    def speichere_pendelzeiten(self, owner, start, standorte, rows):
        self.zeiten += deepcopy(rows)
        self.daten['zeiten'] = [{'owner_id': owner, **r} for r in rows]
        return True
    def loesche_pendelzeiten(self, owner, ids):
        self.weg.append((owner, ids))
    def speichere_pendel_suche(self, firma, stadt, ergebnis, tag):
        self.gesucht.append((firma, stadt, ergebnis))
    def speichere_pendel_standort(self, row):
        self.daten['standorte'].append({'id': 99, **row})
        return {'id': 99, **row}
    def verorte_hand_standort(self, standort, lat, lon, tag):
        return {**standort, 'lat': lat, 'lon': lon, 'gefunden_am': tag}


def test_rechnet_fahrt_und_skippt_unveraenderte_eingaben(feed):
    daten = DB()
    result = p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['minuten'] == 20 and daten.zeiten[0]['umstiege'] == 0
    assert daten.zeiten[0]['stadt'] == 'München' and not daten.zeiten[0]['ungefaehr']
    assert all(type(v) is int for v in result.values()) and result['gerechnet'] == 1
    daten.zeiten.clear()
    assert p.rechne_alle(daten, feed, HEUTE)['gerechnet'] == 0
    assert not daten.zeiten


def test_fussweg_start_und_geaenderter_start(feed):
    daten = DB()
    daten.daten['starts'][0]['fussweg_min'] = 7
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['minuten'] == 27
    alt = daten.zeiten[0]['eingaben_hash']
    daten.zeiten.clear()
    daten.daten['starts'][0]['fussweg_min'] = 8
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['eingaben_hash'] != alt and daten.zeiten[0]['minuten'] == 28


def test_mehrere_staedte_kuerzeste_und_hand_vorrang(feed):
    daten = DB()
    daten.daten['jobs'][0]['staedte'] = ['Garching', 'München']
    daten.daten['standorte'].append(buero(2, 'Garching', 48.20, 11.65))
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['stadt'] == 'München'
    daten.daten['standorte'].append(buero(3, 'München', 48.20, 11.65, 'hand'))
    daten.daten['jobs'][0]['staedte'] = ['München']
    daten.zeiten.clear()
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['standort_id'] == 3


def test_remote_und_fremde_private_firma_keine_zeiten(feed):
    daten = DB()
    daten.daten['firmen'][0]['fuer_alle'] = False
    daten.daten['sichtbarkeit'] = [{'owner_id': 'konto-b', 'unternehmen': 'Beispiel'}]
    assert p.rechne_alle(daten, feed, HEUTE)['gerechnet'] == 0 and not daten.zeiten
    daten.daten['sichtbarkeit'][0]['owner_id'] = 'konto-a'
    assert p.rechne_alle(daten, feed, HEUTE)['gerechnet'] == 1
    daten.zeiten.clear()
    daten.daten['jobs'][0]['remote'] = True
    p.rechne_alle(daten, feed, HEUTE)
    assert not daten.zeiten and daten.weg[-1] == ('konto-a', ['job-a'])


@pytest.mark.parametrize('hand', [False, True])
def test_private_firma_wird_nie_extern_gesucht(feed, hand):
    daten = DB()
    daten.daten['firmen'][0]['fuer_alle'] = False
    daten.daten['sichtbarkeit'] = [{'owner_id': 'konto-a', 'unternehmen': 'Beispiel'}]
    daten.daten['standorte'] = [buero(quelle='hand', lat=None, lon=None)] if hand else []
    class Abruf:
        def __call__(self, *a, **kw):
            pytest.fail('Privates Unternehmen an externen Dienst gesendet')
    result = p.rechne_alle(daten, feed, HEUTE, finde=lambda *a: pytest.fail('PrivateFirmensuche'), abruf=Abruf())
    assert result['gerechnet'] == 1 and daten.zeiten[0]['minuten'] is None and not daten.gesucht


def test_hoechstens_fuenf_starts_und_admin_zuerst(feed):
    daten = DB()
    daten.daten['starts'] = [{**START, 'owner_id': f'konto-{i:02}'} for i in range(20)]
    daten.daten['starts'].append({**START, 'owner_id': 'konto-admin'})
    owners = []
    daten.speichere_pendelzeiten = lambda owner, *a: owners.append(owner) or True
    assert p.rechne_alle(daten, feed, HEUTE)['nutzer'] == 5
    assert len(owners) == 5 and owners[0] == 'konto-admin'
    andere = set(owners[1:])
    owners.clear()
    p.rechne_alle(daten, feed, date(2026, 12, 5))
    assert owners[0] == 'konto-admin' and set(owners[1:]) != andere


def test_office_metadata_feed_aenderung_invalidiert(feed):
    daten = DB()
    p.rechne_alle(daten, feed, HEUTE)
    hash_alt = daten.zeiten[-1]['eingaben_hash']
    daten.zeiten.clear()
    daten.daten['jobs'][0]['arbeitsorte'][0]['streetAddress'] = 'Andererweg 1'
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[-1]['eingaben_hash'] != hash_alt


def test_katalog_aus_feed_ohne_externe_stadtanfragen(feed):
    daten = DB()
    assert p.aktualisiere_haltestellen(daten, feed) == 6
    assert len(daten.katalog) == 6
    daten.daten['standorte'] = []
    daten.daten['jobs'][0]['staedte'] = ['Unbekannte Stadt']
    assert p.rechne_alle(daten, feed, HEUTE, finde=lambda *a: pytest.fail('Fernsuche'))['gerechnet'] == 1
    assert daten.zeiten[-1]['minuten'] is None


def _feed_mit_orten(tmp_path):
    ziel = tmp_path / 'orte.zip'
    with zipfile.ZipFile(ziel, 'w') as z:
        for datei in (Path(__file__).parent / 'fixtures/gtfs_mini').iterdir():
            text = datei.read_text(encoding='utf-8')
            if datei.name == 'stops.txt':
                text = text.rstrip('\n') + '\nS7,Buchenau,48.02,9.02\nS8,"München, Hbf",48.05,9.05\n'
            z.writestr(datei.name, text)
    return ziel


def _grenzen_zip(tmp_path, name='vg250.zip', gpkg=True, extra=''):
    ziel = tmp_path / name
    quelle = _mini_gpkg(tmp_path / (name + '.gpkg'), GEM, KRS)
    with zipfile.ZipFile(ziel, 'w') as z:
        if gpkg:
            z.write(quelle, 'vg250.gpkg')
        else:
            z.writestr('liesmich.txt', 'kein GeoPackage')
        if extra:
            z.writestr(extra, 'x')
    return ziel


def _orte(daten):
    return {r['name']: r['ort'] for r in daten.katalog}


def test_import_setzt_ort_und_behaelt_komma_ort(tmp_path):
    daten = DB()
    zahlen = p.rechne_alle(daten, _feed_mit_orten(tmp_path), HEUTE, grenzen_zip=_grenzen_zip(tmp_path))
    orte = _orte(daten)
    assert orte['Buchenau'] == 'A, Lkr. Testkreis'
    assert orte['München, Hbf'] == 'München'  # vorhandener Komma-Ort bleibt, auch im Loch von A
    assert orte['Start'] is None  # außerhalb der Grenzen
    assert zahlen['orte_gesetzt'] == 1 and type(zahlen['ort_s']) is int


def test_neuimport_bei_neuer_ortversion_oder_neuen_grenzen(tmp_path, monkeypatch):
    daten, schreibe = DB(), []
    echt = daten.schreibe_haltestellen
    daten.schreibe_haltestellen = lambda rows: schreibe.append(1) or echt(rows)
    feed, grenzen = _feed_mit_orten(tmp_path), _grenzen_zip(tmp_path)
    p.rechne_alle(daten, feed, HEUTE, grenzen_zip=grenzen)
    p.rechne_alle(daten, feed, HEUTE, grenzen_zip=grenzen)
    assert len(schreibe) == 1  # gleicher Feed, gleiche Grenzen, gleiche Version
    monkeypatch.setattr(p, 'ORT_VERSION', 'vg250-neu')
    p.rechne_alle(daten, feed, HEUTE, grenzen_zip=grenzen)
    assert len(schreibe) == 2
    p.rechne_alle(daten, feed, HEUTE, grenzen_zip=_grenzen_zip(tmp_path, 'neu.zip', extra='neu.txt'))
    assert len(schreibe) == 3


def test_import_ohne_grenzen_rechnet_weiter(tmp_path, capsys):
    daten, feed = DB(), _feed_mit_orten(tmp_path)
    assert p.rechne_alle(daten, feed, HEUTE)['gerechnet'] == 1
    assert _orte(daten)['Buchenau'] is None
    kaputt = tmp_path / 'kaputt.zip'
    kaputt.write_bytes(b'kein zip')
    daten = DB()
    assert p.rechne_alle(daten, feed, HEUTE, grenzen_zip=kaputt)['gerechnet'] == 1
    assert 'Gemeindegrenzen nicht lesbar' in capsys.readouterr().out
    daten = DB()
    assert p.rechne_alle(daten, feed, HEUTE, grenzen_zip=_grenzen_zip(tmp_path, 'leer.zip', gpkg=False))['gerechnet'] == 1
    assert 'Gemeindegrenzen nicht lesbar' in capsys.readouterr().out and _orte(daten)['Buchenau'] is None
    p.rechne_alle(daten, feed, HEUTE, grenzen_zip=_grenzen_zip(tmp_path))  # gültige Grenzen: erneuter Import
    assert _orte(daten)['Buchenau'] == 'A, Lkr. Testkreis'


def test_main_laedt_grenzen_mit_lade_fahrplan(tmp_path):
    aufrufe, feed = [], _feed_mit_orten(tmp_path)
    def laden(ziel, url, jetzt):
        aufrufe.append((ziel, url, jetzt))
        return feed if url == p.FAHRPLAN_URL else None  # Grenzen fehlen: Lauf geht ohne weiter
    assert p.main(db=DB(), heute=HEUTE, laden=laden, pfad=feed, grenzen=tmp_path / 'vg250.zip') == 0
    assert (tmp_path / 'vg250.zip', p.GRENZEN_URL, HEUTE) in aufrufe


def test_fehlende_migration_keine_writes(feed):
    daten = DB()
    daten.pendel_daten = lambda: None
    assert p.rechne_alle(daten, feed, HEUTE)['gerechnet'] == 0 and not daten.katalog


def test_db_probe_fehlt_und_rpc_owner_snapshot(monkeypatch):
    calls = []
    def fehlt(method, pfad, **kw):
        raise DatenbankFehler(method, pfad, 400, '42703')
    monkeypatch.setattr(db, '_req', fehlt)
    assert db.pendel_daten() is None
    monkeypatch.setattr(db, '_req', lambda method, pfad, **kw: calls.append((method, pfad, kw)) or True)
    assert db.speichere_pendelzeiten('konto-a', START, [], [{'job_id': 'job-a'}]) is True
    assert calls[-1] == ('POST', 'rpc/speichere_pendelzeiten', {'json': {
        'p_owner': 'konto-a', 'p_start': START, 'p_standorte': [], 'p_zeilen': [{'job_id': 'job-a'}]}})


def test_transiente_suche_oder_budget_ersetzt_keine_bekannte_zeit(feed):
    daten = DB()
    daten.daten['standorte'] = []
    daten.daten['zeiten'] = [{'owner_id': 'konto-a', 'job_id': 'job-a', 'minuten': 37, 'eingaben_hash': 'alt'}]
    abruf = SimpleNamespace(fehler=0)
    def fehler(*args):
        abruf.fehler += 1
        return None
    result = p.rechne_alle(daten, feed, HEUTE, finde=fehler, abruf=abruf)
    assert not daten.zeiten and not daten.gesucht and result['suchfehler'] == 1
    daten.katalog = []
    result = p.rechne_alle(daten, feed, HEUTE, finde=lambda *a: pytest.fail('Budget'),
        uhr=lambda: 0 if not getattr(daten, 'katalog', None) else p.LAUFBUDGET_S + 1)
    assert not daten.zeiten and result['verschoben'] == 1


def test_globales_zeitlimit_beendet_rechnung_ohne_alte_werte_zu_ersetzen(feed, monkeypatch):
    daten = DB()
    zeit = [0]
    def rechne(*args, pruefe_budget, **kw):
        zeit[0] = p.LAUFBUDGET_S + 1
        pruefe_budget()
        pytest.fail('Zeitlimit ignoriert')
    monkeypatch.setattr(p.raptor, 'pendel_minuten_alle', rechne)
    result = p.rechne_alle(daten, feed, HEUTE, uhr=lambda: zeit[0])
    assert result['zeitlimit'] == 1 and not daten.zeiten


def test_admin_start_vor_fremder_region_berechnet(feed, monkeypatch):
    daten = DB()
    daten.daten['starts'].append({**START, 'owner_id': 'konto-admin', 'lat': 53, 'lon': 13})
    owners = []
    daten.speichere_pendelzeiten = lambda owner, *a: owners.append(owner) or True
    p.rechne_alle(daten, feed, HEUTE)
    assert owners[0] == 'konto-admin'


def test_start_fussweg_sperrt_abfahrten_vor_6_plus_fuss(feed, monkeypatch):
    daten, abfahrten = DB(), []
    daten.daten['starts'][0]['fussweg_min'] = 10
    def rechne(fp, start, ziele, **kw):
        abfahrten.append(kw['ab_s'])
        return {k: (20, 0) for k in ziele}
    monkeypatch.setattr(p.raptor, 'pendel_minuten_alle', rechne)
    p.rechne_alle(daten, feed, HEUTE)
    assert abfahrten == [6 * 3600 + 10 * 60] and daten.zeiten[0]['minuten'] == 30


def test_raptor_einmal_je_start_gleiche_ergebnisse(feed, monkeypatch):
    daten = DB()
    daten.daten['jobs'].append({**daten.daten['jobs'][0], 'id': 'job-2'})
    daten.daten['standorte'] = [buero(1), buero(2, stadt='Garching', lat=48.2, lon=11.65)]
    daten.daten['jobs'][1]['staedte'] = ['Garching']
    aufrufe = []
    echt = p.raptor.pendel_minuten_alle
    monkeypatch.setattr(p.raptor, 'pendel_minuten_alle', lambda *a, **kw: aufrufe.append(1) or echt(*a, **kw))
    p.rechne_alle(daten, feed, HEUTE)
    zeiten = {z['job_id']: (z['minuten'], z['umstiege']) for z in daten.zeiten}
    assert len(aufrufe) == 1 and zeiten['job-2'] == (35, 1) and zeiten[daten.daten['jobs'][0]['id']] == (20, 0)


def test_180_minuten_und_zu_langer_ziel_fussweg_bleiben_unbekannt(feed, monkeypatch):
    daten = DB()
    daten.daten['starts'][0]['fussweg_min'] = 2
    monkeypatch.setattr(p.raptor, 'pendel_minuten_alle', lambda fp, start, ziele, **kw: {k: (179, 0) for k in ziele})
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['minuten'] is None
    daten.zeiten.clear()
    daten.daten['standorte'] = [buero(lat=48.16, lon=11.6)]
    monkeypatch.setattr(p.raptor, 'pendel_minuten_alle', lambda *args, **kw: pytest.fail('Bürofußweg über15Minuten'))
    p.rechne_alle(daten, feed, HEUTE)
    assert daten.zeiten[0]['minuten'] is None


def test_no_start_initialisiert_katalog_aber_sucht_nichts(feed):
    daten = DB()
    daten.daten['starts'] = []
    daten.daten['standorte'] = [buero(quelle='hand', lat=None, lon=None)]
    result = p.rechne_alle(daten, feed, HEUTE, finde=lambda *a: pytest.fail('OhneStart'))
    assert len(daten.katalog) == 6 and not daten.zeiten and result['nutzer'] == 0


def test_snapshotwechsel_rpc_verwirft_berechnungen(feed):
    daten = DB()
    daten.speichere_pendelzeiten = lambda *a: False
    result = p.rechne_alle(daten, feed, HEUTE)
    assert result['gerechnet'] == 0 and result['verschoben'] == 1


def test_gtfs_zip_nur_einmal_geoeffnet_fuer_zwei_nutzer(feed, monkeypatch):
    daten, anzahl = DB(), []
    daten.daten['starts'].append({**START, 'owner_id': 'konto-b'})
    original = p.zipfile.ZipFile
    def zip_(*a, **kw):
        anzahl.append(1)
        return original(*a, **kw)
    monkeypatch.setattr(p.zipfile, 'ZipFile', zip_)
    result = p.rechne_alle(daten, feed, HEUTE)
    assert len(anzahl) == 1 and result['regionen'] == 1 and result['gerechnet'] == 2


def test_main_keine_migration_kein_download_und_keine_privaten_logs(capsys):
    daten = DB()
    daten.pendel_daten = lambda: None
    assert p.main(db=daten, heute=HEUTE, laden=lambda *a: pytest.fail('Ohne036Download')) == 0
    daten.pendel_daten = lambda: (_ for _ in ()).throw(RuntimeError('PrivaterFirmenname'))
    assert p.main(db=daten, heute=HEUTE) == 1
    assert 'PrivaterFirmenname' not in capsys.readouterr().out


def test_stadt_nicht_eindeutig_aus_gtfs_kein_mittelwert():
    stops = [{'id': 'a', 'name': 'Neustadt Bahnhof', 'lat': 48, 'lon': 11},
             {'id': 'b', 'name': 'Neustadt Bahnhof', 'lat': 53, 'lon': 13}]
    assert not p._zentren(stops, ['Neustadt'])


def test_sitemap_metadata_allowlist_und_grenzen(monkeypatch):
    from scraper.ats import sitemap
    jp = {'title': 'Entwicklung', 'jobLocation': [{'address': {'streetAddress': 'Musterweg 1',
          'postalCode': '80000', 'addressLocality': 'München', 'addressCountry': {'name': 'DE'}, 'geheim': 'weglassen'}}] * 25}
    monkeypatch.setattr(sitemap, '_jobposting', lambda _: jp)
    row = sitemap._stelle('', 'https://firma.example.invalid/job', '1', '2026-12-04')
    assert len(row['arbeitsorte']) == 20
    assert row['arbeitsorte'][0] == {'streetAddress': 'Musterweg 1', 'postalCode': '80000', 'addressLocality': 'München', 'addressCountry': 'DE'}
    jp['jobLocation'][0]['address']['streetAddress'] = 'x' * 301
    assert sitemap._stelle('', 'https://firma.example.invalid/job', '1', '2026-12-04')['arbeitsorte'] == []


@pytest.mark.parametrize('code', ['42703', 'PGRST204'])
def test_db_arbeitsorte_ohne036_faellt_zurueck(code, monkeypatch):
    def fehlt(method, pfad, **kw):
        raise DatenbankFehler(method, pfad, 400, code)
    monkeypatch.setattr(db, '_req', fehlt)
    monkeypatch.setattr(db, '_arbeitsorte', None)
    assert not db.arbeitsorte_spalte_da()


def test_db_arbeitsorte_einmal_pro_lauf_gleiche_felder(monkeypatch):
    # Nachtlauf mit ~1000 Firmen: Spaltenprobe nur einmal; Sammel-Upsert verlangt gleiche Felder in jeder Zeile.
    aufrufe = []
    def req(method, pfad, **kw):
        aufrufe.append((method, pfad, kw))
        return []
    monkeypatch.setattr(db, '_req', req)
    monkeypatch.setattr(db, '_arbeitsorte', None)
    assert db.arbeitsorte_spalte_da() and db.arbeitsorte_spalte_da()
    assert sum(p == 'jobs' and m == 'GET' and 'arbeitsorte' in str(kw) for m, p, kw in aufrufe) == 1
    monkeypatch.setattr(db, '_spalten_da', lambda: False)
    monkeypatch.setattr(db, '_bestand', lambda firma: {})
    monkeypatch.setattr(db, 'deutsch_spalte_da', lambda: False)
    neu = {'ext_id': '1', 'titel': 'A', 'url': 'https://firma.example.invalid/1', 'ort': 'München', 'text': 'x',
           'staedte': ['München'], 'remote': False, 'arbeitsmodell': '', 'vertragsart': '', 'abteilung': '',
           'erfahrungslevel': '', 'beschreibung_kurz': '',
           'arbeitsorte': [{'streetAddress': 'Musterweg 1', 'addressLocality': 'München'}]}
    ohne = {**neu, 'ext_id': '2', 'url': 'https://firma.example.invalid/2'}
    del ohne['arbeitsorte']
    db.schreibe('Firma', [neu, ohne], '2026-12-04')
    zeilen = next(kw['json'] for m, p, kw in aufrufe if m == 'POST' and p == 'jobs')
    assert [z['arbeitsorte'] for z in zeilen] == [neu['arbeitsorte'], []]


def test_db_andere_fehler_nicht_als_fehlende036(monkeypatch):
    def kaputt(method, pfad, **kw):
        raise DatenbankFehler(method, pfad, 503, 'XX000')
    monkeypatch.setattr(db, '_req', kaputt)
    monkeypatch.setattr(db, '_arbeitsorte', None)
    with pytest.raises(DatenbankFehler):
        db.arbeitsorte_spalte_da()


def test_inaktive_firma_keine_suche_oder_rechnung(feed):
    daten = DB()
    daten.daten['firmen'][0]['aktiv'] = False
    daten.daten['standorte'] = []
    result = p.rechne_alle(daten, feed, HEUTE, finde=lambda *a: pytest.fail('InaktiveFirma'))
    assert result['gerechnet'] == 0 and not daten.zeiten


def test_db_auto_upsert_ersetzt_nie_gleichzeitige_handkorrektur(monkeypatch):
    calls = []
    hand = buero(quelle='hand', lat=None, lon=None)
    def req(method, pfad, **kw):
        calls.append((method, pfad, kw))
        return [] if method == 'POST' else [hand]
    monkeypatch.setattr(db, '_req', req)
    assert db.speichere_pendel_standort(buero()) == hand
    assert 'ignore-duplicates' in calls[0][2]['headers']['Prefer']
    assert calls[1][2]['params']['adresse'] == 'eq.Musterweg 1'


def test_feed_ohne_dienstag_erhaelt_bekannte_werte(feed, tmp_path):
    ziel = tmp_path / 'alt.zip'
    with zipfile.ZipFile(feed) as quelle, zipfile.ZipFile(ziel, 'w') as neu:
        for info in quelle.infolist():
            text = quelle.read(info.filename).decode('utf-8')
            if info.filename == 'calendar.txt':
                text = 'service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\nWT,1,1,1,1,1,0,0,20260101,20261201\n'
            if info.filename == 'calendar_dates.txt':
                text = 'service_id,date,exception_type\n'
            neu.writestr(info.filename, text)
    daten = DB()
    daten.daten['zeiten'] = [{'owner_id': 'konto-a', 'job_id': 'job-a', 'minuten': 37, 'eingaben_hash': 'alt'}]
    result = p.rechne_alle(daten, ziel, HEUTE, finde=lambda *a: pytest.fail('AbgelaufenerFahrplan'))
    assert result['fahrplan_ungueltig'] == 1 and not daten.zeiten


def _feed_mit_stops(tmp_path, zeilen):
    ziel = tmp_path / 'f2.zip'
    with zipfile.ZipFile(ziel, 'w') as z:
        for datei in (Path(__file__).parent / 'fixtures/gtfs_mini').iterdir():
            text = datei.read_text(encoding='utf-8')
            if datei.name == 'stops.txt':
                text = 'stop_id,stop_name,stop_lat,stop_lon,location_type\n' + ''.join(
                    r.strip() + ',\n' for r in text.splitlines()[1:]) + zeilen
            z.writestr(datei.name, text)
    return ziel


def test_katalog_ignoriert_bahnhofs_und_eingangszeilen(tmp_path):
    f = _feed_mit_stops(tmp_path, 'P1,Parent Bahnhof,48.1,11.5,1\nE1,Eingang,48.1,11.5,2\nH1,Halt,48.1,11.5,0\n')
    with zipfile.ZipFile(f) as z:
        ids = {r['id'] for r in p._stopps(z)}
    assert 'H1' in ids and 'S1' in ids and not ({'P1', 'E1'} & ids)


def test_unbedienter_start_nutzt_fussweg_zu_nachbarhalt(tmp_path):
    f = _feed_mit_stops(tmp_path, 'S8,Start Steig 2,48.1013,11.5,0\n')  # ~145 m von S1, ohne Fahrten
    daten = DB()
    daten.daten['starts'][0].update(haltestelle_id='S8', lat=48.1013)
    p.rechne_alle(daten, f, HEUTE)
    assert 20 < daten.zeiten[0]['minuten'] <= 25 and daten.zeiten[0]['umstiege'] == 0


def _h(id, name='Markt', ort='München', lat=48.0010, lon=11.0010):
    return {'id': id, 'name': name, 'ort': ort, 'lat': lat, 'lon': lon}


def test_zusammenfassen_wie_migration_051():
    stops = [
        _h('b0', 'Markt'), _h('a1', 'Markt', lat=48.0020, lon=11.0020),  # G1: kleinere ID
        _h('c1', 'Platz'), _h('d0', 'Platz', lat=48.0020, lon=11.0020),  # G2: benutzte ID bleibt
        _h('e1', 'Ring', 'Augsburg'), _h('e2', 'Ring', 'Ulm'),  # G3: anderer Ort
        _h('f1', 'Tor'), _h('f2', 'Tor', lat=48.0110), _h('f3', 'Tor', lon=11.0110),  # G4: andere Zellen
        _h('h2', 'Bahnhof', None), _h('h1', 'Bahnhof', '', 48.0020, 11.0020),  # G5: None wie ''
        _h('i0', 'Allee'), _h('i1', 'Allee'), _h('i2', 'Allee'),  # G6: zwei benutzte bleiben
        _h('a9', 'Weg'), _h('Z9', 'Weg'),  # G7: Bytereihenfolge
    ]
    ids = {z['id'] for z in p.zusammenfassen(stops, {'d0', 'i1', 'i2'})}
    assert ids == {'Z9', 'a1', 'd0', 'e1', 'e2', 'f1', 'f2', 'f3', 'h1', 'i1', 'i2'}


def test_katalog_wird_zusammengefasst_geschrieben_gruppen_bekommen_alle(feed, monkeypatch):
    daten, gesehen = DB(), []
    echt = p._gruppen
    monkeypatch.setattr(p, '_gruppen', lambda stops, starts: gesehen.append(len(stops)) or echt(stops, starts))
    monkeypatch.setattr(p, 'zusammenfassen', lambda stops, behalten: stops[:1])
    p.rechne_alle(daten, feed, HEUTE)
    assert len(daten.katalog) == 1 and gesehen[0] > 1
    daten.katalog = []
    p.aktualisiere_haltestellen(daten, feed)
    assert len(daten.katalog) == 1
