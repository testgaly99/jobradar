from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
import sys

from scraper import google_lauf


JETZT = datetime(2026, 7, 14, 7, tzinfo=timezone.utc)
APP = {'id': 'a', 'firma': 'Beispiel GmbH', 'titel': 'Analyse', 'status': 'beworben', 'interviews': []}


class Store:
    def __init__(self, owner, state):
        self.owner = owner
        self.state = state
        self.letzter_lauf = state['connection'].get('letzter_lauf')
        self.calls = []

    def applications(self):
        return [deepcopy(APP)]

    def calendar_applications(self):
        return self.applications()

    def interviews(self):
        return deepcopy(self.state.get('interviews', []))

    def pending_mails(self):
        return self.state.get('mails', [])

    def sent_briefings(self):
        return self.state.setdefault('sent', set())

    def briefing(self, id):
        return self.state.setdefault('briefings', {}).get(id)

    def save_briefing(self, id, fragen):
        self.state['briefings'][id] = fragen
        self.calls.append('save_briefing')

    def mark_briefing_sent(self, id, art):
        self.state['sent'].add((id, art))
        self.calls.append('mark_sent')

    def connection_patch(self, patch, **kwargs):
        self.state['connection'].update(patch)
        self.calls.append('connection_patch')

    def delete_connection(self, **kwargs):
        self.state['deleted'] = True
        self.calls.append('delete_connection')

    def calendar_id_patch(self, *args):
        self.calls.append('calendar_id_patch')

    def apply_calendar(self, *args):
        self.calls.append('apply_calendar')

    def ignored_calendar_events(self):
        return self.state.get('ignored', set())

    def briefing_cv(self, app_id):
        return self.state.get('cv')

    def bekannte_mail_ids(self):
        return set()

    def kontakte(self, _):
        return []

    def mail_absender(self, _):
        return []

    def speichere_domains(self, *_):
        self.calls.append('speichere_domains')

    def speichere_mail(self, *_):
        self.calls.append('speichere_mail')


def umgebung(status='ok'):
    states = {o: {'connection': {'owner_id': o, 'status': status, 'token_verschluesselt': o, 'kalender_id': 'eigener-' + o, 'gemeldet': False}}
              for o in ('konto-a', 'konto-b')}
    stores = {o: Store(o, s) for o, s in states.items()}
    db = SimpleNamespace(admin_ids=lambda: [{'user_id': o, 'telegram_chat_id': 'chat-' + o} for o in states])
    connections = lambda: [s['connection'] for s in states.values() if not s.get('deleted')]
    class Unterbrochen(Exception):
        pass
    api = SimpleNamespace(Unterbrochen=Unterbrochen, access_token=lambda t: t,
        widerrufe=lambda _: None, termine=lambda *args: [], kalender_termine=lambda *args: [],
        suche=lambda *args: [], lege_an=lambda *args: 'event-id', aendere=lambda *args: None, loesche=lambda *args: None)
    return states, stores, db, connections, api


def ausfuehren(monkeypatch, states, stores, db, connections, api, argv=(), sende=None, frage=None):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    monkeypatch.setitem(sys.modules, 'scraper.google_auswertung', SimpleNamespace(werte_aus=lambda *a, **k: {'aenderungen': 0}))
    return google_lauf.main(list(argv), db_module=db, api_module=api, store_factory=lambda owner, **_: stores[owner],
        connections=connections, oeffne=lambda t, _: t, private_key='synthetisch', jetzt=JETZT,
        sende=sende or (lambda *a, **k: True), frage=frage or (lambda _: {}))


def test_ungueltiger_zugang_einmal_je_eigenem_chat(monkeypatch, capsys):
    states, stores, db, connections, api = umgebung()
    def kaputt(_):
        raise api.Unterbrochen('Darf nicht ins Log')
    api.access_token = kaputt
    gesendet = []
    sende = lambda text, **kw: gesendet.append((text, kw['chat'])) or True
    assert ausfuehren(monkeypatch, states, stores, db, connections, api, sende=sende) == 0
    assert ausfuehren(monkeypatch, states, stores, db, connections, api, sende=sende) == 0
    assert gesendet == [('Google neu verbinden: https://app.example/konto', 'chat-konto-a'), ('Google neu verbinden: https://app.example/konto', 'chat-konto-b')]
    assert all(s['connection']['status'] == 'unterbrochen' and s['connection']['gemeldet'] for s in states.values())
    assert 'Darf nicht' not in capsys.readouterr().out


