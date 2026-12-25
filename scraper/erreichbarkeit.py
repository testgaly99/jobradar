"""Messlauf „Erreichbarkeit“: ordnet Firmen ohne Stellenliste einer Klasse zu (KLASSEN), welcher Leseweg fehlt.

Nur lesen: der Messlauf ändert weder Datenbank noch Firmeneinträge.
"""
import gzip
import json
import posixpath
import re
import xml.etree.ElementTree as ET
import zlib
from html import unescape
from urllib.parse import urldefrag, urljoin, urlsplit

import requests

from scraper import einrichtung, http
from scraper.ats import sitemap

KLASSEN = {
    'A': 'sitemap_jobposting', 'B': 'liste_lesbar_heute', 'C': 'liste_ohne_blaettern', 'D': 'liste_ohne_stellenwort',
    'E': 'jobposting_auf_liste', 'F': 'feed', 'G': 'anbieter_embed', 'H': 'js_vermutet',
    'K': 'stellenlinks_ohne_jobposting', 'I': 'erreichbar_ohne_stellen', 'J': 'fehler_neu',
}
MAX_ANFRAGEN = 12
MAX_SITEMAP_DATEIEN = 3
MAX_LOCS = 5000
SITEMAP_NAMEN = ('/sitemap.xml', '/sitemap_index.xml', '/sitemap-index.xml', '/sitemaps.xml', '/sitemap-jobs.xml',
                 '/jobs/sitemap.xml', '/karriere/sitemap.xml')
# Vorlage für {**LEERE_BELEGE, **belege}: die Kopie ist flach, Listen also neu zuweisen, nie per append ändern.
LEERE_BELEGE = {
    'links_gesamt': 0, 'links_firma': 0, 'gruppe_praefix': None, 'gruppe_groesse': 0, 'gruppe_stichproben': 0,
    'gruppe_bestaetigt': 0, 'gruppe_stellenwort': False, 'blaettern': False, 'sitemaps_gefunden': [],
    'sitemap_stellen': 0, 'sitemap_bestaetigt': 0, 'sitemap_dateien': 0, 'jobposting_auf_liste': 0, 'feed': None,
    'anbieter': None, 'js_hinweise': [], 'fehler': None, 'anfragen_grenze': False,
}

_LINK = re.compile(r'<link\b[^>]*>', re.I)
_MEHR_LADEN = re.compile(r'mehr laden|load more|weitere stellen', re.I)
_SPA = re.compile(r'id="root"|id="app"|data-reactroot|__NEXT_DATA__|ng-app|__nuxt')
_NOSCRIPT = re.compile(r'<noscript\b[^>]*>(?:(?!</noscript).)*?JavaScript', re.S | re.I)
_JOB_KARTE = re.compile(r'job|stelle|position|career|vacanc', re.I)
# Was holen und sitemap.xml_aus beim Laden einer Datei werfen (ValueError: kein/kaputtes XML, zu große Antwort)
_LADEFEHLER = (requests.RequestException, http.VerbotenDurchRobots, http.RobotsNichtErreichbar, ValueError,
               ET.ParseError, gzip.BadGzipFile, EOFError, zlib.error)


def _verzeichnis(url):
    """Elternverzeichnis mit Schluss-/; ein Schluss-/ der Adresse selbst zählt nicht („/job/titel/“ -> „/job/“)."""
    return posixpath.dirname(urlsplit(url).path.rstrip('/')).rstrip('/') + '/'


def _praefix(urls):
    if not urls:
        return ''
    gemeinsam = posixpath.commonpath([_verzeichnis(u) for u in urls])
    return '' if gemeinsam == '/' else gemeinsam + '/'


def _host(url):
    return (urlsplit(url).hostname or '').removeprefix('www.')  # hostname ist schon kleingeschrieben


def _links_gruppen(links, seiten_url):
    seite = urldefrag(seiten_url)[0]
    host = _host(seite)
    gruppen = {}
    for link in dict.fromkeys(urldefrag(l)[0] for l in links):
        teile = urlsplit(link)
        if (_host(link) != host or link == seite or einrichtung.LISTENENDE.search(teile.path)
                or einrichtung.NICHT_FOLGEN.search(teile.path)):
            continue
        gruppen.setdefault(_verzeichnis(link), []).append(link)
    return sorted((g for g in gruppen.items() if len(g[1]) >= 3), key=lambda g: -len(g[1]))


