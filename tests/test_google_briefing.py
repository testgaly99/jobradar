from datetime import datetime, timedelta, timezone

import pytest

from scraper.google_briefing import faellig, fragen, nachricht


JETZT = datetime(2026, 7, 14, 7, tzinfo=timezone.utc)
APP = {'id': 'a', 'firma': 'Beispiel GmbH', 'titel': 'Analyse'}


@pytest.mark.parametrize('stunden,art', [(25, 'vortag'), (2, 'kurz'), (2.5, 'kurz'), (26, 'vortag')])
def test_faellige_zeiten(stunden, art):
    i = {'id': 'i', 'datum': (JETZT + timedelta(hours=stunden)).isoformat()}
    assert faellig([i], set(), JETZT) == [(i, art)]
    assert faellig([i], {('i', art)}, JETZT) == []


def test_faellig_ueberspringt_vergangenes_und_vortag_verhindert_kurz_nicht():
    nah = {'id': 'i', 'datum': (JETZT + timedelta(hours=2)).isoformat()}
    assert faellig([nah], {('i', 'vortag')}, JETZT) == [(nah, 'kurz')]
    assert faellig([{'id': 'i', 'datum': JETZT.isoformat()}], set(), JETZT) == []
    assert faellig([{'id': 'i', 'datum': 'kaputt'}], set(), JETZT) == []


def test_fragen_validierung_prompt_daten_und_keine_mailtexte():
    antwort = {'fragen': [f'Frage {n}?' for n in range(5)], 'eigene': ['A?', 'B?', 'C?']}
    prompts = []
    def frage(prompt):
        prompts.append(prompt)
        return antwort
    assert fragen({**APP, 'snapshot_text': 'Anzeigentext', 'mails': 'Mailgeheimnis'}, {'id': 'i'}, 'Künstlicher CV', frage=frage) == antwort
    assert 'Anzeigentext' in prompts[0] and 'Künstlicher CV' in prompts[0] and 'Mailgeheimnis' not in prompts[0]
    with pytest.raises(ValueError):
        fragen(APP, {'id': 'i'}, None, frage=lambda _: {'fragen': ['nur eine'], 'eigene': ['A?', 'B?', 'C?']})


def test_telegram_nur_firma_stelle_uhrzeit_link_berlin(monkeypatch):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    interview = {'id': 'i', 'datum': '2026-07-15T08:00:00+00:00', 'teilnehmer': 'Geheime Person'}
    assert nachricht(APP, interview, 'vortag', JETZT) == 'Morgen 10:00 Interview bei Beispiel GmbH (Analyse) – Briefing öffnen: https://app.example/bewerbung/a/briefing/i'
    assert 'Geheime' not in nachricht(APP, interview, 'kurz', JETZT)
