"""Abgleich offener Firmen mit der offenen ATS-Mandantenliste (Plan 2026-12-08): messen (nichts schreiben), oeffentlich, privat.

Die Liste ist Fremddaten (CC BY 4.0, storesignalhq/ats-job-boards): nur per csv-Modul gelesen, Board-Adressen baut dieser
Code selbst aus ats + slug. Die Ausgabe nennt Namen nur für öffentliche Firmen; private erscheinen nie (Protokolle sind öffentlich).
Geschrieben werden nur Treffer: öffentlich als Korrekturzeilen (PR), privat direkt in die Datenbank (karriere_suche.uebernehmen).
"""
import csv
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urlsplit

from scraper import db as datenbank, http
from scraper.ats import ADAPTER
from scraper.ats_erkennung import erkenne_portal
from scraper.companies import lade_unternehmen, wende_korrekturen_an
from scraper.einrichtung import (NICHT_FOLGEN, _GENERISCH, _Links, _gleiche_firma, _probe, _quelltext_adressen,
                                 _quellenkorrekturen, host_pruefung, hostname, sperrhosts)
from scraper.karriere_suche import _name_auf_seite, kandidaten, uebernehmen
from scraper.nachruesten import pruefe_ziel
from scraper.quellen.websites import _kern, websites_zu_namen

UNTERSTUETZT = ('greenhouse', 'ashby', 'personio', 'recruitee')
SPALTEN = ('ats', 'slug', 'company_name')
MAX_BYTES = 20 * 1024 * 1024
KALIBRIERUNG = 50  # höchstens so viele Gegenproben an sicheren Namensvettern (Abrufe)
ATS_DOMAINS = {'greenhouse.io', 'ashbyhq.com', 'personio.de', 'personio.com', 'recruitee.com'}
IMPRESSUM = re.compile(r'impressum|imprint|legal-notice', re.I)
FEHLER = (ValueError, http.VerbotenDurchRobots, http.RobotsNichtErreichbar, OSError)
_UMLAUTE = str.maketrans({'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss'})
_RECRUITEE = re.compile(r'[a-z0-9-]+')


def schluessel(name):
    """Vergleichsschlüssel: ohne Rechtsform, ASCII, nur Buchstaben/Ziffern; zu kurz oder generisch = None (kein Abgleich)."""
    k = _kern(name).casefold().translate(_UMLAUTE)
    k = unicodedata.normalize('NFKD', k).encode('ascii', 'ignore').decode()
    k = re.sub(r'[^a-z0-9]', '', k)
    return None if len(k) < 4 or k in _GENERISCH else k


def baue_board(ats, slug):
    """Board-Adresse selbst gebaut und mit der vorhandenen Erkennung gegengeprüft; ungültig = None."""
    if ats == 'recruitee':
        return dict(ats=ats, ats_id=f'{slug}.recruitee.com', url=f'https://{slug}.recruitee.com') if _RECRUITEE.fullmatch(slug) else None
    url = {'greenhouse': 'https://boards.greenhouse.io/', 'ashby': 'https://jobs.ashbyhq.com/'}.get(ats)
    url = f'{url}{slug}' if url else f'https://{slug}.jobs.personio.de'
    e = erkenne_portal(url) if ats in UNTERSTUETZT else None
    # ats_id muss genau der Slug sein: „a/jobs/1“, „a?b“ oder Großschreibung im Host fallen so heraus.
    if e and e.status == 'erkannt' and e.kandidat.ats_typ == ats and e.kandidat.ats_id == slug:
        return dict(ats=ats, ats_id=slug, url=url)
    return None