def _feed(html, seiten_url):
    for m in _LINK.finditer(html):
        a = {k.lower(): v for k, v in sitemap._ATTR.findall(m.group(0))}
        if (a.get('rel', '').lower() == 'alternate' and a.get('href')
                and a.get('type', '').lower() in ('application/rss+xml', 'application/atom+xml')):
            return urljoin(seiten_url, unescape(a['href']))
    return None


def _jobposting_auf_liste(html):
    zahl = 0
    for m in sitemap._LD.finditer(html):
        start = re.search(r'[\[{]', m.group(1))
        try:
            daten = json.JSONDecoder(strict=False).raw_decode(m.group(1), start.start())[0] if start else None
        except ValueError:
            continue
        for o in sitemap._objekte(daten):
            eintraege = o.get('itemListElement')
            eintraege = eintraege if isinstance(eintraege, list) else []
            innen = [e.get('item') for e in eintraege if isinstance(e, dict)]
            zahl += sum(x.get('@type') == 'JobPosting' for x in (o, *sitemap._objekte(innen)))
    return zahl


def _js_hinweise(html, links_firma):
    hinweise = (('mehr-laden', _MEHR_LADEN.search(html)), ('spa-marker', _SPA.search(html)),
                ('noscript', _NOSCRIPT.search(html)), ('wenige-links', links_firma < 3))
    return [name for name, da in hinweise if da]


def _sitemap_kandidaten(basis, robots_text):
    """Sitemap-Adressen eines Hosts: erst aus robots.txt (https, gleicher Host oder gleiche Firma), dann Standardnamen."""
    host, karten = urlsplit(basis).hostname, []
    for zeile in (robots_text or '').splitlines():
        if zeile.lower().startswith('sitemap:'):
            karte = zeile.split(':', 1)[1].strip()
            teile = urlsplit(karte)
            if teile.scheme == 'https' and (teile.hostname == host or einrichtung._gleiche_firma(teile.hostname, host)):
                karten.append(karte)
    return list(dict.fromkeys(karten + [basis + name for name in SITEMAP_NAMEN]))


def _sitemap_stellen(kandidaten, holen):
    """Erste Kandidatin mit Stellenadressen oder bestätigter Stellenseite; das Dateibudget gilt für alle zusammen."""
    geladen, anzahl, bestaetigt = [], 0, 0
    for kandidat in kandidaten:
        ziele, locs = [kandidat], []
        while ziele and len(geladen) < MAX_SITEMAP_DATEIEN:
            ziel = ziele.pop(0)
            try:
                wurzel = sitemap.xml_aus(holen(ziel).content)
            except _LADEFEHLER:
                continue
            geladen.append(ziel)
            adressen = [urljoin(ziel, e.text.strip()) for e in wurzel.iter() if e.tag.endswith('loc') and e.text]
            if wurzel.tag.endswith('sitemapindex'):
                ziele = sorted(adressen, key=lambda x: not _JOB_KARTE.search('?'.join(urlsplit(x)[2:4]))) + ziele
            else:
                locs += adressen
        locs = locs[:MAX_LOCS]
        stellen = einrichtung._stellenadressen(locs)
        tief = [u for u in stellen or locs if len(urlsplit(u).path.strip('/').split('/')) >= 2]
        bestaetigt = sum(einrichtung._stellenseite(holen, u) for u in tief[:3])
        if stellen or bestaetigt:
            anzahl = len(stellen) or len(locs)
            break
    return {'sitemaps_gefunden': geladen, 'sitemap_stellen': anzahl, 'sitemap_bestaetigt': bestaetigt,
            'sitemap_dateien': len(geladen)}


def klasse(b):
    """Klasse aus den Belegen; die erste zutreffende Regel gilt (Reihenfolge ist Teil der Regel)."""
    if b['fehler']:
        return 'J'
    if b['sitemap_bestaetigt'] >= 1 and b['sitemap_stellen'] >= 3:
        return 'A'
    if b['gruppe_bestaetigt'] >= 1:
        if not b['gruppe_stellenwort']:
            return 'D'
        return 'B' if b['blaettern'] else 'C'
    if b['jobposting_auf_liste'] >= 1:
        return 'E'
    if b['feed']:
        return 'F'
    if b['anbieter']:
        return 'G'
    if b['gruppe_groesse'] >= 3 and b['gruppe_bestaetigt'] == 0 and b['gruppe_stichproben'] >= 1:
        return 'K'
    return 'H' if b['js_hinweise'] else 'I'
