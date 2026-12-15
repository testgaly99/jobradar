"""Ausgang der Einrichtung: eine Zeitzahl, Logzeilen je Phase, ungepuffertes Log (Paket 6)."""
import functools
from datetime import date, timedelta
import types
from pathlib import Path

import pytest
import requests
import yaml

from scraper import db, einrichtung, http, lauf as lauf_regel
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
    monkeypatch.setattr(db, 'listen_je_firma', lambda: {})


def test_selbstheilung_privat_eigener_fehler_wird_nicht_verschluckt(tmp_path, monkeypatch, capsys):
    _mit_db(monkeypatch)
    name = 'Geheim AG'
    def kaputt():
        raise KeyError(name)
    monkeypatch.setattr(db, 'lade_firmen_gesundheit', kaputt)
    schreibe_firmen(tmp_path / 'companies.csv', [_firma('Beispiel AG', 'aktiv')])
    einrichtung.lauf(tmp_path, finden=lambda n: {})
    assert len(einrichtung.LAUFSTAND['eigene']) == 1 and isinstance(einrichtung.LAUFSTAND['eigene'][0], KeyError)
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


# --- Ergebnisregel main() (Task 3) ---

@pytest.fixture(autouse=True)
def _umgebung(tmp_path, monkeypatch):
    monkeypatch.setenv('GITHUB_OUTPUT', str(tmp_path / 'out'))
    monkeypatch.setenv('GITHUB_STEP_SUMMARY', str(tmp_path / 'summary'))
    monkeypatch.delenv('EINRICHTUNG_BERICHT', raising=False)
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)
    (tmp_path / 'data').mkdir()
    monkeypatch.chdir(tmp_path)  # main() liest und schreibt 'data' relativ: nie ins echte data/


def _notiz(tmp_path):
    p = tmp_path / 'summary'
    return p.read_text(encoding='utf-8') if p.exists() else ''


def _ausgang(tmp_path):
    return (tmp_path / 'out').read_text(encoding='utf-8').strip()


def test_nichts_faellig_ist_vollstaendig(tmp_path, monkeypatch, capsys):
    _mit_db(monkeypatch)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('A AG', 'aktiv')])
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 0
    assert _ausgang(tmp_path) == 'ausgang=vollstaendig'
    assert 'ERGEBNIS einrichtung vollstaendig 0' in capsys.readouterr().out
    assert gesendet == []


# ausfall("supabase", "5xx")
def test_db_5xx_mitten_im_lauf_ist_teilweise(tmp_path, monkeypatch, capsys):
    _mit_db(monkeypatch)
    fehler = _db_fehler(monkeypatch, status=503, code='PGRST000')
    def kaputt(*a, **k):
        raise fehler
    monkeypatch.setattr(einrichtung, 'richte_ein', lambda f, **k: dict(f, status='aktiv'))
    monkeypatch.setattr(einrichtung, '_diagnose_speichern', kaputt)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('Geheim AG', 'offen')])
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 0
    assert _ausgang(tmp_path) == 'ausgang=teilweise'
    assert 'DatenbankFehler' in _notiz(tmp_path) and 'Geheim' not in _notiz(tmp_path) + capsys.readouterr().out
    assert gesendet == []


# ausfall("supabase", "verbindung")
def test_db_verbindung_mitten_im_lauf_ist_teilweise(tmp_path, monkeypatch, capsys):
    _mit_db(monkeypatch)
    fehler = _db_fehler(monkeypatch, wirft=requests.ConnectionError())
    def kaputt(*a, **k):
        raise fehler
    monkeypatch.setattr(einrichtung, 'richte_ein', lambda f, **k: dict(f, status='aktiv'))
    monkeypatch.setattr(einrichtung, '_diagnose_speichern', kaputt)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('Geheim AG', 'offen')])
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 0
    assert _ausgang(tmp_path) == 'ausgang=teilweise'
    assert 'ConnectionError' in _notiz(tmp_path) and 'Geheim' not in _notiz(tmp_path) + capsys.readouterr().out
    assert gesendet == []


# ausfall("supabase", "verbindung")
def test_db_weg_am_start_ist_rot(tmp_path, monkeypatch):
    fehler = _db_fehler(monkeypatch, wirft=requests.ConnectionError())
    assert fehler.ursache == 'ConnectionError'
    def kaputt():
        raise fehler
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'oeffentliche_firmennamen', kaputt)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('A AG', 'offen')])
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 1
    assert _ausgang(tmp_path) == 'ausgang=handlungsbedarf'
    assert 'Mindestergebnis verfehlt' in _notiz(tmp_path)
    assert gesendet == []


