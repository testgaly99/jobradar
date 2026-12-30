"""Einmalige, fortsetzbare Einrichtung über offizielle Karriereseiten."""
from collections import defaultdict
from datetime import date
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import time
import csv
import hashlib
import json
import contextlib
import io
import os
import sys
import traceback
from urllib.parse import urldefrag, urljoin, urlsplit

import requests

from scraper import http
from scraper.abschnitte import text_aus_html
from scraper.ats import ADAPTER, liste, sitemap
from scraper.ats_erkennung import erkenne_portal
from scraper.companies import lade_unternehmen, wende_korrekturen_an
from scraper.fehler import DatenbankFehler, kurzfehler
from scraper import stellenseite, telegram
from scraper.filter import relevant_fuer_firma
from scraper.lauf import _anhaengen, abschliessen, ist_fremd, ist_zugang
from scraper.http import ist_portal, registrierbare_domain as _regdom
from scraper.nachruesten import pruefe_ziel
from scraper.ortsbeleg import mit_ort
from scraper.portal_probe import plattform, phenom_basis
from scraper.quellen import websites as _websites
from scraper.ranglisten_holen import lies_json, schreibe_json, schreibe_firmen
from scraper.run import _schreibe_text

def _neuer_stand():
    return {"fremd": [], "eigene": [], "oeffentlich": 0, "privat": 0, "arbeit_oeffentlich": False, "arbeit_privat": False}


# Was der Lauf für sein Ergebnis merkt; lauf() setzt es zurück. Zahlen und Phasentexte, nie Namen (öffentliches Log); `eigene` hält Ausnahmen, die nur über kurzfehler ausgegeben werden.
LAUFSTAND = _neuer_stand()


def _fange(phase, e):
    """Fremder Ausfall = Teilergebnis (nur Typ/Status/Code), alles andere ist unser Fehler und wird nie verschluckt."""
    if ist_fremd(e):
        LAUFSTAND["fremd"].append(f"{phase}: {kurzfehler(e)}")
    else:
        LAUFSTAND["eigene"].append(e)


PFADE = ['', '/karriere', '/careers', '/jobs', '/de/karriere', '/en/careers']
# Suche (Plan 2026-11-24): Karriere-Links auch auf andere Adressen, Unteradressen, Sitemap/Stellenliste mit JobPosting
SUCHVERSION = 3  # Q1053/Q1061 (26.12.2026): Stellenseiten ohne JobPosting werden lesbar, alle nicht aktiven Firmen einmal neu einrichten
UNTERADRESSEN = ('jobs', 'karriere', 'careers', 'career')
MAX_SEITEN, MAX_TIEFE, MAX_SITEMAPS, PROBE_NEU = 25, 3, 8, 20
BUDGET_MIN = 285  # einzige Zeitzahl; Schritt 330, Job 350
BUDGET_S = BUDGET_MIN * 60  # danach keine Anfrage mehr (http.frist)
KARRIERE = re.compile(r'karriere|career|jobs?(?:[./_-]|$)|stellen|join-?us|arbeiten-bei|createyourown', re.I)
NICHT_FOLGEN = re.compile(r'linkedin|xing|stepstone|indeed|facebook|instagram|youtube|twitter|tiktok|pinterest'
                          r'|glassdoor|kununu|wikipedia|apps\.apple|play\.google|whatsapp\.com|(?:^|[/.])(?:x\.com|threads\.(?:net|com)|t\.me)(?:/|$)', re.I)
_STELLENWORT = r'(?:job|jobs|stelle|stellen|stellenangebote?|stellenboerse|jobdetail|job-detail|offer|position|vacancy|requisition)s?'
STELLE = re.compile(rf'/{_STELLENWORT}/[^/?#]{{3,}}|[?&]job[_-]?id=\w', re.I)
LISTENENDE = re.compile(r'/(?:jobs|stellen|search|suche)/?$', re.I)
PORTAL_HOSTS = {
    'workday': r'(?:^|\.)myworkdayjobs\.com$|\.wd\d+\.myworkdaysite\.com$',
    'successfactors': r'(?:^|\.)successfactors\.(?:com|eu)$|^jobs\.sap\.com$',
    'smartrecruiters': r'(?:^|\.)smartrecruiters\.com$',
    'lever': r'(?:^|\.)eu\.lever\.co$',  # nur EU-Konten; jobs.lever.co erkennt ats_erkennung
    'softgarden': r'(?:^|\.)softgarden\.io$',
    'join': r'(?:^|\.)join\.com$',
}


def portal_art(url):
    try:
        host = (urlsplit(url).hostname or '').lower()
    except ValueError:
        return None
    return next((art for art, muster in PORTAL_HOSTS.items() if re.search(muster, host)), None)


def ohne_marken(html):
    """„<![ endif]-->“ und Ähnliches (Reste von Word und altem Internet Explorer) lassen HTMLParser mit AssertionError abbrechen.
    Nur entschärfen, nicht löschen: „<![endif]-->“ schließt auch „<!--[if IE]>“, sonst fehlen alle Links dahinter."""
    return html.replace('<![', ' [')


class _Links(HTMLParser):
    def __init__(self, html, basis):
        super().__init__(convert_charrefs=True)
        self.links, self.basis = [], basis
        self.feed(ohne_marken(html))

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            for k, v in attrs:
                if k == 'href' and v:
                    try:
                        url = urljoin(self.basis, v)
                        if urlsplit(url).scheme == 'https':
                            self.links.append(url)
                    except ValueError:  # z. B. „https://[5f29bb9e]/…“ (TK Elevator): Link überspringen
                        pass


def portal_links(html, basis):
    result = {}
    for url in dict.fromkeys(_Links(html, basis).links + _quelltext_adressen(html)):
        e = erkenne_portal(url)
        if e.status == 'erkannt':
            k = e.kandidat
            result.setdefault((k.ats_typ, k.ats_id), dict(ats_typ=k.ats_typ, ats_id=k.ats_id, careers_url=url))
        elif re.fullmatch(r'[a-z0-9-]+\.recruitee\.com', urlsplit(url).hostname or ''):
            kennung = urlsplit(url).hostname
            result.setdefault(('recruitee', kennung), dict(ats_typ='recruitee', ats_id=kennung, careers_url=url))
    return list(result.values())


def _quelltext_adressen(html):
    # Nur echte Einbettungen oder Job-Konfigurationen, keine ausgeschriebenen Kunden-URLs im Seitentext.
    teile = re.findall(r'<(?:iframe|script)\b[^>]*\bsrc\s*=\s*["\']([^"\']+)["\']', html, re.I)
    for script in re.findall(r'<script\b[^>]*>(.*?)</script\b[^>]*>', html, re.I | re.S):
        if re.search(r'boards?\.greenhouse|ashbyhq|personio|recruitee|phApp', script, re.I):
            teile.append(script)
    if 'phApp.ddo' in html:
        teile += re.findall(r'<link\b[^>]*href\s*=\s*["\']([^"\']+)["\']', html, re.I)
    result = []
    for url in re.findall(r'https://[^\s"\'<>\\]+', unescape(' '.join(teile)).replace('\\/', '/')):
        try:
            if urlsplit(url).hostname:
                result.append(url)
        except ValueError:
            continue
    return result