def lade_liste(pfad):
    """Index Schlüssel -> Boards (alle ATS; nur die vier unterstützten haben ats_id/url) und Zeilenzahlen."""
    if os.path.getsize(pfad) > MAX_BYTES:
        raise ValueError('Liste zu groß')
    index, zeilen, unterstuetzt = defaultdict(list), 0, 0
    with open(pfad, encoding='utf-8-sig', newline='') as f:
        leser = csv.DictReader(f)
        if not set(SPALTEN) <= set(leser.fieldnames or ()):
            raise ValueError('Erwartete Spalten fehlen')
        for z in leser:
            zeilen += 1
            ats, slug, name = ((z.get(k) or '').strip() for k in SPALTEN)
            ats = ats.casefold()
            board = baue_board(ats, slug) if ats in UNTERSTUETZT else dict(ats=ats, ats_id=None, url=None)
            if not board:
                continue
            unterstuetzt += bool(board['ats_id'])
            for k in {schluessel(name), schluessel(re.sub(r'[-_]+', ' ', slug))} - {None}:
                if board not in index[k]:
                    index[k].append(board)
    return index, zeilen, unterstuetzt


def _id(typ, ats_id):
    ats_id = (ats_id or '').strip().lower()
    return ats_id + '.recruitee.com' if typ == 'recruitee' and ats_id and '.' not in ats_id else ats_id


def _hole(url, firma, holen):
    pruefung = host_pruefung(sperrhosts(firma))
    pruefung(url)
    with http.zielschutz(pruefung), http.zielschutz(pruefe_ziel, gepinnt=True):
        return holen(url)


def _regdom(url):
    return http.registrierbare_domain(hostname(url))


def _firmenlinks(links, board_url):
    """Links des Boards, die weder zum ATS noch zu Jobportalen oder Netzwerken führen (Logo, Website, Impressum)."""
    return [u for u in dict.fromkeys(links)
            if hostname(u) and not http.ist_portal(hostname(u)) and not NICHT_FOLGEN.search(hostname(u))
            and _regdom(u) not in ATS_DOMAINS | {_regdom(board_url)}]


def _name_belegt(firma, start, dom, holen):
    """Voller Firmenname auf der Seite oder deren Impressum derselben Domain; höchstens zwei Seiten (Q649)."""
    url = start
    for _ in range(2):
        try:
            seite = _hole(url, firma, holen)
        except FEHLER:
            return False
        ziel = getattr(seite, 'url', None) or url
        if _regdom(ziel) != dom:
            return False
        if _name_auf_seite(firma['name'], seite.text):
            return True
        url = next((u for u in _Links(seite.text, ziel).links
                    if IMPRESSUM.search(urlsplit(u).path) and _regdom(u) == dom and u != url), None)
        if not url:
            return False
    return False


def einstufen(firma, board, belegt, holen=http.hole, adapter=ADAPTER, info=None):
    """(Klasse, Grund, ohne_website): Klasse treffer | verworfen | sichtpruefung (Plan Abschnitt 3).

    info (optional) erhält bei Treffern ohne bekannte Website die belegte Website."""
    if belegt.get((board['ats'], board['ats_id']), firma['name']) != firma['name']:
        return 'verworfen', 'schon_vergeben', False
    website = firma.get('website') or ''
    host = hostname(website)  # _gleiche_firma vergleicht Hostnamen, keine Adressen
    bekannt = bool(host)
    try:
        seite = _hole(board['url'], firma, holen)
        links = _Links(seite.text, board['url']).links + _quelltext_adressen(seite.text)
    except FEHLER:
        links = []
    fremd = _firmenlinks(links, board['url'])
    impressum = [u for u in fremd if IMPRESSUM.search(urlsplit(u).path)]
    if bekannt and any(not _gleiche_firma(host, hostname(u)) for u in impressum):
        return 'verworfen', 'fremdes_impressum', False
    stellen_urls = []

    def beobachtet(ats_id):
        antwort = adapter[board['ats']](ats_id)
        stellen_urls.extend(s['url'] for s in antwort if isinstance(s, dict) and isinstance(s.get('url'), str))
        return antwort
    ergebnis = _probe({'ats_typ': board['ats'], 'ats_id': board['ats_id']}, {board['ats']: beobachtet})
    if ergebnis.get('status') != 'aktiv':
        return 'verworfen', 'probe_keine_de_stellen' if ergebnis.get('status') == 'keine_stellen_de' else 'probe_fehler', False
    belege = fremd + [u for u in stellen_urls if hostname(u)]
    if bekannt:
        return ('treffer', '', False) if any(_gleiche_firma(host, hostname(u)) for u in belege) else ('sichtpruefung', 'kein_beleg', False)
    domains = {_regdom(u) for u in belege} - ATS_DOMAINS - {_regdom(board['url'])}
    if len(domains) != 1:
        return 'sichtpruefung', 'keine_domain' if not domains else 'mehrere_domains', True
    dom = domains.pop()
    start = next(u for u in impressum + belege if _regdom(u) == dom)
    if not _name_belegt(firma, start, dom, holen):
        return 'sichtpruefung', 'name_nicht_belegt', True
    if info is not None:
        info['website'] = f'https://{hostname(start)}'
    return 'treffer', '', True


