"""Ausgang der Einrichtung: eine Zeitzahl, Logzeilen je Phase, ungepuffertes Log (Paket 6)."""
import functools
import types
from pathlib import Path

import requests
import yaml

from scraper import db, einrichtung, http
from scraper.ranglisten_holen import schreibe_firmen
from tests.test_lauf_ausgang import _db_fehler

ROOT = Path(__file__).resolve().parent.parent


def test_budget_ist_die_eine_zahl_aus_dem_steckbrief():
    sb = yaml.safe_load((ROOT / 'docs/laeufe.yml').read_text(encoding='utf-8'))
    assert einrichtung.BUDGET_MIN == sb['einrichtung']['grenzen']['budget_min']
    assert einrichtung.BUDGET_S == einrichtung.BUDGET_MIN * 60


def test_logzeilen_je_phase_ohne_namen(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)
    schreibe_firmen(tmp_path / 'companies.csv', [dict(name='Geheim Beispiel AG', website='https://beispiel.example', status='offen', quellen=['dax'])])
    einrichtung.lauf(tmp_path, mit_db=False, finden=lambda n: {})
    aus = capsys.readouterr().out
    assert 'Einrichtung öffentlich: Websites-Schritt fertig nach 0 min' in aus
    assert 'Einrichtung öffentlich: Firmen beendet nach 0 min' in aus
    assert 'Geheim' not in aus