def anbieter_im_quelltext(html: str) -> tuple[str, str | None] | None:
    kandidaten = portal_links(html, 'https://ungueltig.example/')
    if kandidaten:
        k = kandidaten[0]
        return k['ats_typ'], k['ats_id']
    typ = plattform(html)
    if typ in ('phenom', 'radancy'):
        if typ == 'phenom':
            for url in _quelltext_adressen(html):
                if basis := phenom_basis(url):
                    return typ, basis[0]
        return typ, None
    for url in _quelltext_adressen(html):
        host = urlsplit(url).hostname or ''
        if typ := portal_art(url):
            if typ in ('workday', 'successfactors'):
                return typ, None
        for typ, muster in (
            ('avature', r'(?:^|\.)avature\.(?:net|com)$'),
            ('eightfold', r'(?:^|\.)eightfold\.ai$'),
            ('greenhouse', r'(?:^|\.)greenhouse\.io$'),
            ('personio', r'(?:^|\.)jobs\.personio\.de$'),
            ('ashby', r'^jobs\.ashbyhq\.com$'),
            ('recruitee', r'(?:^|\.)recruitee\.com$'),
        ):
            if re.search(muster, host):
                return typ, None
    return None


class _Robots:
    """robots.txt je Host höchstens einmal lesen; 4xx = keine robots.txt (None), andere Fehler gehen durch."""
    def __init__(self, holen):
        self.holen, self.texte = holen, {}

    def text(self, basis):
        if basis not in self.texte:
            try:
                self.texte[basis] = self.holen(basis + '/robots.txt').text
            except requests.HTTPError as exc:
                if not 400 <= getattr(exc.response, 'status_code', 0) < 500:
                    raise
                self.texte[basis] = None
        return self.texte[basis]


def _stellenseite(holen, url):
    """Trägt die Seite eine Stelle? JobPosting (JSON-LD/Microdata), Avatures Feldstruktur oder eine Seite, die ohne beides lesbar ist."""
    try:
        seite = holen(url).text
    except Exception:
        return False
    try:
        sitemap._jobposting(seite)
        return True
    except ValueError:
        return (('article__content__view__field' in seite and 'og:title' in seite)
                or bool(_merkmal(url)) and stellenseite.ist_stellenseite(seite, url))


def _merkmal(url):
    m = re.search(rf'/{_STELLENWORT}/', urlsplit(url).path, re.I)
    return m.group(0) if m else ''


def _stellenadressen(locs):
    """Stellenadressen nach Muster; sonst Adressen wie Mercedes' „…-titel-235908-mer00047kx“ (Probe entscheidet)."""
    treffer = [x for x in locs if STELLE.search(urlsplit(x).path + '?' + urlsplit(x).query)
               and not LISTENENDE.search(urlsplit(x).path)]
    return treffer or [x for x in locs if re.search(r'/[^/]*-[^/]*-[^/]*\d{4,}[^/]*/?$', urlsplit(x).path)]


