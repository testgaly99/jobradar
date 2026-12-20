"""Probe Google/Microsoft (Plan 2026-12-18 Task 1): wie liefern die Karriereseiten ihre Stellen? Nur lesen, nichts speichern.
Microsoft höchstens 2 Abrufe, Google höchstens 3 (plus robots.txt), alles über scraper/http.py (robots, 1 Anfrage/s).
Das Protokoll ist öffentlich: nur Feldnamen, Zahlen, höchstens 3 Titel, nie Volltext. Bei HTTP 429 endet der Teil, ohne Wiederholung."""
import json
import os
import re
import sys
from html import unescape
from urllib.parse import urljoin, urlsplit

import requests

from scraper import browser_seite, http, nachruesten

MS_BASIS = "https://apply.careers.microsoft.com"
MS_SUCHE = MS_BASIS + "/api/pcsx/search?domain=microsoft.com&query=&location=Germany&start=0"
G_LISTE = "https://www.google.com/about/careers/applications/jobs/results?location=Germany&sort_by=date"
G_PFAD = "https://www.google.com/about/careers/applications/"
_GESAMT = {"count", "total", "totalcount", "total_count", "numfound", "totalhits", "total_hits"}
_LD = re.compile(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)
_AF = re.compile(r"AF_initDataCallback\(\{key:\s*'([^']+)'[^\[{]*?data:\s*")
_ZEILEN = 150


class Abbruch(Exception):
    """Teil endet (429, Verbot, Fehler); steht schon im Protokoll."""


def geruest(obj, pfad="", tiefe=0):
    """Schlüsselpfade mit Typ und Listenlängen, nie Werte."""
    typ = {str: "str", int: "int", float: "float", bool: "bool", type(None): "null"}
    if isinstance(obj, dict) and tiefe < 6:
        return [z for k, v in obj.items() for z in geruest(v, f"{pfad}.{k}" if pfad else str(k), tiefe + 1)]
    if isinstance(obj, list):
        return [f"{pfad}: list[{len(obj)}]"] + (geruest(obj[0], pfad + "[]", tiefe + 1) if obj else [])
    return [f"{pfad}: {typ.get(type(obj), 'dict' if isinstance(obj, dict) else type(obj).__name__)}"]


def maske(wert):
    """Form einer ID/Adresse: Ziffern 9, Buchstaben a."""
    return re.sub(r"[A-Za-z]+", "a", re.sub(r"\d+", "9", str(wert)))


def _holen(hole, url, log):
    try:
        return hole(url)
    except requests.HTTPError as e:
        r = e.response
        status = getattr(r, "status_code", "?")
        log(f"HTTP {status}" + (f", Retry-After: {r.headers.get('Retry-After', 'nicht genannt')}, keine Wiederholung" if status == 429 else ""))
    except http.VerbotenDurchRobots:
        log("robots.txt verbietet den Abruf")
    except (requests.RequestException, ValueError) as e:
        log(f"Fehler: {type(e).__name__}")
    raise Abbruch


def _stellenliste(obj):
    """Längste Liste aus Objekten irgendwo in der Antwort (die Stellen)."""
    beste = []
    stapel = [obj]
    while stapel:
        o = stapel.pop()
        if isinstance(o, dict):
            stapel.extend(o.values())
        elif isinstance(o, list):
            if o and all(isinstance(x, dict) for x in o) and len(o) > len(beste):
                beste = o
            stapel.extend(o)
    return beste


def _felder(obj, test):
    """(Pfadname, Wert) aller Felder, deren Name `test` besteht."""
    stapel, aus = [obj], []
    while stapel:
        o = stapel.pop()
        if isinstance(o, dict):
            aus += [(k, v) for k, v in o.items() if test(k.lower())]
            stapel.extend(o.values())
        elif isinstance(o, list):
            stapel.extend(o)
    return aus


def _detailadresse(job):
    for teil in ("detail", "url"):
        for k, v in job.items():
            if teil in k.lower() and isinstance(v, str) and v.startswith(("/", "https://")):
                return urljoin(MS_BASIS, v)
    return None


