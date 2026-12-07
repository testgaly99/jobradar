"""Korrigierte Quellen ohne 30-Tage-Wartezeit erneut versuchen; alles offline."""
import csv
from datetime import date
from types import SimpleNamespace
import pytest

from scraper import einrichtung as e
from scraper.companies import lade_unternehmen
from scraper.ranglisten_holen import schreibe_firmen, schreibe_json


def vorbereiten(tmp_path, monkeypatch, status='offen', careers_url=''):
    heute = date.today()
    firma = dict(name='Testfirma', website='https://alt.example', careers_url=careers_url, status=status,
                 aktiv='ja' if status == 'aktiv' else 'nein', status_grund='Karriereseite nicht gefunden',
                 quellen=['offene-testquelle'], wikidata_id='Q123')
    schreibe_firmen(tmp_path / 'companies.csv', [firma])
    schreibe_json(tmp_path / 'einrichtung_stand.json', {'Testfirma': {'datum': heute.isoformat(), 'suche': e.SUCHVERSION}})
    gesehen = []
    monkeypatch.setattr(e, 'richte_ein', lambda f: gesehen.append(dict(f)) or dict(f))
    return gesehen


def korrekturen(tmp_path, rows):
    with (tmp_path / 'firmen_korrekturen.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['name', 'feld', 'wert', 'quelle'])
        writer.writerows(rows)


def lauf(tmp_path):
    return e.lauf(tmp_path, mit_db=False, finden=lambda namen: {})


def test_neue_karriereseite_wird_sofort_und_nur_einmal_erneut_versucht(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch)
    korrekturen(tmp_path, [['Testfirma', 'careers_url', 'https://neu.example/jobs', 'Testfundstelle']])
    assert lauf(tmp_path)['bearbeitet'] == 1
    assert gesehen[0]['careers_url'] == 'https://neu.example/jobs'
    assert gesehen[0]['quellen'] == ['offene-testquelle'] and gesehen[0]['wikidata_id'] == 'Q123'
    assert lauf(tmp_path)['bearbeitet'] == 0
    assert len(gesehen) == 1
    assert lade_unternehmen(tmp_path / 'companies.csv')[0]['quellen'] == ['offene-testquelle']


def test_geaenderte_website_wird_noch_am_selben_tag_erneut_versucht(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch)
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://eins.example', 'Quelle A']])
    lauf(tmp_path)
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://zwei.example', 'Quelle B']])
    assert lauf(tmp_path)['bearbeitet'] == 1
    assert [f['website'] for f in gesehen] == ['https://eins.example', 'https://zwei.example']


def test_quellenhinweis_und_metadaten_loesen_keine_abrufschleife_aus(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch)
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://neu.example', 'Quelle A']])
    lauf(tmp_path)
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://neu.example', 'Quelle B'],
                          ['Testfirma', 'groesse_klasse', '1000+', 'Quelle C']])
    assert lauf(tmp_path)['bearbeitet'] == 0 and len(gesehen) == 1


def test_aktive_firmen_und_firmen_ohne_quellenkorrektur_bleiben_unberuehrt(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch, status='aktiv')
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://neu.example', 'Quelle A']])
    assert lauf(tmp_path)['bearbeitet'] == 0 and not gesehen
    vorbereiten(tmp_path, monkeypatch)
    korrekturen(tmp_path, [['Testfirma', 'groesse_klasse', '1000+', 'Quelle B']])
    assert lauf(tmp_path)['bearbeitet'] == 0


def test_letzter_wert_je_feld_und_reihenfolge_der_korrekturen(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch)
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://alt.example', 'A'],
                          ['Testfirma', 'website', 'https://neu.example', 'B'],
                          ['Testfirma', 'careers_url', 'https://neu.example/jobs', 'C']])
    lauf(tmp_path)
    korrekturen(tmp_path, [['Testfirma', 'careers_url', 'https://neu.example/jobs', 'C'],
                          ['Testfirma', 'website', 'https://neu.example', 'B']])
    assert lauf(tmp_path)['bearbeitet'] == 0 and len(gesehen) == 1


def test_neue_website_schlaegt_alte_karriereseite_aber_explizite_karriereseite_hat_vorrang(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch, careers_url='https://veraltet.example/jobs')
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://neu.example', 'A']])
    lauf(tmp_path)
    assert gesehen[0]['website'] == 'https://neu.example' and not gesehen[0]['careers_url']
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://neu.example', 'A'],
                          ['Testfirma', 'careers_url', 'https://explizit.example/jobs', 'B']])
    lauf(tmp_path)
    assert gesehen[-1]['careers_url'] == 'https://explizit.example/jobs'


