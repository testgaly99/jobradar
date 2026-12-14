"""Google per festem HTTPS-Endpunkt; Inhalte und Zugangsdaten nie in Fehlern ausgeben."""
import base64
from datetime import datetime, timezone
from email.header import decode_header, make_header
from email.message import Message
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import json
import os
import re
from urllib.parse import quote

import requests

GMAIL = 'https://gmail.googleapis.com/gmail/v1/users/me/messages'
CALENDAR = 'https://www.googleapis.com/calendar/v3/calendars/'
MAX_RESPONSE = 2_000_000


class GoogleFehler(RuntimeError):
    """Nur ein bereinigter technischer Fehler, keine Antworttexte."""


class Unterbrochen(GoogleFehler):
    """Google hat die Freigabe widerrufen oder ablaufen lassen."""


def _request(method, url, *, token=None, fn=None, erlaubt=(), fehler_ok=(), **kwargs):
    headers = {'Authorization': f'Bearer {token}'} if token else {}
    try:
        response = (fn or getattr(requests, method))(url, headers=headers, timeout=30,
                allow_redirects=False, stream=True, **kwargs)
        try:
            status = response.status_code
            if status in erlaubt:
                return {}
            if callable(getattr(response, 'iter_content', None)):
                chunks, size = [], 0
                for chunk in response.iter_content(chunk_size=65536):
                    size += len(chunk)
                    if size > MAX_RESPONSE:
                        raise GoogleFehler('Google-Antwort zu groß.')
                    chunks.append(chunk)
                raw = b''.join(chunks)
                data = json.loads(raw) if raw else {}
            else:  # Kleine HTTP-Attrappen der Offline-Tests.
                data = response.json()
            if status == 400 and isinstance(data, dict) and data.get('error') in fehler_ok:
                return {}
            if url == 'https://oauth2.googleapis.com/token' and isinstance(data, dict) and data.get('error') == 'invalid_grant':
                raise Unterbrochen('Google-Verbindung unterbrochen.')
            if not 200 <= status < 300 or not isinstance(data, dict):
                raise GoogleFehler(f'Google-Aufruf fehlgeschlagen (HTTP {status}).')
            return data
        finally:
            if callable(getattr(response, 'close', None)):
                response.close()
    except Unterbrochen:
        raise
    except GoogleFehler:
        raise
    except Exception:
        raise GoogleFehler('Google-Aufruf fehlgeschlagen.') from None


def access_token(refresh: str, post=None) -> str:
    client, secret = os.environ.get('GOOGLE_CLIENT_ID'), os.environ.get('GOOGLE_CLIENT_SECRET')
    if not client or not secret or not isinstance(refresh, str) or not refresh:
        raise GoogleFehler('Google-Konfiguration fehlt.')
    data = _request('post', 'https://oauth2.googleapis.com/token', fn=post,
                    data={'grant_type': 'refresh_token', 'refresh_token': refresh,
                          'client_id': client, 'client_secret': secret})
    token = data.get('access_token')
    if not isinstance(token, str) or not 1 <= len(token) <= 16384:
        raise GoogleFehler('Google-Antwort ungültig.')
    return token


def _seiten(url, token, params, key, get=None, limit=None):
    result, gesehen, cursor = [], set(), None
    for _ in range(1000):
        data = _request('get', url, token=token, fn=get, params={**params, **({'pageToken': cursor} if cursor else {})})
        items = data.get(key, [])
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise GoogleFehler('Google-Seite ungültig.')
        result.extend(items)
        cursor = data.get('nextPageToken')
        if limit is not None and len(result) > limit:
            raise GoogleFehler('Google-Suchlimit erreicht; Abgleichzeit bleibt unverändert.')
        if not cursor:
            return result
        if not isinstance(cursor, str) or len(cursor) > 4096 or cursor in gesehen:
            raise GoogleFehler('Google-Seitenfolge ungültig.')
        gesehen.add(cursor)
    raise GoogleFehler('Google-Seitenlimit erreicht.')


def _id(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}', value):
        raise GoogleFehler('Google-Kennung ungültig.')
    return value


def suche(token, q: str, get=None) -> list[str]:
    if not isinstance(q, str) or not q or len(q) > 20000:
        raise ValueError('Ungültige Gmail-Suche.')
    return list(dict.fromkeys(_id(item.get('id')) for item in _seiten(
        GMAIL, token, {'q': q, 'maxResults': 100}, 'messages', get, limit=200)))


class _HTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden += 1
        elif tag in ('p', 'div', 'br', 'li', 'tr') and not self.hidden:
            self.out.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self.hidden:
            self.hidden -= 1
        elif tag in ('p', 'div', 'li', 'tr') and not self.hidden:
            self.out.append('\n')

    def handle_data(self, data):
        if not self.hidden:
            self.out.append(data)


