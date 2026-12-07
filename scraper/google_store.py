"""Besitzergebundener Google-Speicher; echte Zugriffe ausschließlich im privaten Lauf."""
from datetime import datetime, timedelta, timezone
import os
from uuid import UUID

from scraper import db as datenbank
from scraper.google_auswertung import _zeit


def connections():
    return datenbank._alle_zeilen('google_verbindung', {'select': '*', 'order': 'owner_id'})


class GoogleStore:
    def __init__(self, owner, connection=None, jetzt=None, app_url=None):
        self.owner = str(UUID(owner))
        self.jetzt = jetzt or datetime.now(timezone.utc)
        self.letzter_lauf = (connection or {}).get('letzter_lauf')
        self.google_sub = (connection or {}).get('google_sub', '')
        self.token = (connection or {}).get('token_verschluesselt')
        self.app_url = (app_url if app_url is not None else os.environ.get('APP_URL', '')).rstrip('/')

    def _lesen(self, tabelle, **params):
        return datenbank._alle_zeilen(tabelle, {'select': '*', 'order': 'id', **params, 'owner_id': 'eq.'+self.owner})

    def _patch(self, tabelle, felder, **params):
        return datenbank._req('PATCH', tabelle, params={**params, 'owner_id': 'eq.'+self.owner}, json=felder)

    def _schreiben(self, art, ident=None, daten=None):
        if not self.token: raise RuntimeError('Google-Verbindung fehlt')
        result = datenbank._req('POST', 'rpc/google_lauf_speichern', json={'p_owner': self.owner,
            'p_token': self.token, 'p_art': art, 'p_id': ident, 'p_daten': daten or {}})
        if result is not True: raise RuntimeError('Google-Verbindung inzwischen geändert')

    def applications(self):
        zeilen = self._lesen('applications', status='neq.abgeschlossen')
        kontakte, interviews = self._lesen('contacts'), self.interviews()
        result = []
        for a in zeilen:
            if a['status'] == 'gemerkt':
                try: delta = self.jetzt - _zeit(a.get('helfer_geoeffnet_am'))
                except ValueError: continue
                if not timedelta(0) <= delta <= timedelta(days=14): continue
            elif a['status'] not in ('beworben', 'eingang_bestaetigt', 'im_gespraech', 'angebot'): continue
            a['contacts'] = [k for k in kontakte if k.get('application_id') == a['id']]
            a['interviews'] = [i for i in interviews if i['application_id'] == a['id']]
            result.append(a)
        return result

    def calendar_applications(self):
        return self._lesen('applications')

    def pending_mails(self):
        return self._lesen('bewerbung_mails', ausgewertet='eq.false', versuche='lt.3', google_sub='eq.'+self.google_sub, order='datum,id')

    def bekannte_mail_ids(self):
        return {m['gmail_id'] for tabelle in ('bewerbung_mails', 'google_mail_geloescht')
                for m in self._lesen(tabelle, select='gmail_id', google_sub='eq.'+self.google_sub, order='gmail_id')}

    def kontakte(self, app_id):
        return self._lesen('contacts', application_id='eq.'+str(UUID(app_id)))

    def mail_absender(self, app_id):
        return [m['von'] for m in self._lesen('bewerbung_mails', select='von', application_id='eq.'+str(UUID(app_id))) if m.get('von')]

    def speichere_domains(self, app_id, domains):
        self._schreiben('domains', str(UUID(app_id)), {'firma_domains': domains})

    def speichere_mail(self, mail):
        if mail.get('owner_id', self.owner) != self.owner: raise ValueError('Fremder Mailbesitzer')
        erlaubt = {'gmail_id', 'thread_id', 'von', 'betreff', 'datum', 'text', 'application_id', 'kandidaten'}
        self._schreiben('mail', daten={k: v for k, v in mail.items() if k in erlaubt} | {'google_sub': self.google_sub})

    def mark_unassigned(self, mail_id, art=None, application_id=None):
        self._schreiben('unassigned', str(UUID(mail_id)), {'art': art,
            'application_id': str(UUID(application_id)) if application_id else None})

    def zaehle_versuch(self, mail_id):
        self._schreiben('versuch', str(UUID(mail_id)))

    def apply_mail(self, mail, app, checked, changes):
        if mail['owner_id'] != self.owner or app['owner_id'] != self.owner: raise ValueError('Fremde Zuordnung')
        return datenbank._req('POST', 'rpc/google_automatik_anwenden', json={
            'p_owner': self.owner, 'p_application': app['id'], 'p_mail': mail['id'],
            'p_aenderungen': changes, 'p_art': checked['art'], 'p_token': self.token})

    def pending_notifications(self):
        result = []
        apps = {a['id']: a for a in self._lesen('applications')}
        for m in self._lesen('bewerbung_mails', ausgewertet='eq.true', benachrichtigt='eq.false',
                             application_id='not.is.null', google_sub='eq.'+self.google_sub, art='in.(eingang,einladung,absage,angebot)'):
            a = apps.get(m['application_id'])
            if not a: continue
            events = self._lesen('automatik_aenderungen', mail_id='eq.'+m['id'], rueckgaengig_am='is.null')
            # Eingänge melden nur den Q192-Übergang; eine schon beworbene Stelle bleibt still.
            if m['art'] == 'eingang' and not any(e['feld'] == 'status' for e in events):
                self.mark_mail_notified(m['id'])
                continue
            term = next((e['nachher'].get('datum') for e in events if e['feld'] == 'interview'), None)
            result.append({**m, 'firma': a.get('firma'), 'titel': a.get('titel'), 'interview_datum': term})
        return result

    def mark_mail_notified(self, mail_id):
        self._schreiben('notified', str(UUID(mail_id)))

    def interviews(self): return self._lesen('interviews')

    def ignored_calendar_events(self):
        # Schon einmal übernommen: auch nach Löschen von Hand nicht erneut importieren (wie 038).
        return {r['nachher']['quelle_event_id'] for r in self._lesen('automatik_aenderungen',
            quelle='eq.kalender', feld='eq.interview') if r['nachher'].get('quelle_event_id')}

    def briefing(self, interview_id):
        zeilen = self._lesen('briefings', interview_id='eq.'+str(UUID(interview_id)), order='interview_id')
        return zeilen[0]['fragen'] if zeilen else None

    def briefing_cv(self, app_id):
        from scraper.cv_abgleich import EINWILLIGUNG_FASSUNG
        if not self._lesen('cv_einwilligung', fassung='eq.'+EINWILLIGUNG_FASSUNG, order='owner_id'): return None
        apps = self._lesen('applications', id='eq.'+str(UUID(app_id)))
        ident = apps[0].get('cv_dokument_id') if apps else None
        if not ident or not self._lesen('documents', id='eq.'+str(UUID(ident)), art='eq.cv'): return None
        texte = self._lesen('cv_texte', dokument_id='eq.'+str(UUID(ident)), order='dokument_id')
        return texte[0].get('text') if texte else None

    def sent_briefings(self):
        # Diese Tabelle hat keinen owner_id; über die eigenen Interviews einschränken.
        eigene = {i['id'] for i in self.interviews()}
        result = set()
        for ident in eigene:
            for r in datenbank._alle_zeilen('briefing_gesendet', {'select': 'interview_id,art', 'interview_id': 'eq.'+ident, 'order': 'art'}):
                result.add((r['interview_id'], r['art']))
        return result

    def save_briefing(self, interview_id, data):
        if interview_id not in {i['id'] for i in self.interviews()}: raise ValueError('Fremdes Interview')
        self._schreiben('briefing', interview_id, {'fragen': data})

    def mark_briefing_sent(self, interview_id, art):
        if art not in ('vortag', 'kurz') or interview_id not in {i['id'] for i in self.interviews()}: raise ValueError('Ungültige Zustellmarke')
        self._schreiben('briefing_sent', interview_id, {'art': art})

    def connection(self):
        zeilen = self._lesen('google_verbindung', order='owner_id')
        return zeilen[0] if zeilen else None

    def connection_patch(self, fields, expected=None, expected_status=None):
        if not fields or set(fields) - {'status', 'gemeldet', 'letzter_lauf', 'kalender_id'}: raise ValueError('Ungültige Verbindungsänderung')
        return self._patch('google_verbindung', fields,
            **({'token_verschluesselt': 'eq.'+expected} if expected else {}),
            **({'status': 'eq.'+expected_status} if expected_status else {}))

    def delete_connection(self, expected=None, expected_status=None):
        return datenbank._req('DELETE', 'google_verbindung', params={'owner_id': 'eq.'+self.owner,
            **({'token_verschluesselt': 'eq.'+expected} if expected else {}),
            **({'status': 'eq.'+expected_status} if expected_status else {})})

    def calendar_id_patch(self, interview, eventid):
        ident = interview['id'] if isinstance(interview, dict) else interview
        self._schreiben('calendar_id', str(UUID(ident)), {'kalender_event_id': eventid})

    def apply_calendar(self, application_id, changes):
        return datenbank._req('POST', 'rpc/google_automatik_anwenden', json={'p_owner': self.owner,
            'p_application': application_id, 'p_mail': None, 'p_aenderungen': changes, 'p_token': self.token})

    def offline_applications(self):
        return self._lesen('applications', select='*,job:jobs(status,zuletzt_gesehen)', status='in.(beworben,im_gespraech,angebot)', offline_gemeldet='is.null')

    def mark_offline(self, application_id, datum):
        self._patch('applications', {'offline_gemeldet': datum}, id='eq.'+str(UUID(application_id)), offline_gemeldet='is.null')
