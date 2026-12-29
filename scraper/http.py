"""Einziger HTTP-Zugang: robots.txt beachten, max. 1 Anfrage/s pro Domain."""
from contextlib import contextmanager
from contextvars import ContextVar
from http.client import HTTPException, HTTPSConnection
import ipaddress
import json
import re
import socket
import ssl
import threading
import time
import zlib
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests

from scraper.zeitgrenze import hoechstens

# Q909: ehrlich als Programm, aber ohne Repo-Link (Commits dort tragen die private Adresse des Nutzers).
USER_AGENT = "jobradar/1.0"
TIMEOUT = 30
ANFRAGE_S = 300  # Gesamtdauer eines Abrufs; TIMEOUT begrenzt nur die Stille
PAUSE = 1.0
MAX_REDIRECTS = 5  # RFC 9309: mindestens fünf Robots-Weiterleitungen auch über Domains folgen.
MAX_ANTWORT_BYTES = 20 * 1024 * 1024
_REDIRECTS = {301, 302, 303, 307, 308}

_robots: "dict[str, Robots | None]" = {}
_zuletzt: dict[str, float] = {}
_sperren: dict[str, threading.Lock] = {}  # setdefault ist unter dem GIL atomar
_zielpruefungen = ContextVar('jobradar_zielpruefungen', default=())
_ipbindung = ContextVar('jobradar_ipbindung', default=False)
_frist = None  # time.monotonic()-Zeitpunkt, danach keine neue Anfrage (siehe frist)


class FristAbgelaufen(BaseException):
    """Budget des Laufs vorbei. BaseException, damit kein `except Exception` in Suche/Adaptern sie als Firmenfehler speichert."""


@contextmanager
def frist(bis):
    """Harte Grenze für alle Abrufe im Block (Lauf 48099876705: Budget griff nur zwischen Firmen, 5,5 h ohne Ende)."""
    global _frist
    alt, _frist = _frist, bis
    try:
        yield
    finally:
        _frist = alt


@contextmanager
def zielschutz(pruefe, *, gepinnt=False):
    """Zusätzlicher Zielschutz für alle Adapterabrufe innerhalb einer privaten Suche."""
    token = _zielpruefungen.set((*_zielpruefungen.get(), pruefe))
    ip_token = _ipbindung.set(_ipbindung.get() or gepinnt)
    try:
        yield
    finally:
        _ipbindung.reset(ip_token)
        _zielpruefungen.reset(token)


# Jobportale: nie abrufen, auch nicht über Weiterleitungen oder robots.txt (CLAUDE.md 4.4; Review 2026-11-24).
# Gleich wie PORTALE in web/lib/jobportale.ts und browser-erweiterung/chrome/kern.mjs (Tests prüfen das);
# "name.*" steht für beliebige Endungen.
PORTALE = ["linkedin.com", "lnkd.in", "stepstone.*", "indeed.*", "xing.*", "glassdoor.*", "monster.*", "kununu.*",
           "jobs.zeit.de", "jobs.faz.net", "stellenmarkt.sueddeutsche.de", "welcometothejungle.com", "jobup.ch",
           "azubiyo.de", "kleinanzeigen.de", "willhaben.at", "talent.com", "careerbuilder.*", "jobstairs.de",
           "karriere.at", "stellenanzeigen.de", "jobware.de", "meinestadt.de", "absolventa.de", "ausbildung.de",
           "arbeitsagentur.de", "jobs.ch", "jobscout24.ch", "stellenwerk.de", "yourfirm.de", "experteer.*",
           "get-in-it.de", "staufenbiel.de", "jobvector.de", "academics.de", "hokify.*", "heyjobs.*", "jobrapido.*",
           "careerjet.*", "jooble.*", "adzuna.*", "kimeta.de", "jobteaser.com", "ziprecruiter.com", "totaljobs.com",
           "flexa.careers", "faircompany.de", "51job.com"]
