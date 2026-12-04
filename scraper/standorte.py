"""Öffentliche Büroadressen finden; unbekannt ist besser als ein fremdes Büro.

Noch kein Nachtlauf-Einstieg. Task 4 muss öffentliche Kandidaten liefern und den
privaten SQLite-Cache über Läufe erhalten; niemals in öffentliche Actions-Caches.
"""
from dataclasses import dataclass
from datetime import date
from contextlib import closing
from difflib import SequenceMatcher
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import time
import unicodedata
from urllib.parse import urlencode, urljoin, urlsplit

import requests

from scraper import http
from scraper.abschnitte import abschnitte
from scraper.gtfs_region import luftlinie_m
from scraper.quellen import wikidata


@dataclass(frozen=True)
class Standort:
    adresse: str
    lat: float
    lon: float
    quelle: str
    quelle_url: str


class Abruf:
    """Einzelne gecachte Nominatim-Abfragen; andere Hosts durch Haus-HTTP.

    Ein SQLite-Schreiblock hält auch mehrere lokale Aufrufer nacheinander. Der
    künftige Workflow muss zusätzlich die Ausführung auf einer Maschine begrenzen.
    """
    def __init__(self, hole=None, cache=None, basis=None, uhr=time.time, schlaf=time.sleep):
        self.hole = hole or http.hole
        self.cache = Path(cache or '.pruefung/nominatim.sqlite')
        self.basis = (basis or os.environ.get('NOMINATIM_URL', 'https://nominatim.openstreetmap.org')).rstrip('/')
        self.basis, self.origin = http._adresse(self.basis)
        self.basis = self.basis.rstrip('/')
        if urlsplit(self.basis).scheme != 'https' or urlsplit(self.basis).query:
            raise ValueError('Nominatim benötigt eine HTTPS-Basisadresse')
        self.uhr, self.schlaf = uhr, schlaf
        self.gesperrt = set()

    def _holen(self, url):
        host = urlsplit(url).netloc
        if host in self.gesperrt:
            raise http.VerbotenDurchRobots('Host hat Abruf abgelehnt')
        try:
            r = self.hole(url)
            r.raise_for_status()
            return r
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 403:
                self.gesperrt.add(host)
            raise

    def __call__(self, url):
        if urlsplit(url).netloc != urlsplit(self.basis).netloc:
            return self._holen(url)
        if not url.startswith(self.basis + '/search?'):
            raise ValueError('Nur Nominatim-Adresssuche erlaubt')
        self.cache.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.cache, timeout=60)) as db:
            db.execute('create table if not exists antworten(url text primary key, daten text not null, gespeichert_am real not null)')
            db.execute('create table if not exists takte(id integer primary key check(id=1), zeit real not null)')
            db.commit()
            db.execute('begin immediate')
            alt = db.execute('select daten, gespeichert_am from antworten where url=?', (url,)).fetchone()
            if alt and (json.loads(alt[0]) or self.uhr() - alt[1] < 90 * 86400):
                return _antwort(alt[0], url)

            def warte(ziel):
                if ziel not in {url, self.origin + '/robots.txt'}:
                    raise ValueError('Unerwartetes Nominatim-Weiterleitungsziel')
                letzte = db.execute('select zeit from takte where id=1').fetchone()
                pause = letzte[0] + 15 - self.uhr() if letzte else 0
                if pause > 0:
                    self.schlaf(pause)
                db.execute('insert or replace into takte values(1,?)', (self.uhr(),))

            try:
                with http.zielschutz(warte, gepinnt=True):
                    if self.hole is http.hole:
                        # robots vorher laden, damit auch die erste Suche Abstand dazu hält.
                        if not http._darf(self.origin, url, pruefe=warte):
                            raise http.VerbotenDurchRobots('Nominatim-Suche gesperrt')
                    else:
                        warte(url)
                    r = self._holen(url)
                    daten = r.json()
                    if not isinstance(daten, list) or not all(isinstance(z, dict) for z in daten):
                        raise ValueError('Ungültige Nominatim-Antwort')
                    text = json.dumps(daten, ensure_ascii=False)
                    db.execute('insert or replace into antworten values(?,?,?)', (url, text, self.uhr()))
                    return _antwort(text, url)
            finally:
                # Auch ein fehlgeschlagener Abruf verbraucht sein Zeitfenster.
                db.commit()