def test_trennen_nur_eigene_verbindung_kein_kalenderloeschen(monkeypatch):
    states, stores, db, connections, api = umgebung('trennen')
    revoked = []
    api.widerrufe = revoked.append
    ausfuehren(monkeypatch, states, stores, db, connections, api)
    assert revoked == ['konto-a', 'konto-b']
    assert all(s['deleted'] for s in states.values())


def test_vorabpruefung_nur_lesen_exakt_eine_zahl(monkeypatch, capsys):
    states, stores, db, connections, api = umgebung()
    states['konto-a']['mails'] = [{'id': 'pending'}]
    assert ausfuehren(monkeypatch, states, stores, db, connections, api, ['--braucht-claude']) == 0
    assert capsys.readouterr().out == '1\n'
    assert not any(s.calls for s in stores.values())


def test_vorabpruefung_trennen_nicht_widerrufen(monkeypatch, capsys):
    states, stores, db, connections, api = umgebung('trennen')
    api.widerrufe = lambda _: (_ for _ in ()).throw(AssertionError('Widerruf verboten'))
    ausfuehren(monkeypatch, states, stores, db, connections, api, ['--braucht-claude'])
    assert capsys.readouterr().out == '0\n'
    assert not any(s.calls for s in stores.values())


def test_fehlender_chat_faellt_nie_auf_systemchat_zurueck(monkeypatch):
    states, stores, db, connections, api = umgebung()
    db.admin_ids = lambda: [{'user_id': 'konto-a', 'telegram_chat_id': None}]
    def kaputt(_):
        raise api.Unterbrochen()
    api.access_token = kaputt
    ausfuehren(monkeypatch, states, stores, db, connections, api,
        sende=lambda *a, **k: (_ for _ in ()).throw(AssertionError('Kein Versand ohne Chat')))
    assert states['konto-a']['connection']['status'] == 'unterbrochen'
    assert not states['konto-a']['connection']['gemeldet']
    assert not stores['konto-b'].calls


def test_briefing_einmal_erstellen_versandfehler_wiederholen(monkeypatch):
    states, stores, db, connections, api = umgebung()
    states['konto-a']['interviews'] = [{'id': 'i', 'application_id': 'a', 'datum': '2026-07-15T08:00:00+00:00'}]
    calls = []
    def frage(prompt):
        calls.append(prompt)
        return {'fragen': [f'Frage {n}' for n in range(5)], 'eigene': ['A', 'B', 'C']}
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage, sende=lambda *a, **k: False)
    assert states['konto-a']['sent'] == set() and len(calls) == 1
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage)
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage)
    assert states['konto-a']['sent'] == {('i', 'vortag')} and len(calls) == 1


def test_sammelfehler_verschiebt_wasserzeichen_nicht(monkeypatch, capsys):
    states, stores, db, connections, api = umgebung()
    api.suche = lambda *a: (_ for _ in ()).throw(ValueError('Private Nachricht'))
    ausfuehren(monkeypatch, states, stores, db, connections, api)
    assert all('letzter_lauf' not in s['connection'] for s in states.values())
    assert 'Private Nachricht' not in capsys.readouterr().out


def test_abolimit_beendet_alle_weiteren_ki_aufrufe_dieses_laufs(monkeypatch):
    states, stores, db, connections, api = umgebung()
    for owner in states:
        states[owner]['interviews'] = [{'id': 'i-' + owner, 'application_id': 'a', 'datum': '2026-07-15T08:00:00+00:00'}]
    aufrufe = []
    def frage(prompt):
        aufrufe.append(prompt)
        raise google_lauf.claude_cli.AboLimit('Nur künstliches Limit')
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage)
    assert len(aufrufe) == 1


def test_rueckgaengiger_quelltermin_wird_nicht_erneut_importiert(monkeypatch):
    states, stores, db, connections, api = umgebung()
    for owner in states: states[owner]['ignored'] = {'verworfen'}
    api.termine = lambda *a: [{'id': 'verworfen', 'summary': 'Beispiel', 'start': {'dateTime': '2026-07-15T10:00:00+02:00'}}]
    ausfuehren(monkeypatch, states, stores, db, connections, api)
    assert not any('apply_calendar' in s.calls for s in stores.values())