_ZWEITE_EBENE = {"co", "com", "org", "net", "gv", "ac", "or", "gov", "edu"}


def ist_portal(host):
    l = (host or "").lower().rstrip(".").split(".")
    for p in PORTALE:
        if not p.endswith(".*"):
            n = p.split(".")
            if len(l) >= 2 and l[-len(n):] == n:
                return True
        elif len(l) >= 2 and len(l[-1]) >= 2:
            name = p[:-2]
            if l[-2] == name or (len(l[-1]) == 2 and len(l) >= 3 and l[-2] in ("co", "com") and l[-3] == name):
                return True
    return False


def registrierbare_domain(host):
    """firma.de, firma.co.uk: Grundlage für Unteradressen der Suche und für die Pause je Firma."""
    t = (host or "").lower().rstrip(".").split(".")
    return ".".join(t[-3:]) if len(t) > 2 and t[-2] in _ZWEITE_EBENE and len(t[-1]) == 2 else ".".join(t[-2:])


class VerbotenDurchRobots(Exception):
    pass


class Jobportal(VerbotenDurchRobots):
    """Ziel ist ein Jobportal: wird wie ein robots.txt-Verbot behandelt und nie abgerufen."""


class RechtlichGesperrt(Jobportal):
    """Anbieterbedingungen verbieten Robots: nie abrufen; die Einrichtung überspringt es wie ein Jobportal."""


# Q708 (08.12.2026): Workday-Site-Terms verbieten Robots zur Datenextraktion auch auf „associated websites“
# SmartRecruiters bleibt nach Q1019 (25.12.2026) ebenfalls draußen
RECHTLICH_GESPERRT = ("myworkdayjobs.com", "myworkdaysite.com", "smartrecruiters.com")


def rechtlich_gesperrt(host):
    h = (host or "").lower().rstrip(".")
    return any(h == d or h.endswith("." + d) for d in RECHTLICH_GESPERRT)


class RobotsNichtErreichbar(Exception):
    def __init__(self, text, status=None):
        super().__init__(text)
        self.status = status


def _adresse(url):
    """Nur HTTP(S), keine Anmeldedaten/Steuerzeichen; Fragmente werden nicht angefordert."""
    if (not isinstance(url, str) or not url or "\\" in url
            or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url)):
        raise ValueError("Ungültige HTTP-Adresse")
    try:
        teile = urlsplit(url)
        port = teile.port
        if (teile.scheme not in {"http", "https"} or not teile.hostname or "%" in teile.hostname
                or teile.username is not None or teile.password is not None or port == 0):
            raise ValueError("Ungültige HTTP-Adresse")
        host = teile.hostname.encode("idna").decode("ascii").lower()
    except (ValueError, UnicodeError):
        raise ValueError("Ungültige HTTP-Adresse") from None
    netloc = f"[{host}]" if ":" in host else host
    if port is not None and port != (443 if teile.scheme == "https" else 80):
        netloc += f":{port}"
    basis = f"{teile.scheme}://{netloc}"
    return urlunsplit((teile.scheme, netloc, teile.path or "/", teile.query, "")), basis


def _verbinde_oeffentlich(ziel, timeout, source_address):
    # Hook einer einzelnen HTTPSConnection: nur hier wird der Name für TCP aufgelöst.
    host, port = ziel
    eintraege = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    ips = [ipaddress.ip_address(e[4][0]) for e in eintraege]
    if not ips or any(not ip.is_global or ip.is_multicast or ip.is_reserved
                      or (ip.version == 6 and (ip.is_site_local or ip.scope_id or ip.sixtofour or ip.teredo))
                      for ip in ips):
        raise ValueError("Keine öffentliche Zieladresse")

    ende = time.monotonic() + timeout
    fehler = None
    for ip in ips:
        rest = ende - time.monotonic()
        if rest <= 0:
            raise TimeoutError("Zeitlimit beim Verbindungsaufbau")
        try:
            sock = socket.socket(socket.AF_INET if ip.version == 4 else socket.AF_INET6, socket.SOCK_STREAM)
        except OSError as exc:
            fehler = exc
            continue
        try:
            sock.settimeout(rest)
            sock.connect((str(ip), port))
            sock.settimeout(timeout)
            return sock
        except OSError as exc:
            sock.close()
            fehler = exc
    raise fehler


