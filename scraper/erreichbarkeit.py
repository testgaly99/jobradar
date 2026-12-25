"""Messlauf „Erreichbarkeit“: ordnet Firmen ohne Stellenliste einer Klasse zu (KLASSEN), welcher Leseweg fehlt.

Nur lesen: der Messlauf ändert weder Datenbank noch Firmeneinträge.
"""
import argparse
import gzip
import json
import posixpath
import re
import sys
import time
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from datetime import date
from functools import partial
from html import unescape
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

import requests

from scraper import companies, einrichtung, http, run
from scraper import db as datenbank
from scraper.ats import liste, sitemap
from scraper.nachruesten import pruefe_ziel

KLASSEN = {
    'A': 'sitemap_jobposting', 'B': 'liste_lesbar_heute', 'C': 'liste_ohne_blaettern', 'D': 'liste_ohne_stellenwort',
    'E': 'jobposting_auf_liste', 'F': 'feed', 'G': 'anbieter_embed', 'H': 'js_vermutet',
    'K': 'stellenlinks_ohne_jobposting', 'I': 'erreichbar_ohne_stellen', 'J': 'fehler_neu',
}
GRUND = 'Karriereseite nicht gefunden'
MAX_ANFRAGEN = 12
MAX_SITEMAP_DATEIEN = 3
MAX_LOCS = 5000
SCHREIB_ALLE = 25  # Firmen je Zwischenstand: ein Abbruch von außen kostet höchstens so viele Ergebnisse
SITEMAP_NAMEN = ('/sitemap.xml', '/sitemap_index.xml', '/sitemap-index.xml', '/sitemaps.xml', '/sitemap-jobs.xml',
                 '/jobs/sitemap.xml', '/karriere/sitemap.xml')
# Vorlage für {**LEERE_BELEGE, **belege}: die Kopie ist flach, Listen also neu zuweisen, nie per append ändern.
LEERE_BELEGE = {
    'links_gesamt': 0, 'links_firma': 0, 'gruppe_praefix': None, 'gruppe_groesse': 0, 'gruppe_stichproben': 0,
    'gruppe_bestaetigt': 0, 'gruppe_stellenwort': False, 'blaettern': False, 'sitemaps_gefunden': [],
    'sitemap_stellen': 0, 'sitemap_bestaetigt': 0, 'sitemap_dateien': 0, 'jobposting_auf_liste': 0, 'feed': None,
    'anbieter': None, 'js_hinweise': [], 'fehler': None, 'anfragen_grenze': False,
    'gruppen': [], 'unterseite': None,  # nur für spätere Auswertung ohne neuen Abruf, klasse() liest sie nicht
}

_LINK = re.compile(r'<link\b[^>]*>', re.I)
_MEHR_LADEN = re.compile(r'mehr laden|load more|weitere stellen', re.I)
_SPA = re.compile(r'id="root"|id="app"|data-reactroot|__NEXT_DATA__|ng-app|__nuxt')
_NOSCRIPT = re.compile(r'<noscript\b[^>]*>(?:(?!</noscript).)*?JavaScript', re.S | re.I)
_JOB_KARTE = re.compile(r'job|stelle|position|career|vacanc', re.I)
_KOMMENTAR = re.compile(r'kommentar|comment', re.I)
# Was holen und sitemap.xml_aus beim Laden einer Datei werfen (ValueError: kein/kaputtes XML, zu große Antwort;
# OSError: auch RequestException und DNS-Fehler; LookupError: unbekannte XML-Kodierung)
_LADEFEHLER = (OSError, LookupError, http.VerbotenDurchRobots, http.RobotsNichtErreichbar, ValueError,
               ET.ParseError, gzip.BadGzipFile, EOFError, zlib.error)


class AnfragenGrenze(Exception):
    """Kein Abruf mehr für diese Firma: MAX_ANFRAGEN erreicht oder Host hat abgewiesen (429, bei Seiten auch 403).

    Direkt von Exception, damit _LADEFEHLER sie nicht schluckt."""


