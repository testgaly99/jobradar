"""Vorbereitungsfragen einmal erstellen und zeitlich passende Telegram-Hinweise bestimmen."""
from datetime import timedelta
import json
from pathlib import Path
from urllib.parse import quote

from scraper import claude_cli
from scraper.google_kalender import berlin, basis_url, zeit


def _rest(i, jetzt):
    try:
        rest = zeit(i.get('datum')) - jetzt
    except (ValueError, TypeError):
        return None
    return rest if timedelta(0) < rest <= timedelta(hours=26) else None


def im_fenster(interviews, jetzt):
    return [i for i in interviews if _rest(i, jetzt) is not None]


def faellig(interviews, gesendet, jetzt):
    out = []
    for i in im_fenster(interviews, jetzt):
        art = 'kurz' if _rest(i, jetzt) <= timedelta(hours=2.5) else 'vortag'
        if (i['id'], art) not in gesendet:
            out.append((i, art))
    return out


def fragen(bewerbung, interview, cv_text=None, frage=None):
    # Nur die für die sichtbare Vorbereitung benötigten Felder, keine Mailhistorie.
    daten = {'bewerbung': {k: bewerbung.get(k) for k in ('firma', 'titel', 'snapshot_text')},
             'interview': {k: interview.get(k) for k in ('datum', 'format', 'teilnehmer', 'aufgabe')},
             'cv': cv_text}
    prompt = Path(__file__).with_name('prompts').joinpath('briefing.md').read_text(encoding='utf-8')
    antwort = (frage or claude_cli.frage)(prompt + '\n' + json.dumps(daten, ensure_ascii=False))
    if not isinstance(antwort, dict) or set(antwort) != {'fragen', 'eigene'}:
        raise ValueError('Ungültige Briefing-Antwort.')
    for key, minimum, maximum in [('fragen', 5, 8), ('eigene', 3, 3)]:
        werte = antwort[key]
        if (not isinstance(werte, list) or not minimum <= len(werte) <= maximum
                or any(not isinstance(s, str) or not s.strip() or len(s) > 1000 for s in werte)):
            raise ValueError('Ungültige Briefing-Fragen.')
    return antwort


def nachricht(bewerbung, interview, art, jetzt):
    d = zeit(interview['datum']).astimezone(berlin())
    link = f"{basis_url()}/bewerbung/{quote(bewerbung['id'], safe='')}/briefing/{quote(interview['id'], safe='')}"
    firma, titel = bewerbung['firma'], bewerbung['titel']
    if art == 'vortag':
        tag = 'Heute' if d.date() == jetzt.astimezone(berlin()).date() else 'Morgen'
        return f'{tag} {d:%H:%M} Interview bei {firma} ({titel}) – Briefing öffnen: {link}'
    stunden = max(1, round((d - jetzt).total_seconds() / 3600, 1))
    zahl = f'{stunden:g}'
    return f'In {zahl} Std. Interview bei {firma} ({titel}): {link}'
