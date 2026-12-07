"""Nur markierte Jobradar-Termine schreiben; andere Kalender dienen ausschließlich der Erkennung."""
from datetime import date, datetime, timedelta
import os
import re
from urllib.parse import quote, urlsplit
from uuid import uuid4
from zoneinfo import ZoneInfo

LAUFEND = {'beworben', 'eingang_bestaetigt', 'im_gespraech', 'angebot'}


def berlin():
    return ZoneInfo('Europe/Berlin')


def zeit(wert):
    d = datetime.fromisoformat(wert) if isinstance(wert, str) else wert
    if not isinstance(d, datetime) or d.tzinfo is None or d.utcoffset() is None:
        raise ValueError('Termin braucht eine Zeitzone.')
    return d


def basis_url():
    wert = os.environ.get('APP_URL', '').rstrip('/')
    u = urlsplit(wert)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError('Website-Adresse nicht eingerichtet.')
    return wert


def soll_ereignisse(bewerbungen, interviews):
    basis = basis_url()
    apps = {a['id']: a for a in bewerbungen}
    soll = {}
    for i in interviews:
        a = apps.get(i.get('application_id'))
        if not a:
            continue
        beschreibung = f"{basis}/bewerbungen?id={quote(a['id'], safe='')}"
        if i.get('datum'):
            beginn = zeit(i['datum']).astimezone(berlin())
            ende = zeit(i['ende']).astimezone(berlin()) if i.get('ende') else beginn + timedelta(hours=1)
            if ende <= beginn:
                raise ValueError('Terminende muss nach Beginn liegen.')
            key = 'interview:' + i['id']
            soll[key] = {'summary': f"Interview: {a['firma']} – {a['titel']}", 'description': beschreibung,
                         'start': {'dateTime': beginn.isoformat(), 'timeZone': 'Europe/Berlin'},
                         'end': {'dateTime': ende.isoformat(), 'timeZone': 'Europe/Berlin'},
                         'extendedProperties': {'private': {'jobradar': key}}}
        if i.get('aufgabe') and i.get('aufgabe_frist'):
            frist = date.fromisoformat(i['aufgabe_frist'])
            key = 'frist:' + i['id']
            soll[key] = {'summary': f"Frist: {i['aufgabe']} ({a['firma']})", 'description': beschreibung,
                         'start': {'date': frist.isoformat()}, 'end': {'date': (frist + timedelta(days=1)).isoformat()},
                         'extendedProperties': {'private': {'jobradar': key}}}
    return soll


def _marke(e):
    properties = e.get('extendedProperties')
    private = properties.get('private') if isinstance(properties, dict) else None
    key = private.get('jobradar') if isinstance(private, dict) else None
    return key if isinstance(key, str) and re.fullmatch(r'(?:interview|frist):[A-Za-z0-9_-]+', key) else None


def _gleicher_inhalt(alt, neu):
    for feld, wert in neu.items():
        if feld in ('start', 'end') and 'dateTime' in wert:
            try:
                if zeit(alt.get(feld, {}).get('dateTime')) != zeit(wert['dateTime']):
                    return False
            except (TypeError, ValueError):
                return False
        elif feld == 'extendedProperties':
            if _marke(alt) != _marke(neu):
                return False
        elif alt.get(feld) != wert:
            return False
    return True


def gleiche_ab(token, kalender_id, soll, ist, api):
    if not isinstance(kalender_id, str) or not kalender_id or kalender_id == 'primary':
        raise ValueError('Nur der eigene Jobradar-Kalender ist beschreibbar.')
    vorhanden = {}
    for event in ist:
        key = _marke(event)
        if key and event.get('id') and event.get('status') != 'cancelled':
            vorhanden.setdefault(key, []).append(event)
    ids = {}
    for key, event in soll.items():
        alt = vorhanden.pop(key, [])
        if alt:
            erst = alt.pop(0)
            # Google ergänzt berechnete Felder; nur selbst verwaltete Felder vergleichen.
            if not _gleicher_inhalt(erst, event):
                properties = erst.get('extendedProperties') or {}
                private = {**properties.get('private', {}), **event['extendedProperties']['private']}
                api.aendere(token, kalender_id, erst['id'], {**event,
                    'extendedProperties': {**properties, 'private': private}})
            ids[key] = erst['id']
            for doppelt in alt:
                api.loesche(token, kalender_id, doppelt['id'])
        else:
            ids[key] = api.lege_an(token, kalender_id, event)
    for events in vorhanden.values():
        for event in events:
            api.loesche(token, kalender_id, event['id'])
    return ids


def _firmenname(name):
    name = re.sub(r'\b(?:gmbh|ag|se|inc|ltd|llc|kg|co|corporation|limited)\b\.?', ' ', name or '', flags=re.I)
    return ' '.join(re.findall(r'\w+', name, flags=re.UNICODE))


def erkenne(termine, bewerbungen, kalender_id=None):
    apps = [a for a in bewerbungen if a.get('status') in LAUFEND]
    neu = []
    for e in termine:
        quelle_id = e.get('id')
        if (e.get('status') == 'cancelled' or _marke(e)
                or not isinstance(quelle_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', quelle_id)
                or kalender_id and (e.get('organizer') or {}).get('email') == kalender_id):
            continue
        try:
            datum = zeit((e.get('start') or {}).get('dateTime'))
        except (ValueError, TypeError):
            continue
        domains = {p.get('email', '').rsplit('@', 1)[-1].lower()
                   for p in (e.get('attendees') or []) if '@' in p.get('email', '')}
        treffer = []
        for a in apps:
            name = _firmenname(a.get('firma'))
            if domains.intersection(a.get('firma_domains') or []) or (name and re.search(
                    r'(?<!\w)' + r'\W+'.join(re.escape(w) for w in name.split()) + r'(?!\w)', e.get('summary') or '', re.I)):
                treffer.append(a)
        if len(treffer) != 1:
            continue
        a = treffer[0]
        alt = [*a.get('interviews', []), *[i for i in neu if i['application_id'] == a['id']]]
        doppelt = False
        for i in alt:
            if i.get('quelle_event_id') == quelle_id:
                doppelt = True
            try:
                if abs((zeit(i.get('datum')) - datum).total_seconds()) <= 1800:
                    doppelt = True
            except (ValueError, TypeError):
                pass
        if not doppelt:
            ende = (e.get('end') or {}).get('dateTime')
            try:
                ende = zeit(ende) if ende else None
            except (TypeError, ValueError):
                ende = None
            # 038 lehnt Ende ≤ Beginn ab und bräche den ganzen Lauf; wie ein unlesbares Ende behandeln.
            ende = ende.isoformat() if ende and ende > datum else None
            neu.append({'id': str(uuid4()), 'application_id': a['id'], 'datum': datum.isoformat(),
                        'ende': ende, 'format': None, 'teilnehmer': None, 'quelle': 'kalender', 'quelle_event_id': quelle_id})
    return neu
