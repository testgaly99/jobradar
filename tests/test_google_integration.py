"""Echter Runner, GoogleStore und Auswertung; nur HTTP-Grenzen durch künstliche Antworten ersetzt."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import html
import json
import re
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scraper import db, google_lauf

NOW = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)
OWNERS = ['00000000-0000-4000-8000-000000003801', '00000000-0000-4000-8000-000000003802']
APPS = ['00000000-0000-4000-8000-000000003811', '00000000-0000-4000-8000-000000003812']
BELEG = 'Wir laden Sie zum Gespräch ein. Termin: 07.12.2026 14:00.'


class Postgrest:
    def __init__(self):
        self.calls = []
        self.tables = {t: [] for t in ('admins', 'applications', 'contacts', 'interviews', 'google_verbindung',
            'bewerbung_mails', 'automatik_aenderungen', 'briefings', 'briefing_gesendet', 'google_mail_geloescht',
            'documents', 'cv_texte', 'cv_ergebnisse', 'cv_einwilligung')}
        for owner, app in zip(OWNERS, APPS):
            self.tables['admins'].append({'user_id': owner, 'telegram_chat_id': 'chat-' + owner})
            self.tables['applications'].append({'id': app, 'owner_id': owner, 'firma': 'Beispiel GmbH',
                'titel': 'Analyse', 'status': 'beworben', 'firma_domains': ['beispiel.example'],
                'link': 'https://beispiel.example/karriere', 'snapshot_text': 'Künstliche Anforderungen'})
            self.tables['google_verbindung'].append({'owner_id': owner, 'google_email': 'synthetisch@example.com',
                'token_verschluesselt': owner, 'kalender_id': 'kalender-' + owner, 'status': 'ok', 'gemeldet': False})

    def req(self, method, table, *, params=None, json=None, headers=None):
        self.calls.append((method, table, deepcopy(params), deepcopy(json)))
        params = params or {}
        if table == 'rpc/google_automatik_anwenden':
            return self.apply(json)
        if table == 'rpc/google_lauf_speichern':
            g=next((g for g in self.tables['google_verbindung'] if g['owner_id']==json['p_owner'] and g['token_verschluesselt']==json['p_token'] and g['status']=='ok'),None)
            if not g:return False
            data, ident, owner=json['p_daten'],json['p_id'],json['p_owner']
            if json['p_art']=='mail':
                self.req('POST','bewerbung_mails',json={**data,'owner_id':owner},params={'on_conflict':'owner_id,google_sub,gmail_id'})
            elif json['p_art']=='domains':self.req('PATCH','applications',json=data,params={'id':'eq.'+ident,'owner_id':'eq.'+owner})
            elif json['p_art']=='briefing':self.req('POST','briefings',json={**data,'owner_id':owner,'interview_id':ident},params={'on_conflict':'interview_id'})
            elif json['p_art']=='briefing_sent':self.req('POST','briefing_gesendet',json={'interview_id':ident,'art':data['art']},params={'on_conflict':'interview_id,art'})
            elif json['p_art']=='notified':self.req('PATCH','bewerbung_mails',json={'benachrichtigt':True},params={'id':'eq.'+ident,'owner_id':'eq.'+owner})
            # Wie 038: nur noch offene Mails, nur im erwarteten Zuordnungsstand.
            elif json['p_art']=='unassigned':self.req('PATCH','bewerbung_mails',json={'art':data['art'],'ausgewertet':True},params={'id':'eq.'+ident,'owner_id':'eq.'+owner,
                'application_id':'eq.'+data['application_id'] if data.get('application_id') else 'is.null','ausgewertet':'eq.false'})
            elif json['p_art']=='versuch':
                for m in self.tables['bewerbung_mails']:
                    if m['id']==ident and m['owner_id']==owner and not m['ausgewertet']: m['versuche']+=1
            elif json['p_art']=='calendar_id':self.req('PATCH','interviews',json=data,params={'id':'eq.'+ident,'owner_id':'eq.'+owner})
            else:raise AssertionError('Unbekannte synthetische Laufaktion')
            return True
        rows = self.tables[table]
        def passt(row):
            for key, value in params.items():
                if key in ('select', 'order', 'offset', 'limit', 'on_conflict'):
                    continue
                actual = row.get(key)
                if value.startswith('eq.') and str(actual).lower() != value[3:].lower(): return False
                if value.startswith('neq.') and str(actual).lower() == value[4:].lower(): return False
                if value.startswith('is.') and (actual is None) != (value == 'is.null'): return False
                if value == 'not.is.null' and actual is None: return False
                if value.startswith('lt.') and not actual < int(value[3:]): return False
                if value.startswith('in.(') and actual not in value[4:-1].split(','): return False
            return True
        matched = [r for r in rows if passt(r)]
        if method == 'GET':
            return deepcopy(matched[int(params.get('offset', 0)):int(params.get('offset', 0)) + int(params.get('limit', 1000))])
        if method == 'PATCH':
            for r in matched: r.update(deepcopy(json))
            return deepcopy(matched)
        if method == 'DELETE':
            self.tables[table] = [r for r in rows if not passt(r)]
            return deepcopy(matched)
        assert method == 'POST'
        keys = params.get('on_conflict', 'id').split(',')
        duplicate = next((r for r in rows if all(r.get(k) == json.get(k) for k in keys)), None)
        if duplicate:
            if 'merge-duplicates' in (headers or {}).get('Prefer', ''): duplicate.update(deepcopy(json))
            return []
        row = deepcopy(json)
        if table == 'bewerbung_mails': row.update(ausgewertet=False, benachrichtigt=False, versuche=0)
        if table not in ('briefings', 'briefing_gesendet'): row.setdefault('id', str(uuid4()))
        rows.append(row)
        return [deepcopy(row)]

    def apply(self, p):
        app = next(a for a in self.tables['applications'] if a['id'] == p['p_application'])
        assert app['owner_id'] == p['p_owner']
        for c in p['p_aenderungen']:  # Wie 038: Ende muss nach Beginn liegen, sonst bricht der Aufruf ab.
            n = c['nachher']
            if c['feld'] == 'interview' and n.get('ende') and datetime.fromisoformat(n['ende']) <= datetime.fromisoformat(n['datum']):
                raise RuntimeError('Ungültiges Interview')
        if p.get('p_mail'):
            mail = next(m for m in self.tables['bewerbung_mails'] if m['id'] == p['p_mail'])
            assert mail['owner_id'] == p['p_owner'] and app['id'] in mail['kandidaten']
            if mail['ausgewertet']: return {'neu': False, 'aenderungen': []}
            mail.update(application_id=app['id'], ausgewertet=True, art=p['p_art'])
        for c in p['p_aenderungen']:
            if c['feld'] == 'interview':
                self.tables['interviews'].append({**deepcopy(c['nachher']), 'application_id': app['id'], 'owner_id': app['owner_id']})
            else: app.update(deepcopy(c['nachher']))
            self.tables['automatik_aenderungen'].append({'id': len(self.tables['automatik_aenderungen']) + 1,
                'application_id': app['id'], 'owner_id': app['owner_id'], 'mail_id': p.get('p_mail'),
                'quelle': 'mail' if p.get('p_mail') else 'kalender', 'rueckgaengig_am': None, **deepcopy(c)})
        return {'neu': True, 'aenderungen': deepcopy(p['p_aenderungen'])}


class Google:
    class Unterbrochen(Exception): pass
    def __init__(self):
        self.events = {o: [] for o in OWNERS}
        self.calls = []
        self.sent = []
        self.prompts = []
        self.revoked = []

    def access_token(self, refresh): return refresh
    def suche(self, token, q): return ['message' + token[-1]]
    def hole(self, token, id):
        return {'gmail_id': id, 'thread_id': 'thread' + token[-1], 'von': 'personal@beispiel.example',
            'betreff': 'Einladung', 'datum': NOW.isoformat(), 'text': BELEG}
    def termine(self, *args): return []
    def kalender_termine(self, token, id):
        assert id == 'kalender-' + token
        return deepcopy(self.events[token])
    def lege_an(self, token, id, event):
        assert id == 'kalender-' + token
        result = {**deepcopy(event), 'id': 'e' + str(len(self.events[token]))}
        self.events[token].append(result)
        self.calls.append(('anlegen', token))
        return result['id']
    def aendere(self, token, id, eventid, event):
        assert id == 'kalender-' + token
        next(e for e in self.events[token] if e['id'] == eventid).update(deepcopy(event))
        self.calls.append(('aendern', token))
    def loesche(self, token, id, eventid):
        assert id == 'kalender-' + token
        self.events[token] = [e for e in self.events[token] if e['id'] != eventid]
        self.calls.append(('loeschen', token))
    def widerrufe(self, refresh): self.revoked.append(refresh)
    def sende(self, text, *, chat): self.sent.append((text, chat)); return True
    def frage(self, prompt):
        self.prompts.append(prompt)
        if '<mail id=' not in prompt:
            return {'fragen': [f'Frage {n}?' for n in range(5)], 'eigene': ['A?', 'B?', 'C?']}
        matches = re.findall(r'<mail id="[^"]+">(.*?)</mail>', prompt, re.S)
        result = []
        for raw in matches:
            m = json.loads(html.unescape(raw))
            assert len(m['kandidaten']) == 1
            result.append({'mail_id': m['mail_id'], 'bewerbung_id': m['kandidaten'][0]['id'], 'art': 'einladung', 'beleg': BELEG,
                'interview': {'beginn': (NOW + timedelta(hours=25)).isoformat(), 'format': 'video'}})
        return result


@pytest.fixture
def welt(monkeypatch):
    monkeypatch.setenv('APP_URL', 'https://app.example')
    pg, google = Postgrest(), Google()
    monkeypatch.setattr(db, '_req', pg.req)
    return pg, google


def lauf(google, *argv):
    return google_lauf.main(list(argv), api_module=google, oeffne=lambda t, _: t, private_key='nur-test',
        jetzt=NOW, sende=google.sende, frage=google.frage)


def test_gesamtfall_zwei_admins_erster_lauf_und_wiederholung(welt, capsys):
    pg, google = welt
    assert lauf(google, '--braucht-claude') == 0
    assert capsys.readouterr().out == '1\n'
    assert all(c[0] == 'GET' for c in pg.calls)
    assert lauf(google) == 0
    assert '0 Fehler' in capsys.readouterr().out
    assert [a['status'] for a in pg.tables['applications']] == ['im_gespraech', 'im_gespraech']
    assert len(pg.tables['bewerbung_mails']) == len(pg.tables['interviews']) == len(pg.tables['briefings']) == 2
    assert all(m['owner_id'] == OWNERS[APPS.index(m['application_id'])] for m in pg.tables['bewerbung_mails'])
    assert all(g['letzter_lauf'] == NOW.isoformat() for g in pg.tables['google_verbindung'])
    assert len(google.calls) == 2 and len(google.prompts) == 4 and len(google.sent) == 4
    assert all('Mailtext' not in text and 'personal@' not in text for text, _ in google.sent)
    assert len({chat for _, chat in google.sent}) == 2
    assert lauf(google) == 0
    assert '0 Fehler' in capsys.readouterr().out
    assert len(google.calls) == 2 and len(google.prompts) == 4 and len(google.sent) == 4
    assert len(pg.tables['interviews']) == 2 and len(pg.tables['briefing_gesendet']) == 2
    assert lauf(google, '--braucht-claude') == 0
    assert capsys.readouterr().out == '0\n'


def test_stufenfehler_bewahrt_wasserzeichen_und_andere_admins(welt, capsys):
    pg, google = welt
    original = google.hole
    def hole(token, ident):
        if token == OWNERS[0]: raise ValueError('Private Google-Antwort')
        return original(token, ident)
    google.hole = hole
    lauf(google)
    assert pg.tables['google_verbindung'][0].get('letzter_lauf') is None
    assert pg.tables['google_verbindung'][1]['letzter_lauf'] == NOW.isoformat()
    assert len(pg.tables['bewerbung_mails']) == 1 and pg.tables['bewerbung_mails'][0]['owner_id'] == OWNERS[1]
    assert 'Private Google-Antwort' not in capsys.readouterr().out


def test_trennen_waehrend_fehler_nicht_ueberschreiben(welt):
    pg, google = welt
    def access(token):
        connection = next(g for g in pg.tables['google_verbindung'] if g['owner_id'] == token)
        connection['status'] = 'trennen'
        raise google.Unterbrochen()
    google.access_token = access
    lauf(google)
    assert all(g['status'] == 'trennen' for g in pg.tables['google_verbindung'])
    lauf(google)
    assert not pg.tables['google_verbindung']
    assert google.revoked == OWNERS


def test_neuverbindung_waehrend_lauf_nicht_ueberschreiben(welt):
    pg, google = welt
    def access(token):
        connection = next(g for g in pg.tables['google_verbindung'] if g['owner_id'] == token)
        connection['token_verschluesselt'] = 'neu-' + token
        raise google.Unterbrochen()
    google.access_token = access
    lauf(google)
    assert all(g['status'] == 'ok' and not g['gemeldet'] for g in pg.tables['google_verbindung'])


def test_hand_zugeordnete_mail_ohne_belegte_auswertung_nur_einmal_an_claude(welt):
    pg, google = welt
    google.suche = lambda token, q: []
    mail = '00000000-0000-4000-8000-000000003843'
    # Stand nach „Mail zuordnen“: früher unzugeordnet ausgewertet, jetzt von Hand zugeordnet und wieder offen.
    pg.tables['bewerbung_mails'].append({'id': mail, 'owner_id': OWNERS[0], 'google_sub': '', 'gmail_id': 'hand',
        'application_id': APPS[0], 'kandidaten': [APPS[0]], 'text': 'Kein wörtlicher Beleg.', 'datum': NOW.isoformat(),
        'art': 'einladung', 'ausgewertet': False, 'benachrichtigt': False, 'versuche': 0})
    lauf(google)
    lauf(google)
    assert sum(mail in p for p in google.prompts) == 1
    zeile = pg.tables['bewerbung_mails'][0]
    assert zeile['ausgewertet'] and zeile['application_id'] == APPS[0]
    assert not google.sent


def test_von_hand_geloeschter_kalenderimport_kommt_nicht_wieder(welt):
    pg, google = welt
    google.suche = lambda token, q: []
    google.termine = lambda *a: [{'id': 'quelle39', 'summary': 'Gespräch Beispiel GmbH',
        'start': {'dateTime': (NOW + timedelta(hours=30)).isoformat()}}]
    lauf(google)
    assert len(pg.tables['interviews']) == 2
    pg.tables['interviews'] = []  # „Interview löschen“ auf der Bewerbungsseite statt „Rückgängig“
    lauf(google)
    assert pg.tables['interviews'] == []


def test_termin_mit_ende_nicht_nach_beginn_bricht_lauf_nicht_ab(welt, capsys):
    pg, google = welt
    google.suche = lambda token, q: []
    beginn = (NOW + timedelta(hours=30)).isoformat()
    google.termine = lambda *a: [{'id': 'nullminuten', 'summary': 'Gespräch Beispiel GmbH',
        'start': {'dateTime': beginn}, 'end': {'dateTime': beginn}}]
    lauf(google)
    assert '0 Fehler' in capsys.readouterr().out
    assert all(g['letzter_lauf'] == NOW.isoformat() for g in pg.tables['google_verbindung'])
    assert [i['ende'] for i in pg.tables['interviews']] == [None, None]


def test_dauerhaft_offene_mail_geht_hoechstens_dreimal_an_claude(welt, capsys):
    pg, google = welt
    google.frage = lambda prompt: google.prompts.append(prompt) or []  # Claude lässt jede Mail aus
    for _ in range(5): lauf(google)
    assert sum('<mail id=' in p for p in google.prompts) == 3 * len(OWNERS)
    assert all(m['versuche'] == 3 and not m['ausgewertet'] and m['application_id'] is None for m in pg.tables['bewerbung_mails'])
    capsys.readouterr()
    assert lauf(google, '--braucht-claude') == 0
    assert capsys.readouterr().out == '0\n'
