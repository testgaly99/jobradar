"""Der Google-Speicher muss jede Abfrage an einen Besitzer binden."""
from datetime import datetime, timezone

import pytest

from scraper.google_store import GoogleStore

OWNER = '00000000-0000-4000-8000-000000003801'
APP = '00000000-0000-4000-8000-000000003811'
NOW = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)
CONNECTION = {'token_verschluesselt': 'synthetisches-chiffrat', 'google_sub': 'synthetisch-sub'}


def test_lesen_immer_besitzer_und_laufende_apps(monkeypatch):
    calls = []
    def alle(table, params):
        calls.append((table, params))
        if table == 'applications': return [{'id': APP, 'owner_id': OWNER, 'status': 'beworben'},
            {'id': 'alt', 'owner_id': OWNER, 'status': 'gemerkt', 'helfer_geoeffnet_am': '2026-01-01T10:00:00Z'}]
        return []
    monkeypatch.setattr('scraper.google_store.datenbank._alle_zeilen', alle)
    s = GoogleStore(OWNER, connection=CONNECTION, jetzt=NOW)
    assert [a['id'] for a in s.applications()] == [APP]
    s.pending_mails(); s.interviews(); s.kontakte(APP); s.bekannte_mail_ids()
    assert all(p['owner_id'] == 'eq.'+OWNER for _, p in calls)


def test_schreiben_owner_und_neuverbindung_vergleichen(monkeypatch):
    calls = []
    monkeypatch.setattr('scraper.google_store.datenbank._req', lambda method, table, **kw: calls.append((method, table, kw)) or True)
    s = GoogleStore(OWNER, connection=CONNECTION, jetzt=NOW)
    s.connection_patch({'status': 'unterbrochen'}, expected='synthetisches-chiffrat')
    s.delete_connection(expected='synthetisches-chiffrat')
    s.speichere_domains(APP, ['firma.example'])
    assert all(c[2]['params']['owner_id'] == 'eq.'+OWNER for c in calls[:2])
    assert calls[2][1] == 'rpc/google_lauf_speichern' and calls[2][2]['json']['p_owner'] == OWNER
    assert calls[0][2]['params']['token_verschluesselt'] == 'eq.synthetisches-chiffrat'
    assert calls[1][2]['params']['token_verschluesselt'] == 'eq.synthetisches-chiffrat'
    with pytest.raises(ValueError): s.connection_patch({'owner_id': 'fremd'})


def test_mail_speichern_setzt_eigenen_besitzer_und_ignoriert_dubletten(monkeypatch):
    calls = []
    monkeypatch.setattr('scraper.google_store.datenbank._req', lambda method, table, **kw: calls.append((method, table, kw)) or True)
    s = GoogleStore(OWNER, connection=CONNECTION)
    s.speichere_mail({'gmail_id': 'synthetisch', 'text': 'Test', 'kandidaten': [APP], 'application_id': None})
    assert calls[0][1] == 'rpc/google_lauf_speichern'
    assert calls[0][2]['json']['p_owner'] == OWNER
    assert calls[0][2]['json']['p_token'] == CONNECTION['token_verschluesselt']
    assert calls[0][2]['json']['p_daten']['google_sub'] == CONNECTION['google_sub']
    with pytest.raises(ValueError): s.speichere_mail({'owner_id': 'fremd', 'gmail_id': 'synthetisch'})


def test_importierte_kalender_quellkennungen_besitzergebunden(monkeypatch):
    calls = []
    def alle(table, params):
        calls.append((table, params))
        return [{'nachher': {'quelle_event_id': 'source_event_39'}}, {'nachher': {}}]
    monkeypatch.setattr('scraper.google_store.datenbank._alle_zeilen', alle)
    assert GoogleStore(OWNER).ignored_calendar_events() == {'source_event_39'}
    assert calls[0][1]['owner_id'] == 'eq.'+OWNER
    assert 'rueckgaengig_am' not in calls[0][1]  # auch noch nicht rückgängig gemachte Importe


def test_einladung_ohne_neuen_termin_nutzt_keine_alte_runde(monkeypatch):
    def alle(table, params):
        if table == 'applications': return [{'id': APP, 'owner_id': OWNER, 'firma': 'Testfirma', 'titel': 'Teststelle'}]
        if table == 'interviews': return [{'id': 'alt', 'application_id': APP, 'datum': '2026-01-15T10:00:00Z'}]
        if table == 'bewerbung_mails': return [{'id': 'mail', 'application_id': APP, 'art': 'einladung'}]
        return []
    monkeypatch.setattr('scraper.google_store.datenbank._alle_zeilen', alle)
    assert GoogleStore(OWNER).pending_notifications()[0]['interview_datum'] is None


def test_postfach_namespace_und_veralteter_schreiblauf(monkeypatch):
    calls = []
    def alle(table, params):
        calls.append((table, params))
        return [{'gmail_id': 'synthetisch'}]
    monkeypatch.setattr('scraper.google_store.datenbank._alle_zeilen', alle)
    s = GoogleStore(OWNER, connection=CONNECTION)
    assert s.bekannte_mail_ids() == {'synthetisch'}
    assert all(p['google_sub'] == 'eq.synthetisch-sub' for _, p in calls)
    monkeypatch.setattr('scraper.google_store.datenbank._req', lambda *args, **kwargs: False)
    with pytest.raises(RuntimeError): s.speichere_domains(APP, ['firma.example'])


def test_briefing_cv_nur_eigener_ausgewaehlter_mit_aktueller_einwilligung(monkeypatch):
    calls = []
    def alle(table, params):
        calls.append((table, params))
        if table == 'cv_einwilligung': return [{'owner_id': OWNER}]
        if table == 'applications': return [{'id': APP, 'cv_dokument_id': '00000000-0000-4000-8000-000000003851'}]
        if table == 'documents': return [{'id': '00000000-0000-4000-8000-000000003851'}]
        if table == 'cv_texte': return [{'text': 'Künstlicher CV-Text', 'herkunft': 'ausgelesen'}]
        return []
    monkeypatch.setattr('scraper.google_store.datenbank._alle_zeilen', alle)
    assert GoogleStore(OWNER).briefing_cv(APP) == 'Künstlicher CV-Text'
    assert all(p['owner_id'] == 'eq.'+OWNER for _, p in calls)
    monkeypatch.setattr('scraper.google_store.datenbank._alle_zeilen', lambda *a, **k: [])
    assert GoogleStore(OWNER).briefing_cv(APP) is None