def _lade_firmen(db, korrektur_pfad, identitaeten, index, gruppen=('oeffentlich', 'privat')):
    pfad = os.fspath(korrektur_pfad)
    oeffentlich = wende_korrekturen_an(lade_unternehmen(os.path.join(os.path.dirname(pfad), 'companies.csv')), pfad)
    db_namen = db.oeffentliche_firmennamen()
    firmen = [dict(f, gruppe='oeffentlich') for f in oeffentlich if f['name'] in db_namen]
    firmen += [dict(f, gruppe='privat') for f in db.db_firmen() if f['name'] not in db_namen]
    # Erst filtern, dann nachschlagen: Wikidata nur für Namen mit Board eines unterstützten ATS (sonst > 60 Min., 08.12.)
    ohne = [f['name'] for f in firmen if f['gruppe'] in gruppen and not hostname(f.get('website'))
            and f.get('status_grund') != 'keine Website bekannt'  # Einrichtung fragte Wikidata schon (wie karriere_suche)
            and any(b['ats_id'] for b in index.get(schluessel(f['name']), []))]
    print(f'Mandantenliste: Website nachschlagen für {len(ohne)} Firmen', flush=True)
    identisch = identitaeten(ohne) if ohne else {}
    # Nur die Sperrhosts aus dem Suchstand (ohne Hash): der Teil-C-Hash soll hier nicht filtern (Plan 2.), die Sperren gelten aber.
    staende = db.suchstaende() or {}
    for f in firmen:
        f['_suchstand'] = {'gesperrte_hosts': (staende.get(f['name']) or {}).get('gesperrte_hosts', [])}
        if not hostname(f.get('website')) and identisch.get(f['name'], {}).get('website'):
            f['website'] = identisch[f['name']]['website']
    # Erster Halter gewinnt: schon belegte Boards (Datei und DB) dürfen kein zweites Mal vergeben werden.
    belegt = {(f['ats_typ'], _id(f['ats_typ'], f['ats_id'])): f['name']
              for f in oeffentlich + firmen if f.get('ats_typ') and f.get('ats_id')}
    return firmen, belegt, pfad, staende