class _Anfragen(list):
    """Abgerufene Adressen einer Firma; die Merker bleiben, auch wenn ein Aufrufer die Ausnahme verschluckt."""
    grenze_erreicht = abgewiesen = False
    geladen = 0


def _zaehlend(holen, grenze=None):
    grenze = MAX_ANFRAGEN if grenze is None else grenze
    zustand = _Anfragen()

    def zaehlen(url, datei=False):
        """datei: robots.txt oder Sitemap; manche Server melden fehlende Dateien mit 403, das ist keine Absage (429 immer)."""
        if zustand.abgewiesen:
            raise AnfragenGrenze
        if len(zustand) >= grenze:
            zustand.grenze_erreicht = True
            raise AnfragenGrenze
        zustand.append(url)
        try:
            antwort = holen(url)
        except requests.HTTPError as exc:  # Q288: eine Absage gilt für den ganzen Host
            zustand.abgewiesen = getattr(exc.response, 'status_code', 0) in ((429,) if datei else (403, 429))
            raise
        zustand.geladen += 1
        return antwort
    return zaehlen, zustand


def _kaputt(url):
    """Adresse, an der urlsplit/urljoin scheitern („https://[kaputt“): nur sie überspringen."""
    try:
        urlsplit(url)
    except ValueError:
        return True
    return False


def _pfad(url):
    """Pfad und Abfrage ohne Host: „jobs.“ im Hostnamen sagt nichts über die einzelne Adresse."""
    return '?'.join(urlsplit(url)[2:4])


def _stellen_zuerst(urls):
    return sorted(urls, key=lambda u: not _JOB_KARTE.search(_pfad(u)))  # stabil, sonst bleibt die Reihenfolge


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
    """Links desselben Hosts je Verzeichnis (ab 3): Stellenwort im Präfix zuerst, dann Karrierewort, dann Größe."""
    seite = urldefrag(seiten_url)[0]
    host = _host(seite)
    gruppen = {}
    for link in dict.fromkeys(urldefrag(l)[0] for l in links if not _kaputt(l)):
        teile = urlsplit(link)
        if (_host(link) != host or link == seite or einrichtung.LISTENENDE.search(teile.path)
                or einrichtung.NICHT_FOLGEN.search(teile.path)):
            continue
        gruppen.setdefault(_verzeichnis(link), []).append(link)
    return sorted((g for g in gruppen.items() if len(g[1]) >= 3),
                  key=lambda g: (not einrichtung._merkmal(g[0]), not einrichtung.KARRIERE.search(g[0]), -len(g[1])))