def microsoft(hole=http.hole, log=print):
    try:
        r = _holen(hole, MS_SUCHE, log)
        daten = r.json()
        log(f"Suche: HTTP {r.status_code}")
        log("Gerüst: " + "; ".join(geruest(daten)[:60]))
        # Probe-Lauf 50509089558: eine Filterliste war länger als die Stellen, daher zuerst das Feld "positions"
        jobs = next((v for _, v in _felder(daten, lambda k: k == "positions") if isinstance(v, list) and v), None) or _stellenliste(daten)
        gesamt = [(k, v) for k, v in _felder(daten, lambda k: k in _GESAMT) if isinstance(v, int)]
        log(f"Gesamtzahl-Feld: {gesamt[:2]}, Seitengröße: {len(jobs)}")
        if not jobs:
            raise Abbruch
        titel = [str(j.get("name") or j.get("title")) for j in jobs[:3] if j.get("name") or j.get("title")]
        log("Titel: " + " | ".join(titel))
        ids = [(k, maske(v)) for k, v in jobs[0].items() if k.lower() in ("id", "displayjobid", "positionid")]
        urls = [(k, maske(v)) for k, v in jobs[0].items() if "url" in k.lower() and isinstance(v, str)]
        log(f"Form der Stellen-ID: {ids}, Stellen-URL: {urls}")
        adresse = _detailadresse(jobs[0])
        if not adresse:
            log("Keine Detailadresse in der Suchantwort")
            return
        log("Detailadresse (Form): " + maske(urlsplit(adresse).path))
        d = _holen(hole, adresse, log)
        try:
            dj = d.json()
            log("Detail-Gerüst: " + "; ".join(geruest(dj)[:60]))
            laengen = [len(v) for _, v in _felder(dj, lambda k: "description" in k) if isinstance(v, str)]
            log(f"Beschreibungsfeld: Längen {laengen}")
        except ValueError:
            log("Detail kein JSON")
        log("JSON-LD JobPosting: " + ("ja" if "JobPosting" in d.text else "nein"))
    except Abbruch:
        log("Microsoft-Teil beendet")


def google_links(html):
    """Verschiedene Stellenlinks jobs/results/<Ziffern…> in Reihenfolge, ohne Abfrageteil."""
    gesehen = {}
    for m in re.finditer(r"jobs/results/((\d+)[\w-]*)", html or ""):
        gesehen.setdefault(m.group(2), m.group(0))
    return list(gesehen.values())


def _datumsfolge(html):
    d = re.findall(r"\b20\d\d-\d\d-\d\d\b", html)[:10]
    if len(d) < 2:
        return f"{len(d)} Datumsangaben, keine Aussage"
    return "absteigend" if d == sorted(d, reverse=True) else "aufsteigend" if d == sorted(d) else "ungeordnet"


def _ld_schluessel(html):
    for roh in _LD.findall(html):
        try:
            o = json.loads(roh)
        except ValueError:
            continue
        for x in (o if isinstance(o, list) else [o]):
            if isinstance(x, dict) and "JobPosting" in str(x.get("@type")):
                return sorted(x)
    return None


def af_daten(html):
    """{"ds:N": data} aller AF_initDataCallback-Aufrufe; data, das kein JSON ist, wird der ValueError (nennt nur die Stelle)."""
    aus, dec = {}, json.JSONDecoder()
    for m in _AF.finditer(html or ""):
        try:
            aus[m.group(1)] = dec.raw_decode(html, m.end())[0]
        except json.JSONDecodeError as e:
            aus[m.group(1)] = ValueError(f"{e.msg}, Zeichen {e.pos - m.end()} im Block")
    return aus


def form(obj, pfad="", tiefe=0):
    """Indexpfade von Googles Positionsfeldern mit Typ, nie Werte: Text nur als Länge, Zahl als Ziffernzahl.
    Eine Liste aus mindestens 3 Listen gilt als Reihe gleich gebauter Einträge: nur der erste wird zerlegt."""
    if isinstance(obj, dict):
        return geruest(obj, pfad, tiefe)
    if isinstance(obj, list):
        kopf = [f"{pfad}: list[{len(obj)}]"]
        if tiefe >= 10 or not obj:
            return kopf
        if len(obj) >= 3 and all(isinstance(x, list) for x in obj):
            return kopf + form(obj[0], pfad + "[0]", tiefe + 1)
        return kopf + [z for i, x in enumerate(obj[:40]) for z in form(x, f"{pfad}[{i}]", tiefe + 1)]
    if isinstance(obj, str):
        return [f"{pfad}: str({len(obj)})"]
    if obj is None or isinstance(obj, bool):
        return [f"{pfad}: {'null' if obj is None else 'bool'}"]
    if isinstance(obj, int):
        return [f"{pfad}: int({len(str(abs(obj)))} Ziffern)"]
    return [f"{pfad}: {type(obj).__name__}"]


def _blaetter(obj, pfad):
    """(Pfad, Wert) aller Blätter; die Werte bleiben im Programm, ins Protokoll kommen nur Pfade."""
    if isinstance(obj, (list, dict)):
        for k, v in (enumerate(obj) if isinstance(obj, list) else obj.items()):
            yield from _blaetter(v, f"{pfad}[{k}]" if isinstance(obj, list) else f"{pfad}.{k}")
    else:
        yield pfad, obj


