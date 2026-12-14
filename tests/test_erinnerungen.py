from datetime import date
from types import SimpleNamespace

from scraper import erinnerungen


def test_offline_nur_laufend_und_noch_nicht_gemeldet():
    app = {'id': 'a', 'status': 'beworben', 'job': {'status': 'geschlossen', 'zuletzt_gesehen': '2026-07-14T12:00:00+00:00'}}
    assert erinnerungen.offline_meldungen([app]) == [app]
    for patch in [{'status': 'gemerkt'}, {'status': 'abgeschlossen'}, {'offline_gemeldet': '2026-07-14'}, {'job': None}, {'job': {'status': 'offen'}}]:
        assert erinnerungen.offline_meldungen([{**app, **patch}]) == []


def test_handquelle_einmal_bis_neue_ausgabe_und_monatsende():
    quellen = [{'liste_id': 'eic', 'rhythmus_monate': '12', 'anleitung': 'Konto → Ranglisten'}]
    heute = date(2026, 12, 6)
    assert erinnerungen.hand_faellig(quellen, {'eic': date(2025, 11, 6)}, {}, heute) == ['eic']
    assert erinnerungen.hand_faellig(quellen, {'eic': date(2025, 11, 6)}, {'eic': heute}, heute) == []
    assert erinnerungen.hand_faellig(quellen, {'eic': date(2026, 1, 1)}, {}, heute) == []
    assert erinnerungen.hand_faellig(quellen, {}, {}, heute) == ['eic']
    assert erinnerungen.hand_faellig(quellen, {}, {'eic': heute}, heute) == []
    assert erinnerungen.hand_faellig(quellen, {'eic': date(2024, 2, 29)}, {}, date(2025, 2, 28)) == ['eic']


def test_versand_nur_eigener_chat_marke_nur_nach_erfolg(monkeypatch, capsys):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    app = {'id': 'a', 'firma': 'Beispiel', 'titel': 'Analyse', 'status': 'beworben',
           'job': {'status': 'geschlossen', 'zuletzt_gesehen': '2026-12-01'}}
    marks, sends, source_marks = [], [], []
    class Store:
        def __init__(self, owner): self.owner = owner
        def offline_applications(self): return [] if marks else [app]
        def mark_offline(self, id, datum): marks.append((self.owner, id, datum))
    def lesen(table, params):
        if table == 'ranking_ausgaben': return [{'liste_id': 'eic', 'veroeffentlicht_am': '2026-01-01'}]
        if table == 'hand_quelle_gemeldet': return []
        raise AssertionError(table)
    db = SimpleNamespace(admin_ids=lambda: [{'user_id': 'konto-a', 'telegram_chat_id': 'chat-a'},
                                            {'user_id': 'konto-b', 'telegram_chat_id': None}],
                         _alle_zeilen=lesen, _req=lambda *a, **k: source_marks.append((a, k)))
    def sende(text, **kw): sends.append((text, kw)); return len(sends) > 1
    erinnerungen.main(db_module=db, store_factory=Store, sende=sende, heute=date(2026, 12, 6))
    assert marks == []
    erinnerungen.main(db_module=db, store_factory=Store, sende=sende, heute=date(2026, 12, 6))
    erinnerungen.main(db_module=db, store_factory=Store, sende=sende, heute=date(2026, 12, 6))
    assert marks == [('konto-a', 'a', '2026-12-01')]
    assert all(kw == {'chat': 'chat-a'} for _, kw in sends)
    assert sends[0][0] == 'Anzeige offline: Beispiel (Analyse) seit 01.12.: https://app.example/bewerbungen?id=a'
    assert 'Beispiel' not in capsys.readouterr().out
