"""Telegram-Nachrichten ohne sensible Protokollausgaben; Konfiguration erst beim Aufruf."""
import os

import requests

_UNSET = object()
GRENZE = 4096
letzter_fehler = None  # None = kein Versandfehler; sonst HTTP-Status der abgelehnten Anfrage (401/403 = Schlüssel), 0 = Netzfehler


def _stuecke(text):
    rest = text
    while rest:
        einheiten, ende = 0, 0
        for i, zeichen in enumerate(rest):
            breite = 2 if ord(zeichen) > 0xffff else 1
            if einheiten + breite > GRENZE:
                break
            einheiten += breite
            ende = i + 1
        if ende < len(rest):
            zeile = rest.rfind('\n', 0, ende)
            if zeile >= 0:
                ende = zeile + 1
        yield rest[:ende]
        rest = rest[ende:]


def sende(text, post=None, token=_UNSET, chat=_UNSET, knopf=None):
    """Ein explizit fehlender Empfänger fällt niemals auf den Systemchat zurück. knopf=(Text, URL) unter dem letzten Stück."""
    global letzter_fehler
    letzter_fehler = None
    token = os.environ.get('TELEGRAM_BOT_TOKEN') if token is _UNSET else token
    chat = os.environ.get('TELEGRAM_CHAT_ID') if chat is _UNSET else chat
    if not token or not chat:
        print('Hinweis: Telegram nicht eingerichtet; nichts gesendet.')
        return False
    if not isinstance(text, str) or not text:
        return False
    try:
        stuecke = list(_stuecke(text))
        for i, stueck in enumerate(stuecke):
            daten = {'chat_id': chat, 'text': stueck, 'disable_web_page_preview': True}
            if knopf and i == len(stuecke) - 1:
                daten['reply_markup'] = {'inline_keyboard': [[{'text': knopf[0], 'url': knopf[1]}]]}
            r = (post or requests.post)(f'https://api.telegram.org/bot{token}/sendMessage', json=daten, timeout=15)
            if not r.ok or r.json().get('ok') is not True:
                letzter_fehler = r.status_code
                print('Hinweis: Telegram-Versand fehlgeschlagen.')
                return False
        return True
    except Exception:
        # RequestException kann die vollständige URL mit Bot-Token enthalten.
        letzter_fehler = 0
        print('Hinweis: Telegram-Versand fehlgeschlagen.')
        return False
