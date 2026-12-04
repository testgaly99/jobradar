import json
from datetime import date
from pathlib import Path

from scraper import db, digest, telegram
from scraper.erinnerungen_faellig import (antwortfrist_faellig, beworben_seit, faellig_eintraege,
                                          faellig_text, nachfass_faellig)
from scraper.fehler import DatenbankFehler

FAELLE = json.loads((Path(__file__).parent / 'fixtures' / 'erinnerungen.json').read_text(encoding='utf-8'))


def test_gemeinsame_fixture_digest():
    assert len(FAELLE) >= 10
    for f in FAELLE:
        b = f['bewerbung']
        a = {**b, 'beworben_seit': beworben_seit(b['ereignisse'], b['beworben_am'])}
        heute = date.fromisoformat(f['heute'])
        assert {'nachfassen': nachfass_faellig(a, f['einstellung'], heute),
                'antwortfrist': antwortfrist_faellig(a, heute)} == f['erwartet_digest'], f['name']


def test_text_fristtag_und_leer():
    assert faellig_text([]) == ''
    t = faellig_text([{'art': 'antwortfrist', 'firma': 'Acme', 'titel': 'Analyst', 'datum': '2026-12-03'},
                      {'art': 'nachfassen', 'firma': 'Beta', 'titel': 'Dev', 'datum': '2026-12-03'}])
    assert t.startswith('Fällig heute:')
    assert 'Heute Antwortfrist: Acme' in t
    assert 'Nachfassen: Beta – Dev' in t


def test_eintraege_nur_heute_fällige():
    a = {'id': 'x', 'firma': 'F', 'titel': 'T', 'status': 'beworben', 'beworben_am': '2026-11-03', 'ereignisse': [],
         'nachfass_erledigt_am': None, 'angebot_antwort_bis': None}
    assert [e['art'] for e in faellig_eintraege([a], None, date(2026, 12, 3))] == ['nachfassen']
    assert faellig_eintraege([a], None, date(2026, 12, 4)) == []


def _admins(monkeypatch, daten):
    monkeypatch.setenv('SEITE_URL', 'https://example.invalid')
    monkeypatch.delenv('GITHUB_RUN_ID', raising=False)  # auf GitHub gesetzt: main() prüft sonst die Lauf-Zuordnung
    monkeypatch.setattr(db, 'letzte_laeufe', lambda n: [{'stand': '2026-12-03'}, {'stand': '2026-12-02'}], raising=False)
    monkeypatch.setattr(db, 'admin_ids', lambda: [{'user_id': 'a', 'telegram_chat_id': 'chat-a'},
                                                  {'user_id': 'b', 'telegram_chat_id': 'chat-b'}], raising=False)
    monkeypatch.setattr(db, 'digest_fenster', lambda o, i: {'ab': i, 'gesendet_ids': []}, raising=False)
    monkeypatch.setattr(db, 'digest_erfolg', lambda o, ids, ab: None, raising=False)
    monkeypatch.setattr(db, 'neue_stellen_seit', lambda d: [], raising=False)
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda o: set(), raising=False)
    monkeypatch.setattr(db, 'erinnerungs_daten', daten, raising=False)
    sends = []
    monkeypatch.setattr(telegram, 'sende', lambda text, **kw: sends.append((text, kw['chat'])) or True)
    return sends


def bew(firma, **k):
    return {'id': firma, 'firma': firma, 'titel': 'Stelle', 'status': 'beworben', 'beworben_am': '2026-11-03', 'ereignisse': [],
            'nachfass_erledigt_am': None, 'angebot_antwort_bis': None, **k}


def test_zwei_admins_nichts_im_falschen_chat(monkeypatch):
    daten = {'a': (None, [bew('NurA')]), 'b': ({'nachfass_an': True, 'nachfass_tage': 30}, [bew('NurB', status='angebot', angebot_antwort_bis='2026-12-03')])}
    sends = _admins(monkeypatch, lambda owner: daten[owner])
    assert digest.main('2026-12-03') == 0
    assert sorted(c for _, c in sends) == ['chat-a', 'chat-b']
    for text, chat in sends:
        assert ('NurA' in text) == (chat == 'chat-a') and ('NurB' in text) == (chat == 'chat-b')
    assert 'Heute Antwortfrist: NurB' in dict((c, t) for t, c in sends)['chat-b']


def test_einstellungszeile_fehlt_standard_30(monkeypatch):
    sends = _admins(monkeypatch, lambda owner: (None, [bew('F')]) if owner == 'a' else (None, []))
    digest.main('2026-12-03')
    assert [c for _, c in sends] == ['chat-a'] and 'Nachfassen: F' in sends[0][0]


def test_migration_032_fehlt_kein_absturz_kein_abschnitt(monkeypatch, capsys):
    sends = _admins(monkeypatch, lambda owner: None)
    monkeypatch.setattr(db, 'neue_stellen_seit', lambda d: [{'unternehmen': 'A', 'titel': 'T', 'id': 'A:1'}], raising=False)
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda o: {'A'}, raising=False)
    monkeypatch.setattr(db, 'wunsch_und_stichwoerter', lambda o: ({'A'}, []), raising=False)
    assert digest.main('2026-12-03') == 0
    assert len(sends) == 2 and all('Fällig' not in t for t, _ in sends)
    assert 'Migration 032' in capsys.readouterr().out


def test_db_erinnerungs_daten_ohne_migration_ist_none(monkeypatch):
    def fehler(method, pfad, **kw):
        raise DatenbankFehler(method, pfad, 400, '42703')
    monkeypatch.setattr(db, '_req', fehler)
    assert db.erinnerungs_daten('a') is None


def test_db_erinnerungs_daten_filtert_auf_besitzer(monkeypatch):
    aufrufe = []
    def req(method, pfad, **kw):
        aufrufe.append((pfad, kw['params']))
        return {'applications': [{'id': 'x', 'status': 'beworben'}], 'application_events': [{'application_id': 'x', 'datum': '2026-11-03T08:00:00+00:00', 'neuer_status': 'beworben'}],
                'erinnerung_einstellungen': []}[pfad]
    monkeypatch.setattr(db, '_req', req)
    einstellung, apps = db.erinnerungs_daten('a')
    assert einstellung is None and apps[0]['ereignisse'][0]['neuer_status'] == 'beworben'
    assert all(p.get('owner_id') == 'eq.a' for _, p in aufrufe)


def test_ladefehler_der_erinnerungen_verhindert_neue_stellen_nicht(monkeypatch):
    def kaputt(owner):
        raise RuntimeError('x')
    sends = _admins(monkeypatch, kaputt)
    monkeypatch.setattr(db, 'neue_stellen_seit', lambda d: [{'unternehmen': 'A', 'titel': 'T', 'id': 'A:1'}], raising=False)
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda o: {'A'}, raising=False)
    monkeypatch.setattr(db, 'wunsch_und_stichwoerter', lambda o: ({'A'}, []), raising=False)
    digest.main('2026-12-03')
    assert len(sends) == 2