def test_schritt_ungepuffert():
    sb = yaml.safe_load((ROOT / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8'))
    schritt = next(s for s in sb['jobs']['einrichtung']['steps'] if s.get('name') == 'Firmen einrichten')
    assert schritt['env']['PYTHONUNBUFFERED'] == '1'


def test_private_logzeilen_wortgleich():
    import io
    import time
    aus = io.StringIO()
    for was in ('privat: Websites-Schritt fertig', 'privat: private Firmen beendet'):
        einrichtung._zeit(time.monotonic(), was, aus)
    assert aus.getvalue() == ('Einrichtung privat: Websites-Schritt fertig nach 0 min\n'
                              'Einrichtung privat: private Firmen beendet nach 0 min\n')


# --- Laufstand und Fangstellen (Task 2): fremder Ausfall ↔ eigener Fehler ---

def _firma(name, status):
    return dict(name=name, website='https://beispiel.example', status=status, quellen=['dax'])


def _http_fehler(status):
    r = requests.Response()
    r.status_code = status
    return requests.HTTPError(response=r)


# ausfall("wikidata", "5xx")
def test_wikidata_503_ist_fremd(monkeypatch):
    einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
    echt = einrichtung._websites.websites_zu_namen
    monkeypatch.setattr(einrichtung._websites, 'websites_zu_namen',
                        functools.partial(echt, holen=lambda u: (_ for _ in ()).throw(_http_fehler(503)), schlafen=lambda _: None))
    assert einrichtung.websites_ergaenzen([dict(name='Geheim AG', status='offen')]) == 0
    assert einrichtung.LAUFSTAND['fremd'] == ['Websites öffentlich: Wikidata-Pakete verworfen']
    assert einrichtung.LAUFSTAND['eigene'] == []


# ausfall("wikidata", "zeitueberschreitung")
def test_wikidata_timeout_ist_fremd(monkeypatch):
    einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
    echt = einrichtung._websites.websites_zu_namen
    monkeypatch.setattr(einrichtung._websites, 'websites_zu_namen',
                        functools.partial(echt, holen=lambda u: (_ for _ in ()).throw(requests.ReadTimeout()), schlafen=lambda _: None))
    assert einrichtung.websites_ergaenzen([dict(name='Geheim AG', status='offen')]) == 0
    assert einrichtung.LAUFSTAND['fremd'] == ['Websites öffentlich: Wikidata-Pakete verworfen']
    assert einrichtung.LAUFSTAND['eigene'] == []


def test_wikidata_eigener_fehler_im_paket_ist_eigene(monkeypatch):
    einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
    echt = einrichtung._websites.websites_zu_namen
    antwort = lambda u: types.SimpleNamespace(content=b'{}')  # 200, aber Form geändert: results fehlt
    monkeypatch.setattr(einrichtung._websites, 'websites_zu_namen', functools.partial(echt, holen=antwort, schlafen=lambda s: None))
    assert einrichtung.websites_ergaenzen([dict(name='Geheim AG', status='offen')]) == 0
    assert len(einrichtung.LAUFSTAND['eigene']) == 1 and isinstance(einrichtung.LAUFSTAND['eigene'][0], KeyError)


def test_frist_im_websites_schritt_ist_kein_ausfall():
    einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
    def finden(namen):
        raise http.FristAbgelaufen()
    assert einrichtung.websites_ergaenzen([dict(name='Geheim AG', status='offen')], finden) == 0
    assert einrichtung.LAUFSTAND['fremd'] == [] and einrichtung.LAUFSTAND['eigene'] == []


def test_eigener_fehler_im_websites_schritt_ist_eigene():
    einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
    assert einrichtung.websites_ergaenzen([dict(name='Geheim AG', status='offen')], lambda n: {}['x']) == 0
    assert len(einrichtung.LAUFSTAND['eigene']) == 1 and einrichtung.LAUFSTAND['fremd'] == []


def _mit_db(monkeypatch, namen=('Beispiel AG',)):
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'oeffentliche_firmennamen', lambda: set(namen))
    monkeypatch.setattr(db, 'suchstaende', lambda: {})
    monkeypatch.setattr(db, 'db_firmen', lambda *a, **k: [])
    monkeypatch.setattr(db, 'letzte_laeufe', lambda *a, **k: [])
    monkeypatch.setattr(db, 'lade_firmen_gesundheit', lambda: [])
    monkeypatch.setattr(db, 'firmen_diagnosen', lambda: {})


def test_selbstheilung_privat_eigener_fehler_wird_nicht_verschluckt(tmp_path, monkeypatch, capsys):
    _mit_db(monkeypatch)
    def kaputt():
        raise KeyError('Geheim AG')
    monkeypatch.setattr(db, 'lade_firmen_gesundheit', kaputt)
    schreibe_firmen(tmp_path / 'companies.csv', [_firma('Beispiel AG', 'aktiv')])
    einrichtung.lauf(tmp_path, finden=lambda n: {})
    assert len(einrichtung.LAUFSTAND['eigene']) == 1
    assert 'Geheim' not in capsys.readouterr().out
    assert (tmp_path / 'karriereseite_nicht_gefunden.md').exists()  # der Lauf ging weiter


def test_diagnosen_am_ende_fremd_bericht_trotzdem(tmp_path, monkeypatch):
    _mit_db(monkeypatch)
    fehler = _db_fehler(monkeypatch, status=503, code='PGRST000')
    def kaputt():
        raise fehler
    monkeypatch.setattr(db, 'firmen_diagnosen', kaputt)
    schreibe_firmen(tmp_path / 'companies.csv', [_firma('Beispiel AG', 'aktiv')])
    einrichtung.lauf(tmp_path, finden=lambda n: {})
    assert (tmp_path / 'karriereseite_nicht_gefunden.md').exists()
    assert len(einrichtung.LAUFSTAND['fremd']) == 1
    assert einrichtung.LAUFSTAND['fremd'][0].startswith('Diagnosen: DatenbankFehler:')
    assert '503' in einrichtung.LAUFSTAND['fremd'][0]
    assert einrichtung.LAUFSTAND['eigene'] == []


def test_laufstand_zaehlt_und_wird_zurueckgesetzt(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)
    monkeypatch.setattr(einrichtung, 'richte_ein', lambda f, **k: dict(f, status='aktiv'))
    schreibe_firmen(tmp_path / 'companies.csv', [_firma('A AG', 'offen'), _firma('B AG', 'offen')])
    einrichtung.lauf(tmp_path, mit_db=False, finden=lambda n: {})
    assert einrichtung.LAUFSTAND['oeffentlich'] == 2 and einrichtung.LAUFSTAND['arbeit_oeffentlich'] is True
    einrichtung.lauf(tmp_path, mit_db=False, finden=lambda n: {})  # nun alle aktiv: nichts fällig
    assert einrichtung.LAUFSTAND['oeffentlich'] == 0
    assert einrichtung.LAUFSTAND['arbeit_oeffentlich'] is False and einrichtung.LAUFSTAND['arbeit_privat'] is False
    assert einrichtung.LAUFSTAND['privat'] == 0