def _antwort(text, url):
    from requests import Response
    r = Response()
    r.status_code, r.url, r.encoding = 200, url, 'utf-8'
    r._content = text.encode('utf-8')
    return r


def _abruf(hole):
    return hole if isinstance(hole, Abruf) else Abruf(hole=hole)


def _normal(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(text or '').casefold())
                   if not unicodedata.combining(c) and c.isalnum()).replace('ß', 'ss')


def _stadt(text):
    n = _normal(text)
    return {'munich': 'munchen', 'muenchen': 'munchen', 'cologne': 'koln', 'koeln': 'koln',
            'nuremberg': 'nurnberg', 'nuernberg': 'nurnberg'}.get(n, n)


def _koordinaten(lat, lon):
    if isinstance(lat, bool) or isinstance(lon, bool):
        return None
    try:
        a, b = float(lat), float(lon)
        return (a, b) if math.isfinite(a) and math.isfinite(b) and -90 <= a <= 90 and -180 <= b <= 180 else None
    except (TypeError, ValueError, OverflowError):
        return None


_STRASSE = re.compile(r'\b[\wÄÖÜäöüß-]*(?:straße|strasse|str\.?|weg|platz|allee|ring|gasse|damm|ufer|chaussee)\s+\d{1,5}[a-z]?(?:[-/]\d{1,5}[a-z]?)?\b', re.I)


def _struktur(job):
    orte = job.get('jobLocation', [])
    orte = list(orte) if isinstance(orte, list) else [orte]
    if isinstance(job.get('address'), dict):
        orte.append({'address': job['address']})
    for ort in orte:
        a = ort.get('address', {}) if isinstance(ort, dict) else {}
        if isinstance(a, dict) and isinstance(a.get('streetAddress'), str) and re.search(r'\d', a['streetAddress']):
            yield a


def adresse_aus_anzeige(job):
    for a in _struktur(job):
        return a['streetAddress'].strip() + ', ' + ' '.join(str(a.get(k) or '').strip() for k in ('postalCode', 'addressLocality')).strip()
    if isinstance(job.get('ort'), str) and (m := _STRASSE.search(job['ort'])):
        return m[0]
    return None


def _osm_adresse(z, stadt):
    a = z.get('address')
    if not isinstance(a, dict) or not any(_stadt(a.get(k)) == _stadt(stadt) for k in ('city', 'town', 'village', 'municipality')):
        return None
    if 'country_code' in a and a['country_code'] != 'de':
        return None
    road, nr = a.get('road'), a.get('house_number')
    if not isinstance(road, str) or not road.strip() or not isinstance(nr, str) or not re.fullmatch(r'\d{1,5}[a-zA-Z]?(?:[-/]\d{1,5}[a-zA-Z]?)?', nr):
        return None
    return road.strip() + ' ' + nr + ', ' + (str(a.get('postcode') or '') + ' ' + stadt).strip()


def _nom(query, hole):
    if not isinstance(query, str) or not query.strip() or len(query) > 800:
        raise ValueError('Ungültige Standortsuche')
    a = _abruf(hole)
    url = a.basis + '/search?' + urlencode({'q': query, 'format': 'jsonv2', 'addressdetails': 1, 'limit': 5, 'countrycodes': 'de'})
    return a(url).json(), url


def _eindeutig(werte):
    einmal = {(z.adresse, z.lat, z.lon): z for z in werte}
    return next(iter(einmal.values())) if len(einmal) == 1 else None


def _geocode(adresse, stadt, quelle, quelle_url, hole):
    daten, _ = _nom(adresse + ', ' + stadt, hole)
    werte = []
    for z in daten:
        adr, punkt = _osm_adresse(z, stadt), _koordinaten(z.get('lat'), z.get('lon'))
        if adr and punkt and _normal(adr.split(',')[0]) == _normal(adresse.split(',')[0]):
            werte.append(Standort(adr, *punkt, quelle, quelle_url))
    return _eindeutig(werte)


def _firma_passt(a, b):
    if not isinstance(a, str) or not isinstance(b, str):
        return False
    a, b = wikidata._normal(a), wikidata._normal(b)
    # Ein angehängtes Wort ist kein Tippfehler: Beispiel und Beispielbau sind fremde Firmen.
    return bool(a and b and (a == b or (not a.startswith(b) and not b.startswith(a) and SequenceMatcher(None, a, b).ratio() >= .8)))


