from datetime import datetime
from types import SimpleNamespace

import pytest

from scraper.google_kalender import erkenne, gleiche_ab, soll_ereignisse


APP = {'id': 'a', 'firma': 'Beispiel GmbH', 'titel': 'Analyse', 'status': 'beworben',
       'firma_domains': ['beispiel.example'], 'interviews': []}


@pytest.mark.parametrize('datum,offset', [('2026-01-15T10:00:00+01:00', '+01:00'), ('2026-07-15T10:00:00+02:00', '+02:00')])
def test_soll_berlin_sommer_winter_und_frist(monkeypatch, datum, offset):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    soll = soll_ereignisse([APP], [{'id': 'i', 'application_id': 'a', 'datum': datum,
                                  'aufgabe': 'Fallanalyse', 'aufgabe_frist': '2026-07-20'}])
    ereignis = soll['interview:i']
    assert ereignis['summary'] == 'Interview: Beispiel GmbH – Analyse'
    assert ereignis['start'] == {'dateTime': datum, 'timeZone': 'Europe/Berlin'}
    assert ereignis['end']['dateTime'] == datum.replace('10:00:', '11:00:')
    assert ereignis['description'] == 'https://app.example/bewerbungen?id=a'
    assert ereignis['extendedProperties']['private']['jobradar'] == 'interview:i'
    assert soll['frist:i']['end'] == {'date': '2026-07-21'}


def test_soll_ignoriert_fremde_bewahrt_aber_abgeschlossene(monkeypatch):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    assert 'interview:i' in soll_ereignisse([{**APP, 'status': 'abgeschlossen'}], [{'id': 'i', 'application_id': 'a', 'datum': '2026-07-15T10:00:00+02:00'}])
    assert soll_ereignisse([APP], [{'id': 'i', 'application_id': 'fremd', 'datum': '2026-07-15T10:00:00+02:00'}]) == {}


def test_soll_verweigert_ungueltige_adresse(monkeypatch):
    monkeypatch.setenv('APP_URL', 'https://app.example/?secret=1')
    with pytest.raises(ValueError):
        soll_ereignisse([APP], [])


def test_abgleich_aendert_nur_markierte_ereignisse():
    rufe = []
    api = SimpleNamespace(lege_an=lambda *a: rufe.append(('neu', a)) or 'neu-id',
                          aendere=lambda *a: rufe.append(('aendern', a)),
                          loesche=lambda *a: rufe.append(('weg', a)))
    event = {'summary': 'Neu', 'extendedProperties': {'private': {'jobradar': 'interview:i'}}}
    ist = [{'id': 'fremd', 'summary': 'Privat'},
           {'id': 'alt', 'extendedProperties': {'private': {'jobradar': 'interview:alt'}}}]
    ids = gleiche_ab('t', 'jobradar-id', {'interview:i': event}, ist, api)
    assert ids == {'interview:i': 'neu-id'}
    assert [r[0] for r in rufe] == ['neu', 'weg']
    assert rufe[1][1] == ('t', 'jobradar-id', 'alt')


def test_abgleich_idempotent_und_geschuetztes_ziel():
    def verboten(*_):
        pytest.fail('Unverändertes Ereignis darf keinen Schreibaufruf auslösen')
    event = {'summary': 'Gleich', 'extendedProperties': {'private': {'jobradar': 'interview:i'}}}
    api = SimpleNamespace(lege_an=verboten, aendere=verboten, loesche=verboten)
    assert gleiche_ab('t', 'eigener-kalender', {'interview:i': event}, [{'id': 'e', **event}], api) == {'interview:i': 'e'}
    with pytest.raises(ValueError):
        gleiche_ab('t', 'primary', {}, [], api)


def test_abgleich_gleiche_zeit_bei_normalisierter_google_antwort(monkeypatch):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    soll = soll_ereignisse([APP], [{'id': 'i', 'application_id': 'a', 'datum': '2026-07-15T10:00:00+02:00'}])
    event = {'id': 'e', **soll['interview:i'], 'start': {'dateTime': '2026-07-15T08:00:00Z'},
             'end': {'dateTime': '2026-07-15T09:00:00Z'},
             'extendedProperties': {'private': {'jobradar': 'interview:i', 'fremder_vermerk': 'behalten'}}}
    def verboten(*_): pytest.fail('Gleiche Instanzen dürfen nicht erneut geschrieben werden.')
    api = SimpleNamespace(lege_an=verboten, aendere=verboten, loesche=verboten)
    assert gleiche_ab('t', 'eigener-kalender', soll, [event], api) == {'interview:i': 'e'}


def test_erkennen_eindeutig_teilnehmer_oder_firmenname():
    event = {'id': 'e', 'summary': 'Interview', 'start': {'dateTime': '2026-07-15T10:00:00+02:00'},
             'attendees': [{'email': 'personal@beispiel.example'}]}
    neu = erkenne([event], [APP])
    assert len(neu) == 1 and neu[0]['application_id'] == 'a' and neu[0]['quelle'] == 'kalender'
    assert neu[0]['datum'] == '2026-07-15T10:00:00+02:00'
    assert neu[0]['quelle_event_id'] == 'e'
    assert erkenne([{**event, 'attendees': [], 'summary': 'Gespräch bei Beispiel'}], [APP])
    assert erkenne([{**event, 'attendees': [], 'summary': 'Beispielhaft'}], [APP]) == []
    assert erkenne([{**event, 'attendees': [], 'summary': 'Zahnarzt'}], [APP]) == []
    assert erkenne([event], [APP, {**APP, 'id': 'b'}]) == []


def test_erkennen_ignoriert_duplikate_abgesagte_ganztaegige_und_eigene():
    event = {'id': 'e', 'summary': 'Beispiel', 'start': {'dateTime': '2026-07-15T10:00:00+02:00'}}
    app = {**APP, 'interviews': [{'datum': '2026-07-15T08:20:00+00:00'}]}
    assert erkenne([event], [app]) == []
    assert erkenne([{**event, 'status': 'cancelled'}], [APP]) == []
    assert erkenne([{**event, 'start': {'date': '2026-07-15'}}], [APP]) == []
    assert erkenne([{**event, 'extendedProperties': {'private': {'jobradar': 'interview:i'}}}], [APP]) == []
    assert len(erkenne([event, event], [APP])) == 1


def test_erkennen_ignoriert_jobradar_organisator_und_fehlende_quellkennung():
    event = {'id': 'e', 'summary': 'Beispiel', 'start': {'dateTime': '2026-07-15T10:00:00+02:00'}}
    assert erkenne([{**event, 'organizer': {'email': 'eigener-kalender'}}], [APP], kalender_id='eigener-kalender') == []
    assert erkenne([{**event, 'id': None}], [APP]) == []


def test_erkennen_ende_nicht_nach_beginn_wie_unlesbares_ende():
    event = {'id': 'e', 'summary': 'Beispiel', 'start': {'dateTime': '2026-07-15T10:00:00+02:00'}}
    for ende in ('2026-07-15T10:00:00+02:00', '2026-07-15T09:00:00+02:00'):
        assert erkenne([{**event, 'end': {'dateTime': ende}}], [APP])[0]['ende'] is None
    assert erkenne([{**event, 'end': {'dateTime': '2026-07-15T11:00:00+02:00'}}], [APP])[0]['ende'] == '2026-07-15T11:00:00+02:00'