def _get_gepinnt(url):
    return _gepinnt("GET", url)


def _post_gepinnt(url, daten):
    """POST mit JSON-Körper über dieselbe gepinnte Verbindung wie GET (IP vor dem Verbinden geprüft, TLS auf den
    Originalhost, Größenlimit); Weiterleitungen lehnt _mit_weiterleitungen für POST ab."""
    return _gepinnt("POST", url, json.dumps(daten, ensure_ascii=False).encode("utf-8"))


def _gepinnt(methode, url, koerper=None):
    teile = urlsplit(url)
    if (teile.scheme != "https" or teile.port not in (None, 443)
            or teile.username is not None or teile.password is not None):
        raise ValueError("Nur HTTPS auf Port 443 erlaubt")
    pfad = requests.utils.requote_uri(urlunsplit(("", "", teile.path, teile.query, "")))
    verbindung = HTTPSConnection(teile.hostname, 443, timeout=TIMEOUT, context=ssl.create_default_context())
    # TLS prüft weiterhin den Originalhost und http.client setzt den dazugehörigen Host-Header.
    verbindung._create_connection = _verbinde_oeffentlich
    try:
        kopf = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
        if koerper is not None:
            kopf["Content-Type"] = "application/json"
        verbindung.request(methode, pfad, body=koerper, headers=kopf)
        with verbindung.getresponse() as roh:
            kodierung = roh.getheader("Content-Encoding", "identity").strip().lower()
            if kodierung not in ("identity", "gzip"):
                raise ValueError("Unerwartete HTTP-Inhaltskodierung")
            if roh.length is not None and roh.length > MAX_ANTWORT_BYTES:
                raise ValueError("HTTP-Antwort zu groß")
            inhalt = roh.read(MAX_ANTWORT_BYTES + 1)
            if len(inhalt) > MAX_ANTWORT_BYTES:
                raise ValueError("HTTP-Antwort zu groß")
            if roh.length:
                raise ValueError("Unvollständige HTTP-Antwort")
            if kodierung == "gzip" and inhalt:  # manche Server verpacken trotz „identity“; ausgepackt gilt dieselbe Grenze
                auspacker = zlib.decompressobj(wbits=31)
                try:
                    inhalt = auspacker.decompress(inhalt, MAX_ANTWORT_BYTES + 1)
                except zlib.error:
                    raise ValueError("Unerwartete HTTP-Inhaltskodierung") from None
                if len(inhalt) > MAX_ANTWORT_BYTES:
                    raise ValueError("HTTP-Antwort zu groß")
                if not auspacker.eof or auspacker.unused_data:
                    raise ValueError("Unvollständige HTTP-Antwort")
            antwort = requests.Response()
            antwort.url, antwort.status_code, antwort.reason = url, roh.status, roh.reason
            antwort.headers.update(roh.getheaders())
            antwort.encoding = requests.utils.get_encoding_from_headers(antwort.headers)
            antwort._content, antwort._content_consumed = inhalt, True
            return antwort
    except TimeoutError as exc:
        raise requests.Timeout("Zeitlimit beim HTTPS-Abruf") from exc
    except (OSError, HTTPException) as exc:
        raise requests.ConnectionError("HTTPS-Abruf fehlgeschlagen") from exc
    finally:
        verbindung.close()