def messen(firmen, diagnosen, index, belegt, korrekturen, holen, adapter, kalibrieren=True):
    """Zählt Abgleich und Gegenprobe; gibt (Einstufungen offener Firmen, Kalibrierung) zurück. Schreibt nichts.

    Je Ergebnis (Firma, Board, Klasse, Grund, ohne_website): bei Treffern ohne Website ist das letzte Element die belegte Website."""
    offene = [f for f in kandidaten(firmen, diagnosen) if f['name'] not in korrekturen]
    zaehler, ergebnisse = Counter(), []
    for f in offene:
        boards = index.get(schluessel(f['name']), [])
        zaehler[f['gruppe'], 'offen'] += 1
        zaehler[f['gruppe'], 'ohne_schluessel'] += schluessel(f['name']) is None
        zaehler[f['gruppe'], 'namenstreffer'] += bool(boards)
        zaehler[f['gruppe'], 'nur_anderes_ats'] += bool(boards) and not any(b['ats_id'] for b in boards)
        for b in (b for b in boards if b['ats_id']):
            info = {}
            klasse, grund, ohne = einstufen(f, b, belegt, holen, adapter, info)
            ergebnisse.append((f, b, klasse, grund, info.get('website', ohne)))
    # Ein Board für mehrere Firmen oder eine Firma mit mehreren Boards: nie raten (Plan 2).
    je_firma, je_board = Counter(), Counter()
    for f, b, klasse, *_ in ergebnisse:
        if klasse == 'treffer':
            je_firma[f['name']] += 1
            je_board[b['ats'], b['ats_id']] += 1
    ergebnisse = [(f, b, 'sichtpruefung', 'mehrdeutig', o) if k == 'treffer' and (je_firma[f['name']] > 1 or je_board[b['ats'], b['ats_id']] > 1)
                  else (f, b, k, g, o) for f, b, k, g, o in ergebnisse]
    # Kalibrierung an bekannter Wahrheit: aktive Firma, Name zeigt auf ein anderes Board = sicherer Namensvetter.
    proben = []
    for f in sorted(firmen if kalibrieren else [], key=lambda f: f['name']):
        if f.get('status') != 'aktiv' or f.get('ats_typ') not in UNTERSTUETZT or not f.get('ats_id'):
            continue
        eigen = (f['ats_typ'], _id(f['ats_typ'], f['ats_id']))
        boards = [b for b in index.get(schluessel(f['name']), []) if b['ats_id']]
        fremd = [b for b in boards if (b['ats'], b['ats_id']) != eigen]
        zaehler['kal', 'aktive'] += 1
        zaehler['kal', 'namenstreffer'] += bool(boards)
        zaehler['kal', 'fremdes_board'] += bool(fremd)
        proben += [(f, b) for b in fremd[:1]]
    for f, b in proben[:KALIBRIERUNG]:
        # Ohne Halter-Prüfung: gemessen wird die Gegenprobe selbst, nicht der Halter-Konflikt.
        klasse, grund, _ = einstufen(f, b, {}, holen, adapter)
        zaehler['kal', 'gegenprobe_' + klasse] += 1
    return ergebnisse, zaehler


def bericht(ergebnisse, zaehler, zeilen, unterstuetzt, modus='messen', gruppen=('oeffentlich', 'privat')):
    z = lambda *k: zaehler[k]
    out = [f'Mandantenliste (Modus {modus}{", nichts geschrieben" if modus == "messen" else ""}): {zeilen} Zeilen, davon {unterstuetzt} bei unterstützten ATS']
    for gruppe in gruppen:
        out.append(f'{gruppe}: offene Firmen {z(gruppe, "offen")}, ohne Abgleichschlüssel {z(gruppe, "ohne_schluessel")}, '
                   f'Namenstreffer {z(gruppe, "namenstreffer")}, davon nur anderes ATS {z(gruppe, "nur_anderes_ats")}')
        zeilen_g = [e for e in ergebnisse if e[0]['gruppe'] == gruppe]
        for ats in UNTERSTUETZT:
            r = [e for e in zeilen_g if e[1]['ats'] == ats]
            if not r:
                continue
            c = Counter(k if not g else f'{k}:{g}' for _, _, k, g, _ in r)
            beleg = c['treffer'] + sum(v for k, v in c.items() if k.startswith('sichtpruefung'))
            anteil = f'{100 * c["treffer"] // beleg} %' if beleg else 'n/a'
            out.append(f'  {ats}: Kandidaten {len(r)}, ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items()))
                       + f'; Treffer-Anteil unter den nicht Verworfenen {anteil}')
        ow = Counter(k for _, _, k, _, o in zeilen_g if o)
        out.append(f'  ohne bekannte Website (Impressum-Gegenprobe): Treffer {ow["treffer"]}, Sichtprüfung {ow["sichtpruefung"]}, verworfen {ow["verworfen"]}')
    if modus == 'messen':
        out.append(f'Kalibrierung: aktive Firmen mit Board {z("kal", "aktive")}, Namenstreffer {z("kal", "namenstreffer")}, '
                   f'davon auf fremdes Board (Fehltreffer) {z("kal", "fremdes_board")}; Gegenprobe an '
                   f'{sum(z("kal", "gegenprobe_" + k) for k in ("treffer", "verworfen", "sichtpruefung"))} davon: '
                   f'fälschlich Treffer {z("kal", "gegenprobe_treffer")}, verworfen {z("kal", "gegenprobe_verworfen")}, '
                   f'Sichtprüfung {z("kal", "gegenprobe_sichtpruefung")}')
    for f, b, k, g, _ in ergebnisse:
        if f['gruppe'] == 'oeffentlich' and k != 'verworfen':
            out.append(f'- {f["name"]} -> {b["url"]} ({k}{": " + g if g else ""})')
    return '\n'.join(out)