# ausfall("supabase", "zugang")
def test_db_401_ist_rot_mit_telegram(tmp_path, monkeypatch):
    fehler = _db_fehler(monkeypatch, status=401, code='PGRST301')
    def kaputt():
        raise fehler
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'oeffentliche_firmennamen', kaputt)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('A AG', 'offen')])
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 1
    assert len(gesendet) == 1 and 'Geheim' not in gesendet[0]


# ausfall("supabase", "zugang")
def test_db_401_beim_speichern_ist_rot_mit_telegram(tmp_path, monkeypatch):
    _mit_db(monkeypatch)
    fehler = _db_fehler(monkeypatch, status=401, code='PGRST301')
    def kaputt(*a, **k):
        raise fehler
    monkeypatch.setattr(db, 'db_firmen', lambda *a, **k: [dict(name='Geheim AG', website='https://beispiel.example')])
    monkeypatch.setattr(einrichtung, 'richte_ein', lambda f, **k: dict(f, status='aktiv'))
    monkeypatch.setattr(db, 'setze_einrichtung', kaputt)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('A AG', 'aktiv')])
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 1
    assert len(gesendet) == 1 and 'Geheim' not in gesendet[0]


def test_eigener_fehler_privat_ohne_text_im_log(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'oeffentliche_firmennamen', lambda: set())
    monkeypatch.setattr(db, 'suchstaende', lambda: {})
    monkeypatch.setattr(einrichtung, '_db_selbstheilung', lambda: None)
    def kaputt(*a, **k):
        raise KeyError(name)
    name = 'Geheim AG'
    monkeypatch.setattr(einrichtung, '_db_firmen', kaputt)
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('A AG', 'aktiv')])
    assert einrichtung.main(senden=lambda t: None) == 1
    aus = capsys.readouterr()
    assert 'Geheim' not in aus.out + aus.err + _notiz(tmp_path)
    assert 'KeyError' in _notiz(tmp_path)


def test_privat_faellig_aber_nichts_versucht_ist_rot(tmp_path, monkeypatch, capsys):
    _mit_db(monkeypatch)
    monkeypatch.setattr(db, 'db_firmen', lambda *a, **k: [dict(name='Geheim AG', website='https://beispiel.example')])
    uhr = [0]
    monkeypatch.setattr(einrichtung.time, 'monotonic', lambda: uhr[0])
    monkeypatch.setattr(einrichtung, 'websites_ergaenzen', lambda *a, **k: uhr.__setitem__(0, 1000) or 0)  # Budget ist danach verbraucht
    echt = einrichtung.lauf
    monkeypatch.setattr(einrichtung, 'lauf', lambda **k: echt(budget_s=61, **k))
    schreibe_firmen(tmp_path / 'data' / 'companies.csv', [_firma('A AG', 'aktiv')])
    assert einrichtung.main(senden=lambda t: None) == 1
    assert einrichtung.LAUFSTAND['arbeit_privat'] is True and einrichtung.LAUFSTAND['privat'] == 0
    aus = capsys.readouterr().out
    assert 'ERGEBNIS einrichtung handlungsbedarf 0' in aus and 'Geheim' not in aus + _notiz(tmp_path)
    assert 'privat' not in aus.replace('Einrichtung privat:', '')  # keine private Anzahl


def test_budget_80_prozent_nur_notiz(tmp_path, monkeypatch):
    monkeypatch.setattr(einrichtung, 'lauf', lambda **k: einrichtung.LAUFSTAND.update(einrichtung._neuer_stand()) or dict(bearbeitet=0, offen=0, portale={}))
    zeiten = iter([0, 228 * 60])
    monkeypatch.setattr(einrichtung.time, 'monotonic', lambda: next(zeiten))
    assert einrichtung.main(senden=lambda t: None) == 0
    assert _ausgang(tmp_path) == 'ausgang=vollstaendig'
    assert 'Zeitbudget' in _notiz(tmp_path)