def _get(basis: str, url: str, daten=None) -> requests.Response:
    if _frist is not None and time.monotonic() >= _frist:
        raise FristAbgelaufen()
    # Ein Protokoll-/Port- oder Unteradressen-Wechsel (www./jobs./karriere.) gibt derselben Firma kein zweites Kontingent.
    domain = registrierbare_domain(urlsplit(basis).hostname)
    # Firmen laufen parallel (run.PARALLEL): Warten + Anfrage je Domain unter einer Sperre, nie zwei gleichzeitig.
    with _sperren.setdefault(domain, threading.Lock()):
        warte = _zuletzt.get(domain, float("-inf")) + PAUSE - time.monotonic()
        if warte > 0:
            time.sleep(warte)
        try:
            if daten is not None:  # POST (nur sende): gleiche Pause je Domain, keine Weiterleitung
                if _ipbindung.get():
                    return hoechstens(ANFRAGE_S, _post_gepinnt, url, daten)
                return hoechstens(ANFRAGE_S, requests.post, url, json=daten, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, allow_redirects=False)
            if _ipbindung.get():
                return hoechstens(ANFRAGE_S, _get_gepinnt, url)
            return hoechstens(ANFRAGE_S, requests.get, url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, allow_redirects=False)
        finally:
            _zuletzt[domain] = time.monotonic()


def _mit_weiterleitungen(url, robots_pruefen, pruefe=None, daten=None):
    gesehen = set()
    for hops in range(MAX_REDIRECTS + 1):
        url, basis = _adresse(url)
        if url in gesehen:
            raise requests.TooManyRedirects("Weiterleitungsschleife")
        gesehen.add(url)
        if ist_portal(urlsplit(url).hostname):  # vor robots.txt, vor jedem Abruf und jeder Weiterleitung
            raise Jobportal(url)
        if rechtlich_gesperrt(urlsplit(url).hostname):
            raise RechtlichGesperrt(url)
        if pruefe:
            pruefe(url)  # z. B. Nachrüsten: Ziel darf nie intern sein, auch nach Weiterleitung
        if robots_pruefen and not _darf(basis, url, pruefe):
            raise VerbotenDurchRobots(url)
        antwort = _get(basis, url) if daten is None else _get(basis, url, daten)
        if antwort.status_code not in _REDIRECTS:
            return antwort
        if daten is not None:  # ein POST wird nie umgeleitet nachgesendet
            antwort.close()
            raise ValueError("Weiterleitung bei POST nicht erlaubt")
        try:
            if hops == MAX_REDIRECTS:
                raise requests.TooManyRedirects("Zu viele Weiterleitungen", response=antwort)
            ziel = antwort.headers.get("Location")
            if not isinstance(ziel, str) or not ziel:
                raise ValueError("Weiterleitung ohne gültiges Ziel")
            # Vor urljoin prüfen: urlsplit würde manche Steuerzeichen still entfernen.
            if "\\" in ziel or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in ziel):
                raise ValueError("Ungültiges Weiterleitungsziel")
            url, _ = _adresse(urljoin(url, ziel))
        finally:
            antwort.close()