def suche_osm(firma, stadt, hole=None):
    try:
        daten, url = _nom(firma + ', ' + stadt, hole)
        werte = []
        for z in daten:
            adr, punkt = _osm_adresse(z, stadt), _koordinaten(z.get('lat'), z.get('lon'))
            if adr and punkt and z.get('class', z.get('category')) in {'office', 'building', 'amenity', 'shop'} and _firma_passt(firma, z.get('name')):
                werte.append(Standort(adr, *punkt, 'osm', url))
        return _eindeutig(werte)
    except (OSError, ValueError, requests.RequestException, http.VerbotenDurchRobots, http.RobotsNichtErreichbar):
        return None


class _Links(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.extend(v for k, v in attrs if k == 'href' and v and 'impressum' in v.casefold())


def suche_impressum(careers_url, stadt, hole=None, *, firma=None):
    a = _abruf(hole)
    try:
        basis_url, origin = http._adresse(careers_url)
        if urlsplit(origin).scheme != 'https' or http.ist_portal(urlsplit(origin).hostname):
            return None
        def gleiche_origin(ziel):
            if http._adresse(ziel)[1] != origin:
                raise ValueError('Impressum verlässt die Firmen-Origin')
        urls = [origin + '/impressum', basis_url]
        besucht = set()
        while urls and len(besucht) < 3:
            url = urls.pop(0)
            gleiche_origin(url)
            if url in besucht:
                continue
            besucht.add(url)
            try:
                with http.zielschutz(gleiche_origin, gepinnt=True):
                    r = a(url)
                r.raise_for_status()
            except http.VerbotenDurchRobots:
                return None
            except requests.RequestException as e:
                if e.response is not None and e.response.status_code == 403:
                    return None
                continue
            gleiche_origin(r.url or url)
            text = '\n'.join(z for b in abschnitte(r.text) for z in [b['titel'], *b['punkte']])
            firmenworte = [w for w in re.findall(r'\w+', (firma or '').casefold()) if w not in {'ag','se','gmbh','kgaa','inc','ltd','corp','plc'}]
            if firma and (not firmenworte or not re.search(r'(?<!\w)' + r'\W+'.join(re.escape(w) for w in firmenworte) + r'(?!\w)', text.casefold())):
                continue
            werte = []
            for m in _STRASSE.finditer(text):
                danach = text[m.end():m.end() + 100]
                ort = re.match(r'[\s,;]*\d{5}\s+([^\n,;]+)', danach)
                if ort and _stadt(ort[1].strip()) == _stadt(stadt):
                    if z := _geocode(m[0], stadt, 'impressum', url, a):
                        werte.append(z)
            if werte:
                return _eindeutig(werte)
            urls.extend(urljoin(url, link) for link in _Links(r.text).links
                        if http._adresse(urljoin(url, link))[1] == origin)
        return None
    except (OSError, ValueError, requests.RequestException, http.VerbotenDurchRobots, http.RobotsNichtErreichbar):
        return None


def suche_wikidata(firma, stadt, hole=None):
    a = _abruf(hole)
    try:
        query = '''SELECT DISTINCT ?firma ?name ?stadt ?adresse ?gebaeude ?gebaeude_adresse ?koord WHERE {
          VALUES ?n { ''' + wikidata._schreibweisen(firma) + ''' }
          ?firma rdfs:label|skos:altLabel ?n; rdfs:label ?name; p:P159 ?sitz; wdt:P6375 ?adresse.
          ?sitz ps:P159 ?ort. ?firma wdt:P159 ?ort. ?ort rdfs:label ?stadt.
          FILTER NOT EXISTS { ?sitz pq:P582 ?ende }
          FILTER(LANG(?name) IN ("de","en") && LANG(?stadt) IN ("de","en"))
          OPTIONAL { ?sitz pq:P276 ?gebaeude. ?gebaeude wdt:P625 ?koord; wdt:P6375 ?gebaeude_adresse. }
        } LIMIT 11'''
        zeilen = wikidata._rows(wikidata.abfrage(query, a))
        if len(zeilen) >= 11 or len({z.get('firma') for z in zeilen}) != 1:
            return None
        werte = []
        for z in zeilen:
            adr = z.get('adresse', '')
            if not _firma_passt(firma, z.get('name')) or _stadt(z.get('stadt')) != _stadt(stadt) or not _STRASSE.search(adr):
                continue
            ort = re.search(r'\d{5}\s+([^,;]+)', adr)
            if not ort or _stadt(ort[1].strip()) != _stadt(stadt):
                continue
            id_ = z.get('firma', '').rsplit('/', 1)[-1]
            if not re.fullmatch(r'Q\d+', id_):
                continue
            quelle = 'https://www.wikidata.org/wiki/' + id_
            gebaeude_passt = z.get('gebaeude') and _normal(z.get('gebaeude_adresse')) == _normal(adr)
            punkt = re.fullmatch(r'Point\((-?[\d.]+) (-?[\d.]+)\)', z.get('koord', '')) if gebaeude_passt else None
            coords = _koordinaten(punkt[2], punkt[1]) if punkt else None
            if coords:
                werte.append(Standort(adr, *coords, 'wikidata', quelle))
            elif geocodiert := _geocode(_STRASSE.search(adr)[0], stadt, 'wikidata', quelle, a):
                werte.append(geocodiert)
        return _eindeutig(werte)
    except (OSError, ValueError, KeyError, TypeError, requests.RequestException, http.VerbotenDurchRobots, http.RobotsNichtErreichbar):
        return None


def _textadresse(text, stadt):
    if not isinstance(text, str):
        return None
    for m in _STRASSE.finditer(text):
        danach = re.sub(r'^[\s,;]*(?:\d{5}\s+)?', '', text[m.end():])
        worte = re.findall(r'\w+', danach)
        if any(_stadt(' '.join(worte[:n])) == _stadt(stadt) for n in range(1, 5)):
            return m[0]
        davor = re.findall(r'\w+', text[:m.start()])
        if not re.search(r'\w', text[m.end():]) and any(
                _stadt(' '.join(davor[-n:])) == _stadt(stadt) for n in range(1, 5)):
            return m[0]
    return None


def finde_buero(firma, stadt, job, careers_url, hole=None):
    a = _abruf(hole)
    strukturiert = list(_struktur(job))
    adresse = next((adresse_aus_anzeige({'address': z}) for z in strukturiert
                    if _stadt(z.get('addressLocality')) == _stadt(stadt)), None)
    if not strukturiert:
        adresse = _textadresse(job.get('ort'), stadt)
    if adresse:
        try:
            if z := _geocode(adresse, stadt, 'anzeige', job.get('url') or careers_url, a):
                return z
        except (OSError, ValueError, requests.RequestException, http.VerbotenDurchRobots, http.RobotsNichtErreichbar):
            pass
    return (suche_osm(firma, stadt, a) or suche_impressum(careers_url, stadt, a, firma=firma)
            or suche_wikidata(firma, stadt, a))


def faellige_suchen(db, regionen, heute):
    """Lesefassade für Task 4: standort_kandidaten/standorte/standort_suchen.

    Kandidaten brauchen Firma, Stadt und Stadtmittelpunkt lat/lon. Task 4 muss
    sie aus öffentlichen offenen Stellen und bekannten Stadtkoordinaten bilden.
    """
    bekannt = {(z['firma'], _stadt(z['stadt'])) for z in db.standorte()}
    versucht, unklar = {}, set()
    for z in db.standort_suchen():
        key = (z['firma'], _stadt(z['stadt']))
        try:
            tag = date.fromisoformat(str(z['versucht_am'])[:10])
            versucht[key] = max(versucht.get(key, tag), tag)
        except ValueError:
            unklar.add(key)
    mittelpunkte = [p for z in regionen if isinstance(z, (tuple, list)) and len(z) == 2 and (p := _koordinaten(*z))]
    ergebnis = []
    for z in db.standort_kandidaten():
        key = (z['firma'], _stadt(z['stadt']))
        punkt = _koordinaten(z.get('lat'), z.get('lon'))
        if key in bekannt or key in unklar or not punkt or not any(luftlinie_m(punkt, p) <= 80000 for p in mittelpunkte):
            continue
        if key in versucht and (heute - versucht[key]).days < 90:
            continue
        bekannt.add(key)
        ergebnis.append((z['firma'], z['stadt']))
    return ergebnis