def test_teilergebnis_schritt_im_workflow():
    sb = yaml.safe_load((ROOT / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8'))
    schritte = sb['jobs']['einrichtung']['steps']
    namen = [s.get('name') for s in schritte]
    i = namen.index('Firmen einrichten')
    assert schritte[i]['id'] == 'einrichtung'
    assert {'TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID'} <= set(schritte[i]['env'])
    assert schritte[i + 1]['name'] == lauf_regel.TEILERGEBNIS_SCHRITT
    assert schritte[i + 1]['if'] == "${{ !cancelled() && steps.einrichtung.outputs.ausgang == 'teilweise' }}"


def test_budget_vor_privat_ist_nicht_verfehlt(tmp_path, monkeypatch):
    def lauf_attrappe(**k):
        einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
        einrichtung.LAUFSTAND.update(oeffentlich=5, arbeit_oeffentlich=True, arbeit_privat=True, privat=0)  # Budget vor erster privater Firma
        return dict(bearbeitet=5, offen=0, portale={})
    monkeypatch.setattr(einrichtung, 'lauf', lauf_attrappe)
    gesendet = []
    assert einrichtung.main(senden=gesendet.append) == 0
    assert _ausgang(tmp_path) == 'ausgang=vollstaendig' and gesendet == []


def _reihenfolge(monkeypatch, namen, nur_neue, heute, listen=None):
    """Reihenfolge, in der _db_firmen die Firmen einrichtet (Attrappen, kein Netz)."""
    einrichtung.LAUFSTAND.update(einrichtung._neuer_stand())
    gesehen, abgefragt = [], []
    monkeypatch.setattr(db, 'db_firmen', lambda *a, **k: [dict(name=n, website='https://beispiel.example') for n in namen])
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)
    monkeypatch.setattr(db, 'setze_einrichtung', lambda n, f: None)
    def listen_je_firma():
        abgefragt.append(1)
        if isinstance(listen, Exception):
            raise listen
        return listen or {}
    monkeypatch.setattr(db, 'listen_je_firma', listen_je_firma)
    monkeypatch.setattr(einrichtung, 'richte_ein', lambda f: gesehen.append(f['name']) or dict(name=f['name'], status='aktiv'))
    einrichtung._db_firmen(einrichtung.time.monotonic(), 10 ** 6, nur_neue, finden=lambda n: {}, heute=heute)
    assert einrichtung.LAUFSTAND['privat'] == len(namen)
    return gesehen, abgefragt


WOCHEN = [date(2026, 2, 2) + timedelta(weeks=k) for k in range(4)]


def test_sonntag_reihenfolge_wechselt_je_woche(monkeypatch):
    namen = [f'Firma {i}' for i in range(8)]
    erste = [_reihenfolge(monkeypatch, namen, False, w)[0] for w in WOCHEN]
    assert erste[0][0] != erste[1][0]
    assert sorted(n for r in erste for n in r[:2]) == sorted(namen)  # jede Firma einmal im ersten Viertel
    gesehen, abgefragt = _reihenfolge(monkeypatch, namen, True, WOCHEN[1])
    assert gesehen == namen and abgefragt == []


def test_sonntag_listen_prioritaet_zuerst(monkeypatch):
    namen = [f'Firma {i}' for i in range(6)]
    listen = {n: ({'hand-link-6'} if n in ('Firma 2', 'Firma 5') else {'hand-link-17'}) for n in namen}
    reihen = [_reihenfolge(monkeypatch, namen, False, w, listen)[0] for w in WOCHEN[:2]]
    for r in reihen:
        assert set(r[:2]) == {'Firma 2', 'Firma 5'}
    assert reihen[0][:2] != reihen[1][:2] and reihen[0][2:] != reihen[1][2:]


def test_sonntag_ohne_firmen_keine_listenabfrage(monkeypatch):
    gesehen, abgefragt = _reihenfolge(monkeypatch, [], False, WOCHEN[0])
    assert gesehen == [] and abgefragt == []
    assert einrichtung.LAUFSTAND['fremd'] == []


def test_sonntag_reihenfolge_wiederholt_sich_nicht_jaehrlich(monkeypatch):
    namen = [f'Firma {i}' for i in range(8)]
    a = _reihenfolge(monkeypatch, namen, False, date(2026, 2, 8))[0]
    b = _reihenfolge(monkeypatch, namen, False, date(2027, 2, 7))[0]
    assert a != b


# ausfall("supabase", "5xx")
def test_listen_abfrage_fehler_ist_fremd(monkeypatch):
    namen = [f'Firma {i}' for i in range(4)]
    gesehen, _ = _reihenfolge(monkeypatch, namen, False, WOCHEN[0], _db_fehler(monkeypatch, status=503, code="PGRST000"))
    assert sorted(gesehen) == namen
    assert len(einrichtung.LAUFSTAND['fremd']) == 1 and einrichtung.LAUFSTAND['fremd'][0].startswith('Listen: DatenbankFehler')
    assert '503' in einrichtung.LAUFSTAND['fremd'][0] and einrichtung.LAUFSTAND['eigene'] == []


def test_listen_je_firma_sammelt_kennungen(monkeypatch):
    zeilen = [dict(unternehmen='A AG', ranking_ausgaben=dict(liste_id='dax')),
              dict(unternehmen='A AG', ranking_ausgaben=dict(liste_id='hand-link-17')),
              dict(unternehmen='B AG', ranking_ausgaben=dict(liste_id='mdax'))]
    monkeypatch.setattr(db, '_alle_zeilen', lambda t, p: zeilen if t == 'ranking_firmen' else [])
    assert db.listen_je_firma() == {'A AG': {'dax', 'hand-link-17'}, 'B AG': {'mdax'}}
