"""Gmail sucht selbst; ausschließlich Bewerbungstreffer werden geöffnet und gespeichert."""
import csv
from datetime import date, datetime, timedelta, timezone
from email.utils import parseaddr
import ipaddress
from pathlib import Path
import re
from urllib.parse import urlsplit

from scraper.http import ist_portal

FREEMAIL = {'gmail.com', 'googlemail.com', 'gmx.de', 'gmx.net', 'web.de', 'outlook.com', 'hotmail.com',
            'live.com', 'yahoo.com', 'yahoo.de', 'icloud.com', 'me.com', 'aol.com'}
DOMAIN = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+\Z')


def lade_ats_domains():
    with (Path(__file__).parents[1] / 'data/ats_mail_domains.csv').open(encoding='utf-8', newline='') as stream:
        return {r['domain'] for r in csv.DictReader(stream)}


def _domain(wert):
    if not isinstance(wert, str):
        return None
    wert = wert.strip().lower().removeprefix('www.')
    if len(wert) > 253 or not DOMAIN.fullmatch(wert):
        return None
    try:
        ipaddress.ip_address(wert)
        return None
    except ValueError:
        return wert


def domains_fuer(bewerbung: dict, kontakte: list[dict], mail_absender: list[str], ats: set[str]) -> list[str]:
    domains = list(bewerbung.get('firma_domains') or [])
    domains += [parseaddr(str(k.get('email') or ''))[1].rsplit('@', 1)[-1] for k in kontakte]
    domains += [parseaddr(v)[1].rsplit('@', 1)[-1] for v in mail_absender if isinstance(v, str)]
    try:
        link = urlsplit(bewerbung.get('link') or '')
        if link.scheme in ('http', 'https') and link.hostname:
            domains.append(link.hostname)
    except ValueError:
        pass
    result = []
    for value in domains:
        domain = _domain(value)
        if (domain and domain not in result and not ist_portal(domain)
                and not any(domain == f or domain.endswith('.' + f) for f in FREEMAIL | ats)):
            result.append(domain)
    return result[:50]


def anfrage(bewerbung, domains, ats, seit: date) -> str:
    # Firmennamen als Literal begrenzen: fremde Suchoperatoren können keine Postfachsuche erweitern.
    firma = re.sub(r'[^\w\säöüÄÖÜß&.+-]', ' ', str(bewerbung.get('firma') or ''), flags=re.UNICODE)
    firma = ' '.join(firma.split())[:300]
    domains = [d for v in domains if (d := _domain(v)) and not ist_portal(d) and d not in FREEMAIL]
    ats = sorted(d for v in ats if (d := _domain(v)))
    if not firma or not ats:
        raise ValueError('Firma oder Bewerbungssystem-Domains fehlen.')
    portal = '(from:(' + ' OR '.join(ats) + ') "' + firma + '")'
    return 'after:' + seit.strftime('%Y/%m/%d') + ' (' + (
        'from:(' + ' OR '.join(domains) + ') OR ' + portal if domains else portal[1:-1]) + ')'


def laufend(app, jetzt=None):
    jetzt = jetzt or datetime.now(timezone.utc)
    if app.get('status') in ('beworben', 'eingang_bestaetigt', 'im_gespraech', 'angebot'):
        return True
    if app.get('status') != 'gemerkt' or not app.get('helfer_geoeffnet_am'):
        return False
    try:
        datum = datetime.fromisoformat(app['helfer_geoeffnet_am'].replace('Z', '+00:00'))
        return datum.tzinfo is not None and jetzt - timedelta(days=14) <= datum <= jetzt
    except (ValueError, TypeError):
        return False


def sammle(token, bewerbungen, db, api) -> int:
    jetzt = getattr(db, 'jetzt', None) or datetime.now(timezone.utc)
    letzter = getattr(db, 'letzter_lauf', None)
    seit = (datetime.fromisoformat(letzter.replace('Z', '+00:00')).date() - timedelta(days=1)
            if letzter else (jetzt - timedelta(days=30)).date())
    ats, kandidaten = lade_ats_domains(), {}
    bekannte = db.bekannte_mail_ids()
    for app in bewerbungen:
        if not laufend(app, jetzt):
            continue
        domains = domains_fuer(app, db.kontakte(app['id']), db.mail_absender(app['id']), ats)
        if domains != (app.get('firma_domains') or []):
            db.speichere_domains(app['id'], domains)
        for gmail_id in api.suche(token, anfrage(app, domains, ats, seit)):
            if gmail_id not in bekannte:
                ids = kandidaten.setdefault(gmail_id, [])
                if app['id'] not in ids:
                    ids.append(app['id'])
    for gmail_id, ids in kandidaten.items():
        mail = api.hole(token, gmail_id)
        datum = mail.get('datum')
        if isinstance(datum, datetime):
            mail['datum'] = datum.isoformat()
        db.speichere_mail({**mail, 'application_id': None, 'kandidaten': ids})
    return len(kandidaten)