def test_briefing_nutzt_besitzergebundenen_cv_text(monkeypatch):
    states, stores, db, connections, api = umgebung()
    states['konto-a']['interviews'] = [{'id': 'i', 'application_id': 'a', 'datum': '2026-07-15T08:00:00+00:00'}]
    states['konto-a']['cv'] = 'Nur künstlicher gewählter CV'
    prompts = []
    def frage(prompt):
        prompts.append(prompt)
        return {'fragen': [f'Frage {n}' for n in range(5)], 'eigene': ['A', 'B', 'C']}
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage)
    assert len(prompts) == 1 and 'Nur künstlicher gewählter CV' in prompts[0]


def test_vorabpruefung_erkennt_faelliges_briefing_aus_neuem_kalendertermin(monkeypatch, capsys):
    states, stores, db, connections, api = umgebung()
    api.termine = lambda *a: [{'id': 'neu', 'summary': 'Beispiel', 'start': {'dateTime': '2026-07-14T11:00:00+02:00'}}]
    ausfuehren(monkeypatch, states, stores, db, connections, api, ['--braucht-claude'])
    assert capsys.readouterr().out == '1\n'
    assert not any(s.calls for s in stores.values())


def test_interview_hinweis_kommt_auch_ohne_claude_budget(monkeypatch):
    states, stores, db, connections, api = umgebung()
    states['konto-a']['interviews'] = [{'id': 'i', 'application_id': 'a', 'datum': '2026-07-15T08:00:00+00:00'}]
    gesendet = []
    def frage(_):
        raise google_lauf.claude_cli.AboLimit('Nur künstliches Limit')
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage,
        sende=lambda text, **kw: gesendet.append((text, kw['chat'])) or True)
    assert gesendet == [('Morgen 10:00 Interview bei Beispiel GmbH (Analyse) – Briefing öffnen: '
                         'https://app.example/bewerbung/a/briefing/i', 'chat-konto-a')]
    assert states['konto-a']['sent'] == {('i', 'vortag')} and 'save_briefing' not in stores['konto-a'].calls


GUELTIG = {'fragen': [f'Frage {n}' for n in range(5)], 'eigene': ['A', 'B', 'C']}
IN_25H = [{'id': 'i', 'application_id': 'a', 'datum': '2026-07-15T08:00:00+00:00'}]


def test_fehlende_fragen_werden_nach_gesendetem_hinweis_nachgeholt(monkeypatch):
    states, stores, db, connections, api = umgebung()
    states['konto-a']['interviews'] = IN_25H
    states['konto-a']['sent'] = {('i', 'vortag')}
    prompts, gesendet = [], []
    ausfuehren(monkeypatch, states, stores, db, connections, api, frage=lambda p: prompts.append(p) or GUELTIG,
        sende=lambda text, **kw: gesendet.append(text) or True)
    assert len(prompts) == 1 and 'i' in states['konto-a']['briefings'] and gesendet == []


def test_vorabpruefung_meldet_bedarf_bei_fehlenden_fragen_trotz_gesendetem_hinweis(monkeypatch, capsys):
    states, stores, db, connections, api = umgebung()
    states['konto-a']['interviews'] = IN_25H
    states['konto-a']['sent'] = {('i', 'vortag')}
    ausfuehren(monkeypatch, states, stores, db, connections, api, ['--braucht-claude'])
    assert capsys.readouterr().out == '1\n'
    states['konto-a']['briefings'] = {'i': GUELTIG}
    ausfuehren(monkeypatch, states, stores, db, connections, api, ['--braucht-claude'])
    assert capsys.readouterr().out == '0\n'


def test_ungueltige_antwort_zaehlt_als_fehlversuch_und_hinweise_kommen(monkeypatch):
    for fehler in (google_lauf.claude_cli.UngueltigeAntwort('kein JSON'), None):
        states, stores, db, connections, api = umgebung()
        states['konto-a']['interviews'] = IN_25H + [{'id': 'j', 'application_id': 'a', 'datum': '2026-07-15T08:30:00+00:00'}]
        gesendet = []
        def frage(_):
            if fehler: raise fehler
            return {'fragen': ['x'] * 9, 'eigene': ['A', 'B', 'C']}  # falsche Fragenzahl -> ValueError
        ausfuehren(monkeypatch, states, stores, db, connections, api, frage=frage,
            sende=lambda text, **kw: gesendet.append(text) or True)
        assert len(gesendet) == 2 and 'letzter_lauf' in states['konto-a']['connection']
        assert states['konto-a']['briefings'] == {} and states['konto-a']['sent'] == {('i', 'vortag'), ('j', 'vortag')}