def _af_protokoll(art, html, titel, stellen_id, log):
    """Wo in den Skriptdaten stehen Titel, ID, Datum, Ort, Link, Text? Task 4 liest danach diese Pfade."""
    bloecke = af_daten(html)
    log(f"{art} AF-Blöcke: " + (", ".join(f"{k} (nicht lesbar: {v})" if isinstance(v, ValueError) else f"{k} ({type(v).__name__})"
                                         for k, v in bloecke.items()) or "keine"))
    zahl = lambda v: isinstance(v, int) and not isinstance(v, bool)
    tests = {
        "Titel": lambda v: isinstance(v, str) and unescape(v).strip() in titel,
        "Stellen-ID": lambda v: (isinstance(v, str) or zahl(v)) and str(v) == stellen_id,
        "Datum": lambda v: (zahl(v) and 1_500_000_000 <= v <= 2_100_000_000)
                           or (isinstance(v, str) and re.fullmatch(r"20\d\d-\d\d-\d\d.{0,20}", v) is not None),
        "Ort": lambda v: isinstance(v, str) and len(v) < 200 and re.search(r"germany|deutschland", v, re.I) is not None,
        "Link": lambda v: isinstance(v, str) and len(v) < 500 and (v.startswith("http") or "jobs/results/" in v),
    }
    for k, daten in bloecke.items():
        if isinstance(daten, ValueError):
            continue
        zeilen = form(daten, k)
        log(f"{art} Aufbau {k} ({len(zeilen)} Zeilen{', gekürzt' if len(zeilen) > _ZEILEN else ''}): " + "; ".join(zeilen[:_ZEILEN]))
        blaetter = list(_blaetter(daten, k))
        funde = []
        for name, test in tests.items():
            pfade = [p for p, v in blaetter if test(v)]
            if pfade:
                funde.append(f"{name} → {', '.join(pfade[:5])}" + (f" (+{len(pfade) - 5})" if len(pfade) > 5 else ""))
        texte = sorted(((len(v), p) for p, v in blaetter if isinstance(v, str)), reverse=True)[:3]
        if texte:
            funde.append("längste Texte → " + ", ".join(f"{p} ({n})" for n, p in texte))
        log(f"{art} Fundstellen {k}: " + ("; ".join(funde) or "keine"))


def _nummer(links):
    return re.search(r"\d+", links[0]).group() if links else None


def google(hole=http.hole, browser=browser_seite.lies, log=print):
    try:
        html = _holen(hole, G_LISTE, log).text
        links = google_links(html)
        log(f"Roh: {len(html.encode('utf-8'))} Bytes, Stellenlinks: {len(links)}, AF_initDataCallback: "
            f"{'ja' if 'AF_initDataCallback' in html else 'nein'}, JSON-LD: {'ja' if _LD.search(html) else 'nein'}")
        titel = [re.sub(r"<[^>]+>|\s+", " ", t).strip()[:100] for t in re.findall(r"<h3[^>]*>(.*?)</h3>", html, re.S)[:3]]
        log("Titel: " + " | ".join(titel))
        titel = {unescape(t) for t in titel}
        _af_protokoll("Liste", html, titel, _nummer(links), log)
        log("sort_by=date, Datumsfolge: " + _datumsfolge(html))
        if not links:
            try:
                r = browser(G_LISTE, nachruesten.pruefe_ziel)
            except Exception as e:
                log("Browser: HTTP 429, keine Wiederholung" if "429" in str(e) else f"Browser-Fehler: {type(e).__name__}")
                raise Abbruch
            links = google_links("\n".join(r.get("links") or []))
            log(f"Browser: Stellenlinks: {len(links)}, JSON-LD: {'ja' if r['jobposting'] else 'nein'}, Textlänge: {len(r['text'])}")
        if not links:
            raise Abbruch
        seite = _holen(hole, urljoin(G_PFAD, links[0]), log).text
        schluessel = _ld_schluessel(seite)
        laenge = len(re.sub(r"<[^>]+>|\s+", " ", seite))
        log(f"Detail: JSON-LD: {'ja' if schluessel else 'nein'}, Schlüssel: {schluessel}, Textlänge: {laenge}")
        _af_protokoll("Detail", seite, titel, _nummer(links), log)
    except Abbruch:
        log("Google-Teil beendet")


def main(teil=None):
    sys.stdout.reconfigure(encoding="utf-8")
    teil = (os.environ.get("TEIL", "") if teil is None else teil).strip().lower()
    if teil not in ("microsoft", "google"):
        raise SystemExit("Teil: microsoft oder google")
    (microsoft if teil == "microsoft" else google)()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