class Robots:
    """robots.txt nach RFC 9309 (P93): Gruppen unseres Produkt-Tokens, sonst `*`; die längste passende Regel gilt, bei
    Gleichstand Allow; `*` und `$` wie im Standard. urllib.robotparser nahm die erste Regel – je nach Reihenfolge zu
    streng (Allow nach Disallow: /) oder zu locker (Allow: / vor Disallow: /intern). Gleiche Methoden wie RobotFileParser.
    shortcut: Pfade werden nicht prozent-normalisiert verglichen; erst nötig, falls eine Firma kodierte Regeln nutzt."""

    def __init__(self, text):
        gruppen, aktuell, self._sitemaps = [], None, []
        for zeile in text.lstrip('﻿').splitlines():  # BOM (z. B. IIS) würde die erste Agentenzeile verstecken
            feld, _, wert = zeile.split('#', 1)[0].partition(':')
            feld, wert = feld.strip().lower(), wert.strip()
            if feld == 'sitemap' and wert:
                self._sitemaps.append(wert)
            elif feld == 'user-agent':
                if aktuell is None or aktuell[1]:  # Agentenzeile nach Regeln beginnt eine neue Gruppe
                    aktuell = ([], [])
                    gruppen.append(aktuell)
                aktuell[0].append(wert.lower())
            elif feld in ('allow', 'disallow') and wert and aktuell is not None:
                aktuell[1].append((feld == 'allow', wert))
        token = USER_AGENT.split('/')[0].lower()
        eigene = [r for agenten, regeln in gruppen if token in agenten for r in regeln]
        self._regeln = eigene if any(token in a for a, _ in gruppen) else [r for a, regeln in gruppen if '*' in a for r in regeln]

    @staticmethod
    def _passt(muster, pfad):
        ende = muster.endswith('$')
        rx = '.*'.join(re.escape(teil) for teil in (muster[:-1] if ende else muster).split('*'))
        return re.match(rx + ('$' if ende else ''), pfad) is not None

    def can_fetch(self, _agent, url):
        t = urlsplit(url)
        pfad = (t.path or '/') + ('?' + t.query if t.query else '')
        if t.path == '/robots.txt':
            return True
        treffer = [(len(m), erlaubt) for erlaubt, m in self._regeln if self._passt(m, pfad)]
        return max(treffer)[1] if treffer else True  # max: längste Regel, bei Gleichstand True (Allow)

    def site_maps(self):
        return self._sitemaps or None


def _darf(basis: str, url: str, pruefe=None) -> bool:
    # Q702: Common Crawl sperrt per robots.txt alles, schreibt dort aber, die CDX-API sei davon nicht gemeint. Nur Index-Pfade.
    # collinfo.json erlaubt die Datei selbst; die Ausnahme bleibt für die Indexpfade /CC-MAIN- (Parser seit P93 nach RFC 9309).
    pfad = urlsplit(url).path
    if basis == "https://index.commoncrawl.org" and (pfad.startswith("/CC-MAIN-") or pfad == "/collinfo.json"):
        return True
    if basis not in _robots:
        parser = None
        try:
            # RFC 9309: Redirect-Regeln gehören zum Ursprung. Keine rekursive Robots-Abfrage
            # für den Ablageort der Datei; die Domainpause gilt trotzdem für jeden Hop.
            antwort = _mit_weiterleitungen(basis + "/robots.txt", robots_pruefen=False, pruefe=pruefe)
        except (requests.RequestException, ValueError) as e:
            status = getattr(getattr(e, "response", None), "status_code", None)
            raise RobotsNichtErreichbar("robots.txt nicht erreichbar", status) from e
        if antwort.status_code >= 500:
            raise RobotsNichtErreichbar(f"{basis}: HTTP {antwort.status_code}", antwort.status_code)
        if antwort.status_code < 400:  # 4xx: alles erlaubt
            parser = Robots(antwort.text)
        _robots[basis] = parser
    parser = _robots[basis]
    return parser is None or parser.can_fetch(USER_AGENT, url)


def hole(url: str, pruefe=None) -> requests.Response:
    pruefungen = (*_zielpruefungen.get(), *((pruefe,) if pruefe else ()))
    if pruefungen:
        def pruefe(url):
            for schutz in pruefungen:
                schutz(url)
    antwort = _mit_weiterleitungen(url, robots_pruefen=True, pruefe=pruefe)
    antwort.raise_for_status()
    return antwort


def sende(url: str, daten, pruefe=None) -> requests.Response:
    """POST mit JSON-Körper, z. B. die öffentliche Suchschnittstelle eines Karriereportals: gleiche robots.txt-Prüfung,
    Pause je Domain, Jobportal- und Zielschutz wie `hole`; folgt keiner Weiterleitung."""
    pruefungen = (*_zielpruefungen.get(), *((pruefe,) if pruefe else ()))
    if pruefungen:
        def pruefe(url):
            for schutz in pruefungen:
                schutz(url)
    antwort = _mit_weiterleitungen(url, robots_pruefen=True, pruefe=pruefe, daten=daten)
    antwort.raise_for_status()
    return antwort