def _texte(part, plain, html, depth=0):
    if depth > 30 or not isinstance(part, dict):
        raise GoogleFehler('Mailstruktur ungültig.')
    if part.get('filename'):
        return
    headers = part.get('headers') or []
    if any(str(h.get('name', '')).lower() == 'content-disposition'
           and str(h.get('value', '')).strip().lower().startswith('attachment') for h in headers if isinstance(h, dict)):
        return
    body = part.get('body') or {}
    if not isinstance(body, dict):
        raise GoogleFehler('Mailstruktur ungültig.')
    raw = body.get('data')
    mime = part.get('mimeType', '').lower()
    if raw and mime in ('text/plain', 'text/html'):
        if not isinstance(raw, str) or len(raw) > 280000:
            raise GoogleFehler('Mailtext zu groß.')
        try:
            content_type = next((str(h.get('value', '')) for h in headers if isinstance(h, dict)
                                 and str(h.get('name', '')).lower() == 'content-type'), '')
            message = Message()
            message['Content-Type'] = content_type
            charset = message.get_content_charset() or 'utf-8'
            text = base64.b64decode(raw + '=' * (-len(raw) % 4), altchars=b'-_', validate=True).decode(charset, errors='replace')
        except (ValueError, LookupError):
            raise GoogleFehler('Mailtext ungültig.') from None
        (plain if mime == 'text/plain' else html).append(text)
    parts = part.get('parts') or []
    if not isinstance(parts, list):
        raise GoogleFehler('Mailstruktur ungültig.')
    for child in parts:
        _texte(child, plain, html, depth + 1)


def hole(token, gmail_id, get=None) -> dict:
    data = _request('get', GMAIL + '/' + _id(gmail_id), token=token, fn=get, params={'format': 'full'})
    if data.get('id') != gmail_id:
        raise GoogleFehler('Mailzuordnung ungültig.')
    payload = data.get('payload')
    if not isinstance(payload, dict):
        raise GoogleFehler('Mailstruktur ungültig.')
    plain, html = [], []
    _texte(payload, plain, html)
    if plain:
        text = '\n'.join(plain).strip()
    else:
        parser = _HTML()
        parser.feed('\n'.join(html))
        text = re.sub(r'\n{3,}', '\n\n', ''.join(parser.out)).strip()
    if len(text.encode('utf-8')) > 200000:
        raise GoogleFehler('Mailtext zu groß.')
    headers = {str(h.get('name', '')).lower(): str(h.get('value', ''))
               for h in payload.get('headers', []) if isinstance(h, dict)}
    try:
        datum = datetime.fromtimestamp(int(data['internalDate']) / 1000, tz=timezone.utc) if data.get('internalDate') else parsedate_to_datetime(headers['date'])
        if datum.tzinfo is None:
            raise ValueError()
        betreff = str(make_header(decode_header(headers.get('subject', ''))))
    except Exception:
        raise GoogleFehler('Maildatum oder Betreff ungültig.') from None
    return {'gmail_id': gmail_id, 'thread_id': _id(data.get('threadId')), 'von': headers.get('from', '')[:1024],
            'betreff': betreff[:1000], 'datum': datum, 'text': text}


def widerrufe(refresh, post=None) -> None:
    # Nach sofortigem Widerruf in Googles Konto ist das lokale Trennen weiterhin erfolgreich.
    _request('post', 'https://oauth2.googleapis.com/revoke', fn=post, data={'token': refresh},
             erlaubt=(200,), fehler_ok=('invalid_token',))


def _kalender(kalender_id):
    if not isinstance(kalender_id, str) or kalender_id == 'primary' or not 1 <= len(kalender_id) <= 1024 or any(ord(c) < 32 for c in kalender_id):
        raise ValueError('Ungültiger Jobradar-Kalender.')
    return CALENDAR + quote(kalender_id, safe='') + '/events'


def termine(token, von: datetime, bis: datetime, get=None) -> list[dict]:
    if von.tzinfo is None or bis.tzinfo is None or bis < von:
        raise ValueError('Ungültiges Kalenderzeitfenster.')
    return _seiten(CALENDAR + 'primary/events', token,
            {'timeMin': von.isoformat(), 'timeMax': bis.isoformat(), 'singleEvents': 'true', 'maxResults': 250}, 'items', get)


def kalender_termine(token, kalender_id, get=None) -> list[dict]:
    return [event for event in _seiten(_kalender(kalender_id), token, {'maxResults': 250}, 'items', get)
            if isinstance(event.get('extendedProperties'), dict)
            and isinstance(event['extendedProperties'].get('private'), dict)
            and event['extendedProperties']['private'].get('jobradar')]


def lege_an(token, kalender_id, ereignis, post=None) -> str:
    data = _request('post', _kalender(kalender_id), token=token, fn=post, json=ereignis)
    return _id(data.get('id'))


def aendere(token, kalender_id, event_id, ereignis, patch=None):
    _request('patch', _kalender(kalender_id) + '/' + _id(event_id), token=token, fn=patch, json=ereignis)


def loesche(token, kalender_id, event_id, delete=None):
    _request('delete', _kalender(kalender_id) + '/' + _id(event_id), token=token, fn=delete, erlaubt=(204, 404, 410))