def test_manuelles_portal_wird_tatsaechlich_geprueft_bevor_es_aktiv_wird(tmp_path, monkeypatch):
    original = e.richte_ein
    vorbereiten(tmp_path, monkeypatch, careers_url='https://boards.greenhouse.io/altfirma')
    monkeypatch.setattr(e, 'richte_ein', original)
    probes = []
    monkeypatch.setattr(e, 'ADAPTER', {'greenhouse': lambda ident: probes.append(ident) or [
        {'titel': 'Engineer', 'ort': 'Berlin', 'remote': False}]})
    korrekturen(tmp_path, [['Testfirma', 'ats_typ', 'greenhouse', 'A'], ['Testfirma', 'ats_id', 'neufirma', 'A']])
    lauf(tmp_path)
    assert probes == ['neufirma']
    ergebnis = lade_unternehmen(tmp_path / 'companies.csv')[0]
    assert ergebnis['ats_id'] == 'neufirma' and ergebnis['status'] == 'aktiv'


def test_fehlgeschlagene_probe_des_korrigierten_portals_wird_nicht_aktiv(tmp_path, monkeypatch):
    original = e.richte_ein
    vorbereiten(tmp_path, monkeypatch, careers_url='https://boards.greenhouse.io/altfirma')
    monkeypatch.setattr(e, 'richte_ein', original)
    monkeypatch.setattr(e, 'ADAPTER', {'greenhouse': lambda ident: [] if ident == 'neufirma' else [
        {'titel': 'Engineer', 'ort': 'Berlin', 'remote': False}]})
    korrekturen(tmp_path, [['Testfirma', 'ats_typ', 'greenhouse', 'A'], ['Testfirma', 'ats_id', 'neufirma', 'A']])
    lauf(tmp_path)
    ergebnis = lade_unternehmen(tmp_path / 'companies.csv')[0]
    assert ergebnis['aktiv'] == 'nein' and ergebnis['status'] != 'aktiv'


def test_korrigierte_portal_id_behaelt_bekannten_typ_auch_ohne_neuen_portalfund(tmp_path, monkeypatch):
    original = e.richte_ein
    vorbereiten(tmp_path, monkeypatch, careers_url='https://veraltet.example/jobs')
    firmen = lade_unternehmen(tmp_path / 'companies.csv')
    firmen[0].update(ats_typ='greenhouse', ats_id='altfirma')
    schreibe_firmen(tmp_path / 'companies.csv', firmen)
    monkeypatch.setattr(e, 'richte_ein', original)
    monkeypatch.setattr(e.http, 'hole', lambda url: SimpleNamespace(text='<p>Kein Portal mehr verlinkt</p>'))
    probes = []
    monkeypatch.setattr(e, 'ADAPTER', {'greenhouse': lambda ident: probes.append(ident) or [
        {'titel': 'Engineer', 'ort': 'Berlin', 'remote': False}]})
    korrekturen(tmp_path, [['Testfirma', 'ats_id', 'neufirma', 'A']])
    lauf(tmp_path)
    assert probes == ['neufirma']
    ergebnis = lade_unternehmen(tmp_path / 'companies.csv')[0]
    assert ergebnis['ats_typ'] == 'greenhouse' and ergebnis['status'] == 'aktiv'


@pytest.mark.parametrize('eintrag', [42, ['kaputter Stand']])
def test_unbrauchbarer_fortschrittsstand_blockiert_neue_korrektur_nicht(eintrag):
    assert e.faellig({'status': 'offen'}, eintrag, date.today(), korrektur_hash='neu')


def test_korrektur_nach_sperre_wird_abgerufen_nur_der_alte_host_bleibt_gesperrt(tmp_path, monkeypatch):
    gesehen = vorbereiten(tmp_path, monkeypatch)
    firma = lade_unternehmen(tmp_path / 'companies.csv')[0]
    schreibe_firmen(tmp_path / 'companies.csv', [dict(firma, status_grund='lehnt Abruf ab (403)')])
    korrekturen(tmp_path, [['Testfirma', 'website', 'https://neu.example', 'Quelle A']])
    assert lauf(tmp_path)['bearbeitet'] == 1
    assert e.sperrhosts(gesehen[0]) == {'alt.example'}
    assert e.hostname(gesehen[0]['website']) not in e.sperrhosts(gesehen[0])