def _proben(gruppe):
    """Zwei Adressen ab der Mitte wie einrichtung._bestaetigt: vorn steht oft „Initiativbewerbung“ oder „Ausbildung“."""
    n = len(gruppe)
    return list(dict.fromkeys(gruppe[i] for i in (n // 2, 2 * n // 3, n - 1)))[:2]


def _feed(html, seiten_url):
    """Erster Feed mit Stellenwort in Adresse oder Titel; Blog- und Kommentarfeed hat fast jede WordPress-Seite."""
    for m in _LINK.finditer(html):
        a = {k.lower(): v for k, v in sitemap._ATTR.findall(m.group(0))}
        if (a.get('rel', '').lower() == 'alternate' and a.get('href')
                and a.get('type', '').lower() in ('application/rss+xml', 'application/atom+xml')):
            ziel = unescape(a['href'])
            if _kaputt(ziel):
                continue
            ziel = urljoin(seiten_url, ziel)
            worte = f"{_pfad(ziel)} {a.get('title', '')}"
            if (_JOB_KARTE.search(worte) or einrichtung.KARRIERE.search(worte)) and not _KOMMENTAR.search(worte):
                return ziel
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
    """Sitemap-Adressen eines Hosts: erst aus robots.txt (https, gleicher Host oder gleiche Firma; Stellenwort zuerst,
    denn MAX_SITEMAP_DATEIEN reicht oft nicht für alle), dann die geratenen Standardnamen."""
    host, karten = urlsplit(basis).hostname, []
    for zeile in (robots_text or '').splitlines():
        if zeile.lower().startswith('sitemap:'):
            karte = zeile.split(':', 1)[1].strip()
            if _kaputt(karte):
                continue
            teile = urlsplit(karte)
            if teile.scheme == 'https' and (teile.hostname == host or einrichtung._gleiche_firma(teile.hostname, host)):
                karten.append(karte)
    return list(dict.fromkeys(_stellen_zuerst(karten) + [basis + name for name in SITEMAP_NAMEN]))


def _sitemap_stellen(kandidaten, holen, hole_datei=None):
    """Erste Kandidatin mit bestätigter Stellenseite, sonst die Zahl der ersten mit Stellenadressen;
    das Dateibudget gilt für alle zusammen."""
    hole_datei = hole_datei or holen
    geladen, anzahl, bestaetigt = [], 0, 0
    for kandidat in kandidaten:
        ziele, locs = [kandidat], []
        while ziele and len(geladen) < MAX_SITEMAP_DATEIEN:
            ziel = ziele.pop(0)
            try:
                wurzel = sitemap.xml_aus(hole_datei(ziel).content)
            except _LADEFEHLER:
                continue
            except AnfragenGrenze:  # bis hierher Gesammeltes behalten
                break
            geladen.append(ziel)
            texte = [e.text.strip() for e in wurzel.iter() if e.tag.endswith('loc') and e.text]
            adressen = [urljoin(ziel, t) for t in texte if not _kaputt(t)]
            if wurzel.tag.endswith('sitemapindex'):
                ziele = _stellen_zuerst(adressen) + ziele
            else:
                locs += adressen
        locs = locs[:MAX_LOCS]
        stellen = einrichtung._stellenadressen(locs)
        tief = [u for u in stellen or locs if len(urlsplit(u).path.strip('/').split('/')) >= 2]
        bestaetigt = sum(einrichtung._stellenseite(holen, u) for u in tief[:3])
        if bestaetigt:
            anzahl = len(stellen) or len(locs)
            break
        anzahl = anzahl or len(stellen)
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
    # K nur bei stellenartigem Präfix: Navigation („/“) und Untermenü („/karriere/“) hat fast jede Seite.
    if (einrichtung._merkmal(b['gruppe_praefix'] or '') and b['gruppe_groesse'] >= 3 and b['gruppe_stichproben'] >= 1
            and 'host-abgewiesen' not in b['js_hinweise']):
        return 'K'
    kein_js = {'portal-weiterleitung', 'analyse-abbruch', 'host-abgewiesen', 'unterseite-geladen'}
    return 'H' if set(b['js_hinweise']) - kein_js else 'I'


def _erste_seite(holen, url, belege):
    """M1: die Karriereseite, oder None (der Grund steht dann in belege)."""
    try:
        return holen(url)
    except http.Jobportal:
        belege['js_hinweise'] = ['portal-weiterleitung']
    except http.VerbotenDurchRobots:
        belege['fehler'] = 'robots'
    except requests.HTTPError as exc:
        belege['fehler'] = f'HTTP {exc.response.status_code}'
    except (OSError, ValueError, http.RobotsNichtErreichbar) as exc:  # OSError: auch DNS-Fehler aus pruefe_ziel
        belege['fehler'] = type(exc).__name__
    return None


def _seiten_belege(html, seiten_url, links, gruppen):
    seite, host = urldefrag(seiten_url)[0], _host(seiten_url)
    firmenlinks = [l for l in dict.fromkeys(urldefrag(l)[0] for l in links) if einrichtung._gleiche_firma(_host(l), host)]
    anbieter = einrichtung.anbieter_im_quelltext(html)
    return {'links_gesamt': len(links), 'links_firma': len(firmenlinks), 'feed': _feed(html, seiten_url),
            'jobposting_auf_liste': _jobposting_auf_liste(html), 'anbieter': anbieter[0] if anbieter else None,
            'js_hinweise': _js_hinweise(html, len(firmenlinks)),
            'gruppen': [{'praefix': p, 'groesse': len(g), 'beispiele': _proben(g)} for p, g in gruppen[:10]],
            'unterseite': next((l for l in firmenlinks
                                if l != seite and einrichtung._SUCHSEITE.search(urlsplit(l).path)), None)}


def _gruppen_belege(gruppen, holen, zustand):
    """M2: höchstens 2 Gruppen mit je 2 Stichproben; berichtet die bestätigte, sonst die erste Gruppe."""
    erste = {}
    for praefix, gruppe in gruppen[:2]:
        vorher = zustand.geladen  # nur Geladenes zählt als Stichprobe; _stellenseite verschluckt Fehler und Grenze
        bestaetigt = sum(einrichtung._stellenseite(holen, url) for url in _proben(gruppe))
        befund = {'gruppe_praefix': praefix, 'gruppe_groesse': len(gruppe),
                  'gruppe_stichproben': zustand.geladen - vorher, 'gruppe_bestaetigt': bestaetigt,
                  'gruppe_stellenwort': bool(einrichtung._merkmal(gruppe[0]))}
        if bestaetigt:
            return befund
        erste = erste or befund
    return erste


def _seite_auswerten(seite, belege, holen, zustand, bekannt=()):
    """M1, M2 und M4 einer geladenen Seite, schrittweise in belege (ein Abbruch behält Gesammeltes); liefert ihre Links.

    Gruppen nur aus bekannten Links (dieselbe Navigation wie auf der ersten Seite) bekommen keine Stichproben."""
    links = einrichtung._Links(seite.text, seite.url).links
    gruppen = _links_gruppen(links, seite.url)
    belege.update(_seiten_belege(seite.text, seite.url, links, gruppen))
    belege.update(_gruppen_belege([g for g in gruppen if not set(g[1]) <= set(bekannt)], holen, zustand))
    belege['blaettern'] = any(liste._blaetterseite(l, seite.url) for l in links)
    return links


def _stellenlinks(belege):
    return sum(g['groesse'] for g in belege['gruppen'] if einrichtung._merkmal(g['praefix']))


def _unterseite_ergaenzen(belege, bekannt, holen, zustand):
    """M2b (Q1026): Die Stellenliste liegt oft einen Klick tiefer; wertet belege['unterseite'] wie die erste Seite aus."""
    try:
        seite = holen(belege['unterseite'])
    except http.Jobportal:
        belege['js_hinweise'] = belege['js_hinweise'] + ['portal-weiterleitung']
        return
    except (*_LADEFEHLER, AnfragenGrenze):
        return
    unten = dict(LEERE_BELEGE)
    try:
        _seite_auswerten(seite, unten, holen, zustand, bekannt)
        if unten['gruppe_bestaetigt'] or _stellenlinks(unten) > _stellenlinks(belege):
            belege.update({k: wert for k, wert in unten.items()
                           if k.startswith(('gruppe', 'links_', 'blaettern'))})
        for k in ('jobposting_auf_liste', 'feed', 'anbieter'):
            belege[k] = belege[k] or unten[k]
    finally:
        # JS-Hinweise beider Seiten: eine JavaScript-Liste unten darf H nicht zu I machen
        belege['js_hinweise'] = list(dict.fromkeys(belege['js_hinweise'] + unten['js_hinweise'])) + ['unterseite-geladen']


def _sitemap_belege(seiten_url, holen):
    """M3: Sitemaps des Hosts der Karriereseite."""
    teile = urlsplit(seiten_url)
    basis = f'{teile.scheme}://{teile.netloc}'
    hole_datei = partial(holen, datei=True)
    try:
        robots = einrichtung._Robots(hole_datei).text(basis)
    except _LADEFEHLER:
        robots = None
    return _sitemap_stellen(_sitemap_kandidaten(basis, robots), holen, hole_datei)


def klassifiziere(firma, holen=None):
    """Belege und Klasse einer Firma, höchstens MAX_ANFRAGEN Abrufe; Zielschutz wie einrichtung._finde_portal."""
    start = time.monotonic()
    echt = holen or http.hole
    pruefung = einrichtung.host_pruefung(einrichtung.sperrhosts(firma))

    def sicher(url):
        pruefung(url)
        return echt(url)

    holen, zustand = _zaehlend(sicher, MAX_ANFRAGEN)
    belege, seiten_url = dict(LEERE_BELEGE), None
    with http.zielschutz(pruefung), http.zielschutz(pruefe_ziel, gepinnt=True):
        try:
            seite = _erste_seite(holen, firma.get('careers_url'), belege)
            if seite is not None:
                seiten_url = seite.url
                links = _seite_auswerten(seite, belege, holen, zustand)
                if belege['unterseite'] and not belege['gruppe_bestaetigt']:
                    _unterseite_ergaenzen(belege, {urldefrag(l)[0] for l in (seiten_url, *links) if _host(l) == _host(seiten_url)}, holen, zustand)
                belege.update(_sitemap_belege(seiten_url, holen))
        except AnfragenGrenze:
            pass
        except (OSError, ValueError, LookupError):
            # Netz für Unvorhergesehenes: eine Firma darf den Lauf nicht abbrechen, bleibt aber sichtbar markiert.
            belege['js_hinweise'] = belege['js_hinweise'] + ['analyse-abbruch']
    if zustand.abgewiesen:
        belege['js_hinweise'] = belege['js_hinweise'] + ['host-abgewiesen']
    belege['anfragen_grenze'] = zustand.grenze_erreicht
    return {'name': firma.get('name'), 'klasse': klasse(belege), 'careers_url': firma.get('careers_url'),
            'seiten_url': seiten_url, 'belege': belege, 'anfragen': len(zustand),
            'dauer_s': round(time.monotonic() - start, 1)}


def firmen_auswahl(oeffentlich, privat, db_namen):
    """Offene Firmen ohne gefundene Karriereseite: öffentliche nur aus der DB-Liste, private nur außerhalb."""
    kandidaten = ([f for f in oeffentlich if f.get('name') in db_namen]
                  + [f for f in privat if f.get('name') not in db_namen])
    je_name = {}
    for f in kandidaten:
        if f.get('status') == 'offen' and f.get('status_grund') == GRUND and f.get('careers_url'):
            je_name.setdefault(f['name'], f)
    return [je_name[name] for name in sorted(je_name)]


def _firmen_laden(korrektur_pfad):
    korrekturen = Path(korrektur_pfad)
    oeffentlich = companies.lade_unternehmen(korrekturen.parent / 'companies.csv')
    staende = datenbank.suchstaende()  # trägt die gespeicherten Hostsperren für einrichtung.sperrhosts
    if staende is None:
        raise ValueError('Migration 040 erforderlich')

    def mit_stand(firmen):
        return [dict(f, _suchstand=staende.get(f['name'], {})) for f in firmen]

    return (mit_stand(companies.wende_korrekturen_an(oeffentlich, korrekturen)),
            mit_stand(datenbank.db_firmen('offen')), set(datenbank.oeffentliche_firmennamen()))


def zusammenfassung(ergebnisse, gesamt, ab):
    """Markdown-Bericht zum Messlauf (enthält Firmennamen, gehört nicht ins Log)."""
    zeilen = [f'# Erreichbarkeit – Messlauf {date.today().isoformat()}', '',
              f'{len(ergebnisse)} von {gesamt} klassifiziert (ab {ab})', '',
              '| Klasse | Bedeutung | Firmen | Anteil |', '|---|---|---|---|']
    je_klasse = {k: [e for e in ergebnisse if e['klasse'] == k] for k in KLASSEN}
    for k, faelle in je_klasse.items():
        anteil = round(100 * len(faelle) / len(ergebnisse)) if ergebnisse else 0
        zeilen.append(f'| {k} | {KLASSEN[k]} | {len(faelle)} | {anteil} % |')
    for k, faelle in je_klasse.items():
        if faelle:
            zeilen += ['', f'## {k} {KLASSEN[k]}', '']
            zeilen += [f"- {e['name']} – {e['careers_url']}" for e in faelle[:5]]
    grenze = sum(e['belege']['anfragen_grenze'] for e in ergebnisse)
    if grenze:
        zeilen += ['', f'Anfragengrenze erreicht: {grenze} Firmen']
    return '\n'.join(zeilen) + '\n'


def _sicher_klassifiziere(firma, holen):
    """Eine unerwartete Seite darf den langen Lauf nicht kosten; ohne Meldung, die Namen oder Adressen nennt."""
    try:
        return klassifiziere(firma, holen)
    except Exception as exc:
        return {'name': firma.get('name'), 'klasse': 'J', 'careers_url': firma.get('careers_url'), 'seiten_url': None,
                'belege': {**LEERE_BELEGE, 'fehler': type(exc).__name__}, 'anfragen': 0, 'dauer_s': 0}


def _zaehler(ergebnisse):
    zahlen = Counter(e['klasse'] for e in ergebnisse)
    return ', '.join(f'{k}={zahlen[k]}' for k in KLASSEN if zahlen[k]) or 'keine'


def main(argv, holen=http.hole, firmen_laden=_firmen_laden, jetzt=time.monotonic,
         korrektur_pfad='data/firmen_korrekturen.csv'):
    parser = argparse.ArgumentParser(prog='erreichbarkeit')
    messen = parser.add_subparsers(dest='befehl', required=True).add_parser('messen')
    messen.add_argument('--ab', type=int, default=0)
    messen.add_argument('--anzahl', type=int, default=0)
    messen.add_argument('--ausgabe', required=True)
    messen.add_argument('--budget-min', type=int, default=80)
    args = parser.parse_args(argv)
    start = jetzt()
    try:
        firmen = firmen_auswahl(*firmen_laden(korrektur_pfad))
    except Exception as exc:
        print(f'Erreichbarkeit: Firmenliste nicht ladbar ({type(exc).__name__})')
        return 1
    auswahl = firmen[args.ab:][:args.anzahl or None]
    n, ergebnisse, abbruch = len(auswahl), [], False
    ziel = Path(args.ausgabe)
    ziel.mkdir(parents=True, exist_ok=True)

    def sichern():
        run._schreibe_text(ziel / 'ergebnisse.json', json.dumps(ergebnisse, ensure_ascii=False, indent=1))

    print(f'Erreichbarkeit: {n} Firmen ausgewählt (ab {args.ab})', flush=True)
    for firma in auswahl:
        if jetzt() - start >= args.budget_min * 60 - 60:
            abbruch = True
            break
        ergebnisse.append(_sicher_klassifiziere(firma, holen))
        if len(ergebnisse) % SCHREIB_ALLE == 0:
            sichern()
            print(f'Erreichbarkeit: {len(ergebnisse)}/{n}, Klassen {_zaehler(ergebnisse)}', flush=True)
    bericht = zusammenfassung(ergebnisse, len(firmen), args.ab)
    if abbruch:
        i = len(ergebnisse)
        bericht += f'\nabgebrochen nach {i} von {n}; Fortsetzung: --ab {args.ab + i}\n'
    sichern()
    run._schreibe_text(ziel / 'zusammenfassung.md', bericht)
    if abbruch:
        print(f'Erreichbarkeit: Budget erreicht nach {len(ergebnisse)}/{n}')
    else:
        print(f'Erreichbarkeit: fertig, Klassen {_zaehler(ergebnisse)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