def schreiben(modus, ergebnisse, staende, pfad, db, heute):
    """Treffer der Gruppe des Modus über karriere_suche.uebernehmen schreiben; gibt die Zahl geschriebener Firmen zurück."""
    funde = []
    for f, b, klasse, _, website in ergebnisse:
        if klasse != 'treffer' or f['gruppe'] != modus:
            continue
        # Privat nur die Adresse (die Einrichtung erkennt das Board selbst); öffentlich zusätzlich ats_typ/ats_id (Recruitee-Links erkennt erkenne_portal nicht).
        felder = {'careers_url': b['url']} if modus == 'privat' else {'careers_url': b['url'], 'ats_typ': b['ats'], 'ats_id': b['ats_id']}
        if isinstance(website, str) and website:
            felder['website'] = website
        funde.append(dict(name=f['name'], felder=felder, gesperrt=sorted(sperrhosts(f)), suchstand=staende.get(f['name']) or {},
                          quelle=f'ATS-Mandantenliste storesignalhq/ats-job-boards (CC BY 4.0), abgerufen {heute.isoformat()}; Beleg: {b["url"]}'))
    uebernehmen(modus, funde, pfad, db)
    return len(funde)


def main(modus, pfad_liste, db=datenbank, korrektur_pfad='data/firmen_korrekturen.csv', holen=http.hole,
         identitaeten=websites_zu_namen, adapter=ADAPTER, heute=None):
    if modus not in ('messen', 'oeffentlich', 'privat'):
        raise ValueError('Modus muss messen, oeffentlich oder privat sein')
    gruppen = ('oeffentlich', 'privat') if modus == 'messen' else (modus,)
    adapter = {k: adapter[k] for k in UNTERSTUETZT}
    try:
        index, zeilen, unterstuetzt = lade_liste(pfad_liste)
        firmen, belegt, pfad, staende = _lade_firmen(db, korrektur_pfad, identitaeten, index, gruppen)
        print('Mandantenliste: Gegenprobe beginnt', flush=True)  # sofort sichtbar: zeigt bei Zeitgrenze die Phase
        ergebnisse, zaehler = messen([f for f in firmen if f['gruppe'] in gruppen] if modus != 'messen' else firmen,
                                     db.firmen_diagnosen(), index, belegt, _quellenkorrekturen(pfad), holen, adapter, modus == 'messen')
        geschrieben = None if modus == 'messen' else schreiben(modus, ergebnisse, staende, pfad, db, heute or date.today())
    except Exception:  # alles abfangen: ein Traceback im öffentlichen Actions-Protokoll könnte private Namen enthalten
        print('Mandantenliste: Messung fehlgeschlagen' if modus == 'messen' else 'Mandantenliste: Lauf fehlgeschlagen')
        return 1
    print(bericht(ergebnisse, zaehler, zeilen, unterstuetzt, modus, gruppen))
    if geschrieben is not None:
        print(f'Geschrieben: {geschrieben} Firmen')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(*sys.argv[1:3]))