def _bestaetigt(holen, adressen):
    """Bis zu 4 Proben verteilt über die Liste; mindestens 2 (bei nur einer Adresse: 1) tragen eine Stelle.
    Einzelne Nicht-Stellen wie „…/jobs/suchen“ kippen so nicht die ganze Quelle."""
    n = len(adressen)
    proben = list(dict.fromkeys(adressen[i] for i in (n // 2, n // 3, (2 * n) // 3, n - 1)))
    noetig, treffer = min(2, len(proben)), 0
    for i, u in enumerate(proben):
        treffer += _stellenseite(holen, u)
        if treffer >= noetig:
            return True
        if treffer + len(proben) - i - 1 < noetig:
            return False
    return False


def _regionsrang(url):
    p = urlsplit(url).path.lower()
    if re.search(r'(?:^|[/_.-])(?:de[_-]de|de)(?:[/_.-]|$)|germany|deutschland', p):
        return 0
    if re.search(r'(?:^|[/_.-])(?:global|int|intl|www)(?:[/_.-]|$)', p) or p.count('/') <= 1:
        return 1
    if re.fullmatch(r'/(?:en[_-](?:us|gb)|en)/[^/]*', p):  # nur Sprache, kein Land davor (nicht „my/en“)
        return 2
    return 3


def _sitemap_quelle(basis, holen, robots):
    """Stellen-Sitemap eines Hosts: aus robots.txt (gleiche Firma) oder /sitemap.xml, bestätigt durch zwei Stellenseiten."""
    text = robots.text(basis) or ''
    karten = [l.split(':', 1)[1].strip() for l in text.splitlines() if l.lower().startswith('sitemap:')]
    karten = [k for k in karten if urlsplit(k).scheme == 'https'
              and _regdom(urlsplit(k).hostname) == _regdom(urlsplit(basis).hostname)] or [basis + '/sitemap.xml']
    # Eine Sitemap je Region (DHL: africa/ar, apac/en …): deutsche zuerst, dann global/englisch, sonst die erste
    karten.sort(key=_regionsrang)
    for karte in karten[:3]:
        ziele, n, adressen, fund = [karte], 0, [], karte
        while ziele and n < MAX_SITEMAPS and not adressen:
            z = ziele.pop(0)
            n += 1
            try:
                w = sitemap.xml_aus(holen(z).content)
            except http.VerbotenDurchRobots:
                raise
            except Exception:
                continue
            locs = [urljoin(z, e.text.strip()) for e in w.iter() if e.tag.endswith('loc') and e.text]
            if w.tag.endswith('sitemapindex'):
                vorne = [x for x in locs if re.search(r'job|stelle|position|career|vacanc', x, re.I)]
                ziele = vorne[:6] + ziele + [x for x in locs if x not in vorne][:3]
            else:
                adressen, fund = _stellenadressen(locs), z
        if adressen and _bestaetigt(holen, adressen):
            merkmal = _merkmal(adressen[0])
            # Ohne Stellenwort in der Adresse würde '' jede Seite der Website treffen: dann nur die Teil-Sitemap der Stellen
            return dict(ats_typ='sitemap', ats_id=(karte if merkmal else fund) + '#' + merkmal, careers_url=basis)
    return None


def _listen_quelle(seiten_url, links, holen):
    """Seite listet mindestens drei Stellen desselben Hosts mit gemeinsamem Merkmal (Avature, rexx …)."""
    host = urlsplit(seiten_url).hostname
    stellen = list(dict.fromkeys(l for l in links if urlsplit(l).hostname == host and _merkmal(l)
                                 and STELLE.search(urlsplit(l).path) and not LISTENENDE.search(urlsplit(l).path)))
    if len(stellen) < 3 or not any(liste._blaetterseite(l, seiten_url) for l in links) or not _bestaetigt(holen, stellen):
        return None
    return dict(ats_typ='liste', ats_id=urldefrag(seiten_url)[0] + '#' + _merkmal(stellen[0]), careers_url=seiten_url)


_SUCHSEITE = re.compile(r'jobsuche|job-?search|search-?jobs|jobs?/search|stellenangebote|stellenboerse|stellenbörse'
                        r'|offene-stellen|jobboerse|vacancies|openings|jobangebote|alle-jobs|all-jobs|/jobs/?$|/suche', re.I)


_GENERISCH = {'global', 'gruppe', 'group', 'jobs', 'job', 'karriere', 'careers', 'career', 'the', 'my', 'www', 'home',
              'corporate', 'company', 'de', 'en', 'abc', 'go', 'app', 'web', 'info', 'online', 'service', 'portal'}


def _gleiche_firma(a, b):
    """Gleiche Firma: gleiche registrierbare Domain, oder gleiche Marke mit Länderendung bzw. .com/.net/.org
    (bertelsmann.de ~ bertelsmann.com). Nie bei eigenen Endungen (global.honda) oder generischen Wörtern (abc, global)."""
    da, db = _regdom(a), _regdom(b)
    if not da or not db:
        return False
    if da == db:
        return True
    (ma, _, ta), (mb, _, tb) = da.partition('.'), db.partition('.')
    normal = lambda t: len(t) == 2 or t in ('com', 'net', 'org') or (t.count('.') == 1 and len(t.split('.')[-1]) == 2)
    return ma == mb and ma not in _GENERISCH and len(ma) >= 4 and normal(ta) and normal(tb)


def _vorrang(link):
    """Erst Links, die nach Stellensuche aussehen, dann Karriere-Hosts, dann der Rest (Grenze MAX_SEITEN)."""
    t = urlsplit(link)
    return 0 if _SUCHSEITE.search(t.path + '?' + t.query) else 1 if (t.hostname or '').split('.')[0] in UNTERADRESSEN else 2


def marken_adressen(website: str) -> list[str]:
    host = urlsplit(website).hostname or ''
    marke = _regdom(host).partition('.')[0]
    if marke in _GENERISCH or len(marke) < 4 or not re.fullmatch(r'[a-z0-9-]+', marke):
        return []
    hosts = [f'{marke}.{ende}' for ende in ('com', 'de', 'group')]
    hosts += [f'{marke}-group.com', f'jobs.{marke}.com', f'careers.{marke}.com',
              f'karriere.{marke}.de', f'{marke}.jobs', f'{marke}-jobs.com', f'jobs-{marke}.com']
    return [f'https://{h}' for h in dict.fromkeys(hosts) if h != host.removeprefix('www.')]


def _suche(url, holen, robots, budget=MAX_SEITEN):
    """Breitensuche ab der Website: Unteradressen, übliche Pfade, Karriere-Links (auch fremde Hosts der Firma)."""
    start = urlsplit(url)
    basis, dom = f'https://{start.netloc}', _regdom(start.hostname)
    # Unteradressen nur auf der eigenen Domain: geratene Adressen auf <marke>.com gehören oft Fremden (abc.xyz -> careers.abc.com)
    ziele = [(url, 0)] + [(f'https://{s}.{dom}/', 1) for s in UNTERADRESSEN if f'{s}.{dom}' != start.hostname]
    ziele += [(basis + p, 1) for p in PFADE if basis + p != url]
    besucht, geprueft, sitemap_hosts, gesperrt = set(), set(), set(), set()
    e = dict(kandidaten={}, unbekannt=[], verboten=False, abgelehnt=False, erreicht=0,
             diagnose='nur_javascript')
    while ziele and len(besucht) < budget:
        ziel, tiefe = ziele.pop(0)
        if ziel in besucht or ist_portal(urlsplit(ziel).hostname or '') or urlsplit(ziel).hostname in gesperrt:
            continue
        besucht.add(ziel)
        try:
            antwort = holen(ziel)
        except http.Jobportal:  # Weiterleitung auf ein Portal: kein robots-Verbot der Firma
            continue
        except http.VerbotenDurchRobots:
            e['verboten'] = True
            continue
        except requests.HTTPError as exc:
            if getattr(exc.response, 'status_code', 0) == 403:  # Q288: Absage gilt für den ganzen Host, nie umgehen
                h = urlsplit(ziel).hostname or ''
                gesperrt.add(h)
                # Ausnahme, wenn die Hauptadresse oder eine Karriere-Adresse der Firma ablehnt (Telekom: careers.telekom.com)
                e['abgelehnt'] |= h == start.hostname or (h.split('.')[0] in UNTERADRESSEN and _gleiche_firma(h, dom))
            continue
        except Exception:
            continue  # ein üblicher Pfad oder eine Unteradresse kann fehlen
        seiten_url = getattr(antwort, 'url', None) or ziel
        if ist_portal(urlsplit(seiten_url).hostname or ''):
            continue  # Weiterleitung auf ein Jobportal: nie verwenden
        e['erreicht'] += 1
        sichtbar = re.sub(r'<(script|style)\b[^>]*>.*?</\1\b[^>]*>', '', antwort.text, flags=re.I | re.S)
        if text_aus_html(sichtbar).strip() and e['diagnose'] == 'nur_javascript':
            e['diagnose'] = 'kein_karriere_link'
        if anbieter := anbieter_im_quelltext(antwort.text):
            typ, kennung = anbieter
            if typ != 'lever':  # Migration 040 kennt den Wert nicht; der Treffer steht ohnehin in kandidaten
                e['diagnose'] = 'anbieter_' + typ
            if typ == 'phenom' and kennung and _gleiche_firma(urlsplit(kennung).hostname, urlsplit(seiten_url).hostname):
                e['kandidaten'][(typ, kennung)] = dict(ats_typ=typ, ats_id=kennung, careers_url=seiten_url)
        if portal_art(seiten_url):
            e['unbekannt'].append(seiten_url)
        for k in portal_links(antwort.text, seiten_url):
            e['kandidaten'][(k['ats_typ'], k['ats_id'])] = k
        links = _Links(antwort.text, seiten_url).links
        for link in links:
            t = urlsplit(link)
            if portal_art(link):
                e['unbekannt'].append(link)
            elif t.hostname == urlsplit(seiten_url).hostname and '/job/' in t.path and t.hostname not in sitemap_hosts:
                sitemap_hosts.add(t.hostname)
                k = _sitemap_portal(seiten_url, holen, robots=robots)
                if k:
                    e['kandidaten'][(k['ats_typ'], k['ats_id'])] = k
            elif (tiefe < MAX_TIEFE and link not in besucht and not NICHT_FOLGEN.search(link)
                  and not ist_portal(t.hostname or '') and KARRIERE.search((t.hostname or '') + t.path)
                  # fremde Adressen nur von Seiten der Firma aus; innerhalb einer erreichten Gruppen-Domain weiter
                  and (_gleiche_firma(dom, urlsplit(seiten_url).hostname) or _gleiche_firma(dom, t.hostname))
                  or (tiefe < MAX_TIEFE and link not in besucht and not ist_portal(t.hostname or '')
                      and _regdom(t.hostname) == _regdom(urlsplit(seiten_url).hostname)
                      and KARRIERE.search((t.hostname or '') + t.path) and not NICHT_FOLGEN.search(link))):
                ziele.append((urldefrag(link)[0], tiefe + 1))
        ziele.sort(key=lambda z: (z[1], _vorrang(z[0])))  # stabil: gleiche Tiefe, Stellensuche zuerst
        if e['kandidaten']:
            break  # nicht unterstützte Portal-Links (SuccessFactors-Server …): weitersuchen, z. B. nach jobs.lidl.de
        host = f'https://{urlsplit(seiten_url).hostname}'
        if host not in geprueft:
            geprueft.add(host)
            try:
                q = _sitemap_quelle(host, holen, robots)
            except http.VerbotenDurchRobots:
                e['verboten'], q = True, None
            except Exception:
                q = None
            if q:
                e['kandidaten'][(q['ats_typ'], q['ats_id'])] = q
                break
        q = _listen_quelle(seiten_url, links, holen)
        if q:
            e['kandidaten'][(q['ats_typ'], q['ats_id'])] = q
            break
    return dict(e, seiten=len(besucht))


def _sitemap_portal(url, holen, stellenpfad='/job/', robots=None):
    art = portal_art(url)
    if art and art != 'successfactors':  # Q708: Workday rechtlich ausgesetzt (vorher Q76 Sitemap-Weg)
        return None
    t = urlsplit(url)
    basis = f'https://{t.netloc}'
    text = (robots or _Robots(holen)).text(basis)
    if text is None:
        return None  # ohne robots.txt bietet die Seite keine Sitemap an
    robots = http.Robots(text)
    if not robots.can_fetch(http.USER_AGENT, basis + stellenpfad):
        return None
    sitemaps = robots.site_maps() or []
    sitemaps = [s for s in sitemaps if urlsplit(s).scheme == 'https' and urlsplit(s).hostname == t.hostname]
    if not sitemaps:
        return None
    return dict(ats_typ='sitemap', ats_id=sitemaps[0] + '#' + stellenpfad, careers_url=url)


def _finde_portal(firma, holen=None):
    echt = holen or http.hole
    pruefung = host_pruefung(sperrhosts(firma))
    def sicher(url):
        pruefung(url)
        return echt(url)
    with http.zielschutz(pruefung), http.zielschutz(pruefe_ziel, gepinnt=True):
        return _finde_portal_geprueft(firma, sicher)


def hostname(url):
    try:
        return (urlsplit(http._adresse(url)[0]).hostname or '').encode('idna').decode('ascii').lower().rstrip('.')
    except (ValueError, UnicodeError):
        return ''


def sperrhosts(firma):
    hosts = set((firma.get('_suchstand') or {}).get('gesperrte_hosts', []))
    if (firma.get('status_grund') or '').startswith(('robots.txt verbietet Abruf', 'lehnt Abruf ab (403)', 'Website ist ein Jobportal')):
        # Steht die Karriereseite schon einzeln im Vermerk, hat nur sie abgelehnt: Die Website bleibt lesbar.
        if hostname(firma.get('careers_url')).removeprefix('www.') not in hosts - {''}:
            hosts.update(hostname(firma.get(k)) for k in ('website', 'careers_url'))
    return {h.removeprefix('www.') for h in hosts} - {''}  # www. und Hauptdomain gelten als derselbe Host


def host_pruefung(hosts):
    def pruefe(url):
        if hostname(url).removeprefix('www.') in hosts:
            raise http.VerbotenDurchRobots('Gespeicherte Hostsperre')
    return pruefe


def _finde_portal_geprueft(firma, holen=None):
    holen = holen or http.hole
    result = dict(firma, status='offen', aktiv='nein', status_grund='Karriereseite nicht gefunden')
    result.pop('ats_typ', None)
    result.pop('ats_id', None)
    result.pop('diagnose', None)
    url = firma.get('careers_url') or firma.get('website')
    if not url:
        return dict(result, status_grund='keine Website bekannt', diagnose='keine_website')
    if hostname(url).removeprefix('www.') in sperrhosts(firma):
        return dict(result, status_grund=firma.get('status_grund') or 'robots.txt verbietet Abruf')
    if ist_portal(urlsplit(url).hostname or ''):  # LinkedIn, StepStone, Indeed …: nie abrufen
        return dict(result, status_grund='Website ist ein Jobportal (nicht abgerufen)')
    kandidaten, unbekannt, verboten, abgelehnt, erreicht = {}, [], False, False, 1
    marken = []
    robots = _Robots(holen)
    try:
        direkt = erkenne_portal(url)
        if direkt.status == 'erkannt':
            k = direkt.kandidat
            kandidaten[(k.ats_typ, k.ats_id)] = dict(ats_typ=k.ats_typ, ats_id=k.ats_id, careers_url=url)
        elif portal_art(url):
            unbekannt.append(url)
        else:
            e = _suche(url, holen, robots)
            if not e['kandidaten'] and not e['verboten'] and not e['abgelehnt']:
                original = urlsplit(firma.get('website') or url).hostname
                for kandidat in marken_adressen(firma.get('website') or url):
                    if e['seiten'] >= MAX_SEITEN:
                        break
                    e['seiten'] += 1
                    try:
                        seite = holen(kandidat)
                    except Exception:
                        continue
                    ziel = getattr(seite, 'url', None) or kandidat
                    links = _Links(seite.text, ziel).links
                    # Geratene Hosts brauchen Firmenbezug; ein fremdes Impressum widerlegt die Namensähnlichkeit.
                    if any('impressum' in l.lower() and not _gleiche_firma(urlsplit(l).hostname, original) for l in links):
                        continue
                    if not (_regdom(urlsplit(ziel).hostname) == _regdom(original)
                            or any(_regdom(urlsplit(l).hostname) == _regdom(original) for l in links)):
                        continue
                    neu = _suche(kandidat, lambda u: seite if u == kandidat else holen(u), robots,
                                 budget=MAX_SEITEN - e['seiten'] + 1)
                    e['seiten'] += neu['seiten'] - 1
                    if neu['kandidaten']:
                        marken.extend(neu['kandidaten'].values())
                    e['erreicht'] += neu['erreicht']
                    if not e['diagnose'].startswith('anbieter_'):
                        e['diagnose'] = neu['diagnose'] if neu['diagnose'].startswith('anbieter_') else 'andere_endung_ohne_stellen'
            kandidaten.update(e['kandidaten'])
            # Eine bestätigte eigene Quelle (Stellenseiten mit JobPosting) schlägt bloße Links auf fremde Portale
            if not any(k[0] in ('sitemap', 'liste') for k in e['kandidaten']):
                unbekannt += e['unbekannt']
            verboten, abgelehnt, erreicht = e['verboten'], e['abgelehnt'], e['erreicht']
            result['diagnose'] = e['diagnose']
        ungeklaert = {}
        for link in dict.fromkeys(unbekannt):
            try:
                k = _sitemap_portal(link, holen, robots=robots)
            except http.VerbotenDurchRobots:
                verboten = True; k = None
            if k:
                kandidaten[(k['ats_typ'], k['ats_id'])] = k
            else:
                t = urlsplit(link)
                ungeklaert[(t.hostname, t.path.strip('/').split('/')[0])] = link
        if len(kandidaten) + len(ungeklaert) > 1:
            result['status_grund'] = 'mehrere Portale: ' + ', '.join([k[0] for k in kandidaten] + sorted({portal_art(u) or 'sonstige' for u in ungeklaert.values()}))
            result['diagnose'] = 'mehrere_portale'
            return result
        if not kandidaten:
            if marken:
                return dict(result, marken_kandidaten=marken)
            if unbekannt:
                result.update(status='portal_nicht_unterstuetzt', careers_url=unbekannt[0],
                              status_grund=portal_art(unbekannt[0]) or 'sonstige')
                if portal_art(unbekannt[0]) in ('workday', 'successfactors'):
                    result['diagnose'] = 'anbieter_' + portal_art(unbekannt[0])
            elif abgelehnt:  # Q288: 403 auf den ehrlichen User-Agent gilt wie ein Verbot und bleibt auch neben einem robots-Verbot sichtbar
                result['status_grund'] = 'lehnt Abruf ab (403)'
            elif verboten:
                result['status_grund'] = 'robots.txt verbietet Abruf'
            elif not erreicht:
                result['status_grund'] = 'Website nicht erreichbar'
                result['diagnose'] = 'nicht_erreichbar'
            if verboten or abgelehnt:
                result.pop('diagnose', None)
            return result
        k = next(iter(kandidaten.values()))
        result.update(k)
        result.pop('diagnose', None)
    except http.VerbotenDurchRobots:
        result['status_grund'] = 'robots.txt verbietet Abruf'
        result.pop('diagnose', None)
    except Exception as exc:
        result['status_grund'] = 'Probe fehlgeschlagen: ' + kurzfehler(exc)
    return result


def finde_portal(website, holen=None):
    """Nur Portal finden: keine Probe, keine Firma oder gemeinsame Stelle speichern."""
    ergebnis = _finde_portal({'website': website}, holen)
    if ergebnis.get('ats_typ') and ergebnis.get('ats_id'):
        return {'typ': ergebnis['ats_typ'], 'id': ergebnis['ats_id']}
    return None


def richte_ein(firma, holen=None, adapter=None, ats_korrektur=None):
    ergebnis = _richte_ein(firma, holen, adapter, ats_korrektur)
    # Q1054: Eine bekannte Quelle überlebt jede erfolglose Neusuche (sonst verlor z. B. AMD nach 7 Tagen Timeout die Adresse).
    if ergebnis.get('status') != 'aktiv' and firma.get('careers_url') and firma.get('ats_typ') and not ergebnis.get('ats_typ'):
        ergebnis.update({k: firma.get(k, '') for k in ('careers_url', 'ats_typ', 'ats_id')})
        if ergebnis.get('status_grund') == 'Karriereseite nicht gefunden':
            ergebnis['status_grund'] = 'Quelle defekt, Neusuche erfolglos'
    return ergebnis


def _richte_ein(firma, holen=None, adapter=None, ats_korrektur=None):
    adapter = ADAPTER if adapter is None else adapter
    result = _finde_portal(firma, holen)
    marken = result.pop('marken_kandidaten', [])
    if marken and not ats_korrektur:
        for kandidat in marken:
            ergebnis = _probe(dict(result, **kandidat), adapter)
            if ergebnis.get('status') == 'aktiv':
                return ergebnis
        return result  # Geratene, leere Boards niemals als neue Startadresse speichern.
    if ats_korrektur:
        result.update({feld: ats_korrektur.get(feld, firma.get(feld) or result.get(feld))
                       for feld in ('ats_typ', 'ats_id')})
    if not result.get('ats_typ') or not result.get('ats_id'):
        return result
    robots = lambda f: (f.get('status_grund') or '').startswith('robots.txt verbietet Abruf')
    if ats_korrektur and robots(result) and not robots(firma):
        result['status_grund'] = ''  # nur das Urteil der Suche über geratene Pfade („/“); gespeicherte Sperren bleiben
    return _probe(result, adapter)


def _probe(result, adapter):
    k = result
    try:
        if k['ats_typ'] not in adapter:
            return dict(result, status='portal_nicht_unterstuetzt', status_grund=k['ats_typ'])
        with probegrenzen(), http.zielschutz(host_pruefung(sperrhosts(result))), http.zielschutz(pruefe_ziel, gepinnt=True):
            antwort = adapter[k['ats_typ']](k['ats_id'])
        if not isinstance(antwort, list):
            raise ValueError('Ungültige Probeantwort')
        # Bekannte („unveraendert“) gibt es in der Einrichtung nicht; „vertagt“ = Tagesgrenze/429, kein Defekt
        stellen = [s for s in antwort if not (isinstance(s, dict) and 'uebersprungen' in s)]
        if any(not isinstance(s, dict) or 'titel' not in s for s in stellen):
            raise ValueError('Ungültige Probeantwort')
        if not stellen and len(antwort) > len(stellen):
            return dict(result, status='offen', aktiv='nein', status_grund='Ratenbegrenzung, später erneut')
        relevant = any(relevant_fuer_firma(mit_ort(s, result, {}), result)[0] for s in stellen)
        # Probe nur ein Ausschnitt (Grenze erreicht)? Dann ist „keine Stellen in DE“ nicht bewiesen: aktiv, der
        # Tägliche Lauf filtert jede Stelle ohnehin nach Ort und Titel.
        relevant = relevant or (bool(stellen) and len(antwort) > len(stellen))
        result.update(status='aktiv' if relevant else 'keine_stellen_de', aktiv='ja' if relevant else 'nein',
                      status_grund='' if relevant else 'keine passenden Stellen in DE/remote')
        result.pop('diagnose', None)
    except http.VerbotenDurchRobots:
        result['status_grund'] = 'robots.txt verbietet Abruf'
    except Exception as exc:
        result['status_grund'] = 'Probe fehlgeschlagen: ' + kurzfehler(exc)
    return result


@contextlib.contextmanager
def probegrenzen():
    """Probe in der Einrichtung: höchstens PROBE_NEU Stellenseiten und wenige Listenseiten (nicht der Tägliche Lauf)."""
    alt = sitemap.MAX_NEU, liste.MAX_SEITEN
    sitemap.MAX_NEU, liste.MAX_SEITEN = PROBE_NEU, 5
    try:
        yield
    finally:
        sitemap.MAX_NEU, liste.MAX_SEITEN = alt


def _quellenkorrekturen(pfad):
    """Nur wirksame Quellenänderungen zählen, nicht Zeilenfolge, Quellenhinweis oder Firmenmetadaten."""
    if not Path(pfad).exists():
        return {}
    korrekturen = defaultdict(dict)
    with open(pfad, encoding='utf-8-sig', newline='') as f:
        for z in csv.DictReader(f):
            if z['feld'] in {'website', 'careers_url', 'ats_typ', 'ats_id'}:
                korrekturen[z['name']][z['feld']] = z['wert']
    return dict(korrekturen)


def _jetzt_lesbar(firma):
    """Als „nicht unterstützt“ abgelegt, das Portal hat inzwischen aber einen Adapter (z. B. Lever, Q1077)."""
    return (firma.get('status') == 'portal_nicht_unterstuetzt'
            and erkenne_portal(firma.get('careers_url') or '').status == 'erkannt')


def faellig(firma, eintrag, heute, korrektur_hash=None):
    """Nie aktive Firmen; sonst geänderte Quellenkorrektur, neue Suche oder letzter Versuch mind. 30 Tage her."""
    if firma.get('status') == 'aktiv':
        return False
    if not eintrag or _jetzt_lesbar(firma):
        return True
    if isinstance(eintrag, str):  # Stand vor SUCHVERSION: nur das Datum
        eintrag = {'datum': eintrag, 'suche': 0}
    if korrektur_hash and (not isinstance(eintrag, dict) or eintrag.get('korrektur_hash') != korrektur_hash):
        return True
    try:
        alter = (heute - date.fromisoformat(eintrag['datum'])).days
    except (KeyError, TypeError, ValueError):
        return True
    return eintrag.get('suche', 0) < SUCHVERSION or alter >= 30


def _raenge(d):
    result = {}
    for p in (d / 'ranglisten').glob('*.json'):
        for f in lies_json(p, {})['firmen']:
            if f.get('rang') is not None:
                result[f['unternehmen']] = min(result.get(f['unternehmen'], 10**9), f['rang'])
    return result


def portal_statistik(firmen, raenge):
    result = {}
    for f in firmen:
        if f.get('status') != 'portal_nicht_unterstuetzt':
            continue
        art = portal_art(f.get('careers_url', '')) or 'sonstige'
        z = result.setdefault(art, dict(anzahl=0, bester_rang=None, beispiele=[]))
        z['anzahl'] += 1
        rang = raenge.get(f['name'])
        if rang is not None:
            z['bester_rang'] = min(z['bester_rang'] or rang, rang)
        if len(z['beispiele']) < 3:
            z['beispiele'].append(f['name'])
    return result


def websites_ergaenzen(firmen, finden=None, phase='Websites öffentlich'):
    """Firmen ohne Website (Scoreboard/EPA) bekommen sie über Wikidata, nur wenn eindeutig; Fehler kosten nur diesen Schritt."""
    ohne = [f for f in firmen if f.get('status') != 'aktiv' and not f.get('website') and not f.get('careers_url')
            and not f.get('wikidata_id')]  # eigener Eintrag ohne Website: sonst träfe der Name einen fremden Eintrag
    if not ohne:
        return 0
    statistik = {}
    try:
        namen = [f['name'] for f in ohne]
        gefunden = finden(namen) if finden else _websites.websites_zu_namen(namen, statistik=statistik)
    except http.FristAbgelaufen as e:  # Budgetsignal, kein Ausfall
        print(f'Hinweis: Websites über Wikidata nicht ergänzt ({kurzfehler(e)})')
        return 0
    except Exception as e:
        print(f'Hinweis: Websites über Wikidata nicht ergänzt ({kurzfehler(e)})')
        _fange(phase, e)
        return 0
    for e in statistik.get('ausnahmen', []):
        if not ist_fremd(e):  # fremde Pakete deckt die Notiz unten ab; eigene Fehler nie verschlucken
            _fange(phase, e)
            break  # ein eigener Fehler macht den Lauf rot; weitere Pakete mit demselben Fehler wären nur Wiederholung
    if statistik.get('fehler'):  # websites_zu_namen verwirft schlechte Pakete still; hier wird es sichtbar
        LAUFSTAND["fremd"].append(f'{phase}: Wikidata-Pakete verworfen')
    n = 0
    for f in ohne:
        g = gefunden.get(f['name'], {})
        if g.get('website'):
            f['website'] = g['website']
            f['wikidata_id'] = f.get('wikidata_id') or g['wikidata_id']
            n += 1
    return n


TAGE_DEFEKT = 7  # Q300: so viele Tagesläufe in Folge Fehler oder 0 Stellen -> Karriereseite neu suchen
_ZURUECK = dict(status='offen', aktiv='nein')  # Q1054: Adresse und Quelle bleiben, die Neusuche startet dort und ersetzt nur bei Erfolg


def defekte_quellen(berichte, tage=TAGE_DEFEKT):
    """Namen, deren Quelle in jedem der letzten `tage` Laufberichte Fehler oder 0 Stellen lieferte (sonst leer)."""
    letzte = sorted(berichte, key=lambda b: b.get('stand', ''), reverse=True)[:tage]
    if len(letzte) < tage:
        return set()
    je_tag = [{z.get('name'): z for z in b.get('firmen', []) if isinstance(z, dict)} for b in letzte]
    namen = set.intersection(*(set(m) for m in je_tag))
    return {n for n in namen if n and all(m[n].get('fehler') or not (m[n].get('gefunden') or 0) for m in je_tag)}


def _selbstheilung(firmen, stand):
    """Öffentliche Firmen mit defekter Quelle zurück auf „offen“; die Suche findet die neue Karriereseite (Vorschlag)."""
    from scraper import db
    try:
        kaputt = defekte_quellen(db.letzte_laeufe(TAGE_DEFEKT))
    except Exception as e:
        print(f'Hinweis: Selbstheilung übersprungen ({kurzfehler(e)})')
        _fange('Selbstheilung öffentlich', e)
        return 0
    n = 0
    for f in firmen:
        if f['name'] in kaputt and f.get('status') == 'aktiv':
            f.update(_ZURUECK, status_grund='Quelle defekt, neue Suche')
            stand.pop(f['name'], None)
            n += 1
    return n


def _db_selbstheilung():
    """Dasselbe für Datenbank-Firmen; leerer Grund = beim nächsten Nachtlauf als neue Firma zuerst dran."""
    from scraper import db
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            tage = {}
            for z in db.lade_firmen_gesundheit():
                tage.setdefault(z['datum'], []).append(z['bericht'])
            kaputt = defekte_quellen([{'stand': d, 'firmen': rows} for d, rows in tage.items()])
            for f in db.db_firmen('aktiv'):
                if f['name'] in kaputt:
                    db.setze_einrichtung(f['name'], dict(_ZURUECK, status_grund=''))
        except Exception as e:  # private Namen nie in Logs (kurzfehler hat keine); der Lauf geht weiter, das Ergebnis nicht
            _fange('Selbstheilung privat', e)


# Listen mit Deutschland-/Bayern-Bezug zuerst (Q830); nur Kennungen, nie Namen
PRIORITAET_LISTEN = frozenset({'hand-link-3', 'hand-link-4', 'hand-link-6', 'hand-link-7', 'hand-link-8', 'hand-link-9', 'hand-link-16',
                               'hand-link-18', 'top200-arbeitgeber', 'dax', 'mdax', 'sdax', 'tecdax', 'bayern-arbeitgeber'})


def _sonntags_reihenfolge(firmen, listen, woche):
    """woche = fortlaufender Wochenzähler, wechselt montags. Priorität zuerst; je Gruppe einmal je 4-Wochen-Block gemischt, darin um (woche % 4) * ceil(n/4) rotiert: in jedem Block steht jede Firma einmal vorn, über Blöcke wechseln die Fenster (Q830, R9)."""
    ergebnis = []
    for prio in (True, False):
        gruppe = [f for f in firmen if bool(listen.get(f['name'], set()) & PRIORITAET_LISTEN) == prio]
        gruppe.sort(key=lambda f: hashlib.sha256(f"{woche // 4}:{f['name']}".encode()).digest())  # Name nur im Hash, nie im Log
        k = ((woche % 4) * -(-len(gruppe) // 4)) % len(gruppe) if gruppe else 0
        ergebnis += gruppe[k:] + gruppe[:k]
    return ergebnis


def _wikidata_dran(firma, heute):
    """„keine Website bekannt“ heißt: Wikidata fand schon nichts. Solche Firmen nur reihum (je Woche ein Viertel, jede
    also etwa alle 4 Wochen), damit ein von QLever verworfenes Paket nachgeholt wird; 09.12. kostete „alle jede Woche“ 149 min."""
    return (firma.get('status_grund') != 'keine Website bekannt'
            or int(hashlib.sha256(firma['name'].encode()).hexdigest(), 16) % 4 == heute.isocalendar().week % 4)


def _db_firmen(start, budget_s, nur_neue, finden=None, heute=None):
    """Firmen aus der Datenbank (eigene Firmen, Handlisten des Admins): nie in öffentliche Dateien oder Logs.
    nur_neue: nur noch nie versuchte (leerer Grund) – jede Nacht; sonst alle offenen (sonntags, von Hand)."""
    from scraper import db
    privat = []
    if time.monotonic() - start >= max(0, budget_s - 60):
        return privat  # Budget verbraucht: auch die Wikidata-Ergänzung nicht mehr starten (06.12. 300-min-Abbruch)

    def speichern(name, felder):
        # 4xx dieser Firma (z. B. 409 am 03.12.) überspringen, außer 401/403; Datenbank- oder Netzausfall bricht weiter ab
        try:
            db.setze_einrichtung(name, felder)
            return True
        except DatenbankFehler as e:
            if ist_zugang(e) or not (e.status and 400 <= e.status < 500):
                raise
            return False
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        firmen = [f for f in db.db_firmen('offen')
                  if not (f.get('fuer_alle', True) is False and f.get('nutzer', 0) <= 0)
                  and (not nur_neue or not f.get('status_grund'))]
        firmen += [f for f in db.db_firmen('portal_nicht_unterstuetzt') if _jetzt_lesbar(f)
                   and not (f.get('fuer_alle', True) is False and f.get('nutzer', 0) <= 0)]
        for f in firmen:  # Handlisten liefern nur Namen: Website über Wikidata, nur wenn eindeutig
            f.setdefault('status', 'offen')
        heute = heute or date.today()
        if websites_ergaenzen([f for f in firmen if not f.get('website') and _wikidata_dran(f, heute)], finden, 'Websites privat'):
            for f in firmen:
                if f.get('website'):
                    speichern(f['name'], {'website': f['website'], 'wikidata_id': f.get('wikidata_id') or None})
        _zeit(start, 'privat: Websites-Schritt fertig')
        if firmen and not nur_neue:  # sonntags: Listen-Priorität, dann reihum; ohne Listen (Abfragefehler) nur die Rotation
            try:
                listen = db.listen_je_firma()
            except Exception as e:
                _fange('Listen', e)
                listen = {}
            firmen = _sonntags_reihenfolge(firmen, listen, (heute.toordinal() - 1) // 7)
        suchstand = (db.suchstaende() or {}) if firmen and db.herkunft_da() else {}
        LAUFSTAND["arbeit_privat"] |= bool(firmen)
        for f in firmen:
            if time.monotonic() - start >= max(0, budget_s - 60):
                break
            f['_suchstand'] = suchstand.get(f['name'], {})
            try:
                ergebnis = richte_ein(f)
            except http.FristAbgelaufen:
                break  # Firma bleibt unverändert und kommt im nächsten Lauf dran
            LAUFSTAND["privat"] += 1
            gespeichert = speichern(f['name'], ergebnis)
            if not gespeichert:
                privat.append((f['name'], 'Speichern fehlgeschlagen'))
            elif ergebnis.get('status') != 'aktiv':
                privat.append((f['name'], ergebnis.get('status_grund', '')))
            if gespeichert:
                _diagnose_speichern(ergebnis)
    _zeit(start, 'privat: private Firmen beendet')
    return privat


def _zeit(start, was, datei=None):
    # Nur Minuten, nie Namen oder Anzahlen (öffentliches Log); __stdout__, weil stdout im privaten Teil umgeleitet ist
    print(f'Einrichtung {was} nach {int((time.monotonic() - start) // 60)} min', file=datei or sys.__stdout__, flush=True)


def _diagnose_speichern(firma, oeffentlich=None):
    from scraper import db
    if not db.herkunft_da():
        return
    if oeffentlich is not None and firma['name'] not in oeffentlich:
        return
    try:
        if firma.get('status') == 'aktiv':
            db.loesche_diagnose(firma['name'])
        elif firma.get('diagnose'):
            db.setze_diagnose(firma['name'], firma['diagnose'])
    except DatenbankFehler as e:  # wie bei speichern: ein 4xx dieser Firma (z. B. gelöscht) überspringen, außer 401/403; Ausfälle weiter abbrechen
        if ist_zugang(e) or not (e.status and 400 <= e.status < 500):
            raise


def text(s):
    return str(s or '').replace('|', '/').replace('\n', ' ')


def _privat_bericht(d, privat):
    # Nur lokal; niemals in öffentliche Commits, Logs oder Artefakte hochladen.
    _schreibe_text(d / 'einrichtung_privat.md', '# Private Einrichtung\n\n' + '\n'.join(text(n) + ': ' + text(g) for n, g in privat) + '\n')


def lauf(datenordner='data', budget_s=BUDGET_S, mit_db=True, finden=None, privat_alle=False, nur_privat=False):
    """Eine Nacht der Einrichtung. Reihenfolge: neue eigene Firmen und Handlisten (wenige, vom Nutzer gewollt) zuerst,
    dann die öffentliche Firmenliste nach Rang, sonntags/von Hand zuletzt alle offenen Datenbank-Firmen erneut."""
    start, d = time.monotonic(), Path(datenordner)
    LAUFSTAND.clear()
    LAUFSTAND.update(_neuer_stand())
    from scraper import db
    db_namen = db.oeffentliche_firmennamen() if mit_db and db.herkunft_da() else set()
    suchstand = (db.suchstaende() or {}) if mit_db and db.herkunft_da() else {}
    if mit_db:
        _db_selbstheilung()
    if mit_db and nur_privat:  # Q680: Handstart nur für alle offenen Datenbank-Firmen, mit vollem Budget
        _privat_bericht(d, _db_firmen(start, budget_s, nur_neue=False, finden=finden))
        return dict(bearbeitet=0, offen=0, portale={})
    privat =_db_firmen(start, budget_s, nur_neue=True, finden=finden) if mit_db else []
    korrekturpfad = d / 'firmen_korrekturen.csv'
    roh = {f['name']: f for f in lade_unternehmen(d / 'companies.csv')}  # Stand vor Korrekturen: dort stehen die gesperrten Adressen
    firmen = wende_korrekturen_an(list(roh.values()), korrekturpfad)
    quellenkorrekturen = _quellenkorrekturen(korrekturpfad)
    korrektur_hashes = {name: hashlib.sha256(json.dumps(werte, sort_keys=True).encode('utf-8')).hexdigest()
                       for name, werte in quellenkorrekturen.items()}
    stand = lies_json(d / 'einrichtung_stand.json', {})
    heute = date.today()
    if mit_db and _selbstheilung(firmen, stand):
        firmen = wende_korrekturen_an(firmen, d / 'firmen_korrekturen.csv')  # eingetragene Karriereseiten gelten weiter
        schreibe_firmen(d / 'companies.csv', firmen)
        schreibe_json(d / 'einrichtung_stand.json', stand)
    # Websites nur für fällige Firmen suchen: sonst fragt jede Nacht dieselbe Liste bei Wikidata an
    if websites_ergaenzen([f for f in firmen if faellig(f, stand.get(f['name']), heute, korrektur_hashes.get(f['name']))], finden):
        firmen = wende_korrekturen_an(firmen, d / 'firmen_korrekturen.csv')  # Korrekturen haben immer Vorrang
        schreibe_firmen(d / 'companies.csv', firmen)
    _zeit(start, 'öffentlich: Websites-Schritt fertig', sys.stdout)
    raenge = _raenge(d)
    reihenfolge = sorted(range(len(firmen)), key=lambda i: (raenge.get(firmen[i]['name'], 10**9), firmen[i]['name']))
    bearbeitet = 0
    for i in reihenfolge:
        f = firmen[i]
        if not faellig(f, stand.get(f['name']), heute, korrektur_hashes.get(f['name'])):
            continue
        LAUFSTAND["arbeit_oeffentlich"] = True
        if time.monotonic() - start >= max(0, budget_s - 60):
            break
        korrektur = quellenkorrekturen.get(f['name'], {})
        vorher = stand.get(f['name'])
        neuer_hash = korrektur_hashes.get(f['name'])
        neue_korrektur = neuer_hash and (not isinstance(vorher, dict) or vorher.get('korrektur_hash') != neuer_hash)
        if neue_korrektur and 'website' in korrektur and 'careers_url' not in korrektur:
            f = dict(f, careers_url='')  # Eine alte Karriereseite darf die ausdrücklich korrigierte Website nicht verdrängen.
        if neue_korrektur and {'website', 'careers_url'} & set(korrektur) and (f.get('status_grund') or '').startswith(('robots.txt verbietet Abruf', 'lehnt Abruf ab (403)', 'Website ist ein Jobportal')):
            # Alte Sperre gilt den alten Adressen, nicht der Korrektur (sonst bleibt sie für immer wirkungslos).
            alt = sperrhosts(dict(roh.get(f['name'], f), status_grund=f['status_grund'], _suchstand=suchstand.get(f['name'], {})))
            f = dict(f, status_grund='', _suchstand={**suchstand.get(f['name'], {}), 'gesperrte_hosts': sorted(alt)})
        ats_korrektur = {feld: korrektur[feld] for feld in ('ats_typ', 'ats_id') if feld in korrektur}
        if f['name'] in db_namen:
            f = dict(f, _suchstand={**suchstand.get(f['name'], {}), **f.get('_suchstand', {})})
        try:
            firmen[i] = richte_ein(f, ats_korrektur=ats_korrektur) if ats_korrektur else richte_ein(f)
        except http.FristAbgelaufen:
            break  # Firma bleibt fällig; Berichte unten werden trotzdem geschrieben
        LAUFSTAND["oeffentlich"] += 1
        if mit_db:
            _diagnose_speichern(firmen[i], oeffentlich=db_namen)
        firmen = wende_korrekturen_an(firmen, d / 'firmen_korrekturen.csv')
        schreibe_firmen(d / 'companies.csv', firmen)
        # 429 oder noch keine Website: beim nächsten Lauf gleich wieder (Website kann über Korrekturen nachkommen)
        if firmen[i].get('status_grund') not in ('Ratenbegrenzung, später erneut', 'keine Website bekannt'):
            stand[f['name']] = {'datum': heute.isoformat(), 'suche': SUCHVERSION}
            if neuer_hash:
                stand[f['name']]['korrektur_hash'] = neuer_hash
        schreibe_json(d / 'einrichtung_stand.json', stand)
        bearbeitet += 1
    _zeit(start, 'öffentlich: Firmen beendet', sys.stdout)
    noch_offen = sum(1 for f in firmen if faellig(f, stand.get(f['name']), heute, korrektur_hashes.get(f['name']))
                     and f.get('status_grund') not in ('keine Website bekannt',))
    offen = sorted((f for f in firmen if f.get('status') != 'aktiv'), key=lambda f: raenge.get(f['name'], 10**9))
    from scraper import db
    try:
        diagnosen = {n:code for n,code in db.firmen_diagnosen().items() if n in db_namen} if db_namen else {}
    except Exception as e:  # Diagnosen sind nur Zusatzspalte: Bericht trotzdem schreiben
        _fange('Diagnosen', e)
        diagnosen = {}
    zeilen = ['# Karriereseite nicht gefunden', '', '| Firma | Website | Bester Rang | Grund | Diagnose |', '|---|---|---|---|---|']
    for f in offen:
        zeilen.append('| ' + ' | '.join(text(s) for s in (f['name'], f.get('website'), raenge.get(f['name']), f.get('status_grund'), f.get('diagnose') or diagnosen.get(f['name']))) + ' |')
    statistik = portal_statistik(firmen, raenge)
    zeilen += ['', '## Portal-Arten', '', '| Art | Anzahl Firmen | Bester Rang | Beispiele |', '|---|---|---|---|']
    for art, z in sorted(statistik.items()):
        zeilen.append(f"| {art} | {z['anzahl']} | {z['bester_rang'] or ''} | {text(', '.join(z['beispiele']))} |")
    _schreibe_text(d / 'karriereseite_nicht_gefunden.md', '\n'.join(zeilen) + '\n')
    if mit_db and privat_alle:
        privat += _db_firmen(start, budget_s, nur_neue=False, finden=finden)
    if mit_db:
        _privat_bericht(d, privat)
    return dict(bearbeitet=bearbeitet, offen=noch_offen, portale=statistik)


def main(senden=telegram.sende):
    """Exit-Code nach der gemeinsamen Ergebnisregel (lauf.abschliessen): rot bei unserem Fehler, Zugangsfehler (401/403)
    oder wenn fällige Firmen da waren und keine versucht wurde (auch bei Ausfall am Start); fremder Ausfall bleibt grün
    mit Notiz „teilweise“. Das Zeitbudget ist nur eine Notiz (sonntags der Normalfall)."""
    start, ausnahme = time.monotonic(), None
    try:
        with http.frist(start + BUDGET_S):
            ergebnis = lauf(privat_alle=os.environ.get('EINRICHTUNG_PRIVAT', 'true') == 'true',
                            nur_privat=os.environ.get('EINRICHTUNG_NUR_PRIVAT') == 'true')
        if os.environ.get('EINRICHTUNG_BERICHT'):  # nur Zahlen, für den Kommentar im Vorschlag
            Path(os.environ['EINRICHTUNG_BERICHT']).write_text(json.dumps({'bearbeitet': ergebnis['bearbeitet'], 'offen': ergebnis['offen']}))
    except Exception as e:  # nur zum Einstufen; nie str(e) (kann private Namen enthalten), nur Typ/Status/Code und Codezeilen
        ausnahme = e
        print(f'Einrichtung: {kurzfehler(e)}')
        traceback.print_tb(e.__traceback__)
    minuten = (time.monotonic() - start) / 60
    s = LAUFSTAND
    eigene, fremd = list(s['eigene']), list(dict.fromkeys(s['fremd']))
    if ausnahme is not None:
        if ist_fremd(ausnahme):
            fremd.append(f'Lauf: {kurzfehler(ausnahme)}')
        else:
            eigene.insert(0, ausnahme)
    verfehlt = (s['arbeit_oeffentlich'] or s['arbeit_privat'] or ausnahme is not None) and s['oeffentlich'] == 0 and s['privat'] == 0  # rot nur: Arbeit da (oder Start ausgefallen) und gar nichts versucht (R7)
    if minuten >= 0.8 * BUDGET_MIN:
        _anhaengen('GITHUB_STEP_SUMMARY', 'ℹ️ einrichtung: Zeitbudget zu ≥ 80 % genutzt, Rest nächster Lauf.')
    fehler = next((e for e in eigene if ist_zugang(e)), eigene[0] if eigene else None)
    nur_zugang = senden if fehler is not None and ist_zugang(fehler) else (lambda _: None)  # Telegram nur bei 401/403 (E1b)
    return abschliessen('einrichtung', 0 if verfehlt else s['oeffentlich'], 1 if verfehlt else 0, fehler=fehler,
                        teilweise='; '.join(fremd), senden=nur_zugang)


if __name__ == '__main__':
    sys.exit(main())
