"""Privater Pendellauf: nur Geschäftsadressen extern, Protokoll ausschließlich Zahlen."""
from collections import defaultdict
from datetime import date, datetime, timedelta
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
from statistics import median
import sys
import tempfile
import time
import zipfile
from zoneinfo import ZoneInfo

import requests

from scraper import db as datenbank, gtfs_region as g, http, raptor, standorte as s
from scraper.filter import deutsche_staedte
from scraper.gemeinden import lade_grenzen

FAHRPLAN_URL = 'https://download.gtfs.de/germany/nv_free/latest.zip'
GRENZEN_URL = 'https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/vg250_01-01.utm32s.gpkg.ebenen.zip'
ORT_VERSION = 'vg250-1'  # hochzählen, wenn sich die Ortszuordnung ändert: erzwingt den Neuimport
SUCHBUDGET_S = 20 * 60
LAUFBUDGET_S = 30 * 60
MAX_STARTS = 5
_STANDORTFELDER = ('id', 'firma', 'stadt', 'adresse', 'lat', 'lon', 'quelle', 'quelle_url', 'gefunden_am')
_STARTFELDER = ('owner_id', 'haltestelle_id', 'haltestelle_name', 'lat', 'lon', 'fussweg_min')


class _Abruf(s.Abruf):
    def __init__(self):
        super().__init__(cache=os.environ.get('NOMINATIM_CACHE'))
        self.fehler = 0

    def __call__(self, url):
        try:
            return super().__call__(url)
        except (requests.RequestException, http.RobotsNichtErreichbar, OSError, ValueError):
            self.fehler += 1
            raise


def _hash(wert):
    return hashlib.sha256(json.dumps(wert, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _stopps(z, pruefe_budget=lambda: None):
    rows = []
    for r in g._zeilen(z, 'stops.txt', pruefe_budget):
        punkt = s._koordinaten(r.get('stop_lat'), r.get('stop_lon'))
        # Nur echte Haltepunkte; Bahnhöfe (1), Eingänge (2) usw. haben keine Fahrten und würden Fußwege verfälschen.
        if r.get('location_type') in (None, '', '0') and punkt and r.get('stop_id') and r.get('stop_name'):
            name = r['stop_name'].strip()
            rows.append({'id': r['stop_id'], 'name': name,
                         'ort': name.split(',', 1)[0].strip() if ',' in name else None,
                         'lat': punkt[0], 'lon': punkt[1]})
    return rows


def _grenzen_aus_zip(zip_pfad):
    if zip_pfad is None:
        return None
    try:
        with zipfile.ZipFile(zip_pfad) as z, tempfile.TemporaryDirectory() as tmp:
            name = next(n for n in z.namelist() if n.lower().endswith('.gpkg'))
            ziel = Path(tmp) / 'vg250.gpkg'
            with z.open(name) as quelle, open(ziel, 'wb') as datei:
                shutil.copyfileobj(quelle, datei)
            return lade_grenzen(ziel)
    except Exception as fehler:
        print(f'Pendelzeit: Gemeindegrenzen nicht lesbar ({type(fehler).__name__}); Haltestellen ohne neuen Ort.')
        return None


def _zip_kennung(z):
    return _hash(sorted((v.filename, v.CRC, v.file_size) for v in z.infolist()))


def _grenzen_kennung(zip_pfad):
    if zip_pfad is None:
        return 'ohne'
    try:
        with zipfile.ZipFile(zip_pfad) as z:
            return _zip_kennung(z)
    except Exception:  # fehlt oder kein ZIP
        return 'ohne'


def _mit_ort(stops, grenzen):
    """Ergänzt `ort` nur, wo der Fahrplan keinen Komma-Ort liefert; Rückgabe: Zahl gesetzter Orte."""
    gesetzt = 0
    if grenzen:
        for stop in stops:
            if stop['ort'] is None and (ort := grenzen.ort(stop['lat'], stop['lon'])):
                stop['ort'] = ort
                gesetzt += 1
    return gesetzt


def zusammenfassen(stops, behalten):
    # Gleiche Regel wie Migration 051: je (name, ort, Zelle) bleibt eine Haltestelle; benutzte (behalten) immer.
    gruppen = defaultdict(list)
    for z in stops:
        gruppen[(z['name'], z['ort'] or '', math.floor(z['lat'] * 100), math.floor(z['lon'] * 100))].append(z)
    result = []
    for gruppe in gruppen.values():
        benutzt = [z for z in gruppe if z['id'] in behalten]
        result += benutzt or [min(gruppe, key=lambda z: z['id'])]
    return result


def aktualisiere_haltestellen(db, fahrplan_zip):
    with zipfile.ZipFile(fahrplan_zip) as z:
        rows = _stopps(z)
    if not rows:
        raise ValueError('Fahrplan ohne Haltestellen')
    db.schreibe_haltestellen(zusammenfassen(rows, db.pendel_start_ids()))
    return len(rows)


def _staedte(job):
    return list(dict.fromkeys(job.get('staedte') or deutsche_staedte(job.get('ort') or '')))


def _zentren(stops, staedte):
    gruppen = defaultdict(list)
    gesucht = {s._stadt(stadt): stadt for stadt in staedte}
    for stop in stops:
        worte = stop['name'].replace(',', ' ').split()
        for n in range(1, min(5, len(worte)) + 1):
            key = s._stadt(' '.join(worte[:n]))
            if key in gesucht:
                gruppen[key].append((stop['lat'], stop['lon']))
    result = {}
    for key, punkte in gruppen.items():
        mitte = (median(p[0] for p in punkte), median(p[1] for p in punkte))
        # Gleichnamige weit entfernte Städte werden nicht zu einem erfundenen Mittelpunkt.
        if all(g.luftlinie_m(mitte, p) <= 40000 for p in punkte):
            result[key] = mitte
    return result


def _gruppen(stops, starts):
    gruppen = []
    for start in starts:
        p = (start['lat'], start['lon'])
        gruppe = next((gruppe for gruppe in gruppen
                       if all(g.luftlinie_m(p, q) <= 40000 for q in gruppe['punkte'])), None)
        if gruppe is None:
            gruppe = {'punkte': [], 'owners': [], 'halte': set(), 'starts': set()}
            gruppen.append(gruppe)
        gruppe['punkte'].append(p)
        gruppe['owners'].append(start['owner_id'])
        gruppe['starts'].add(start['haltestelle_id'])
        gruppe['halte'].update(z['id'] for z in stops if g.luftlinie_m(p, (z['lat'], z['lon'])) <= 80000)
    return gruppen


def _fahrten(z, gruppen, stops, dienste, pruefe_budget=lambda: None):
    erlaubt = set().union(*(gruppe['halte'] for gruppe in gruppen)) if gruppen else set()
    if not erlaubt:
        return []
    trips = {r['trip_id'] for r in g._zeilen(z, 'trips.txt', pruefe_budget) if r['service_id'] in dienste}
    fahrten = defaultdict(list)
    for r in g._zeilen(z, 'stop_times.txt', pruefe_budget):
        if r['trip_id'] in trips and r['stop_id'] in erlaubt:
            an, ab = r['arrival_time'].strip(), r['departure_time'].strip()
            if an or ab:
                fahrten[r['trip_id']].append((int(r['stop_sequence']), r['stop_id'], g._sekunden(an or ab), g._sekunden(ab or an)))
    return [[(h, an, ab) for _, h, an, ab in sorted(f)] for f in fahrten.values() if len(f) > 1]


def _auszug(gruppe, fahrten, stops):
    fs = [[halt for halt in f if halt[0] in gruppe['halte']] for f in fahrten]
    fs = [f for f in fs if len(f) > 1]
    bedient = {h for f in fs for h, _, _ in f} | gruppe['starts']  # unbediente Starthalte brauchen trotzdem Fußwege
    halte = {z['id']: (z['name'], z['lat'], z['lon']) for z in stops if z['id'] in bedient}
    return g.Fahrplan(halte, fs, g._umstiege(halte))


def _job_fuer_suche(job):
    arbeitsorte = [a for a in job.get('arbeitsorte', []) if isinstance(a, dict)
                  and (not a.get('addressCountry') or str(a['addressCountry']).casefold() in {'de', 'deutschland', 'germany'})]
    return {**job, 'jobLocation': [{'address': a} for a in arbeitsorte]}


def _passende_bueros(job, stadt, bueros):
    rows = sorted((z for z in bueros if z['firma'] == job['unternehmen'] and s._stadt(z['stadt']) == s._stadt(stadt)),
                  key=lambda z: (z['quelle'] != 'hand', z['adresse'], z['id']))
    hand = [z for z in rows if z['quelle'] == 'hand']
    if hand:
        return [(hand[0], len(hand) > 1)]
    adressen = [a['streetAddress'] for a in job.get('arbeitsorte', []) if isinstance(a, dict)
                and s._stadt(a.get('addressLocality')) == s._stadt(stadt) and isinstance(a.get('streetAddress'), str)]
    if adr := s._textadresse(job.get('ort'), stadt):
        adressen.append(adr)
    exakt = [z for z in rows if any(s._normal(a) == s._normal(z['adresse'].split(',')[0]) for a in adressen)]
    return [(z, False) for z in exakt] if exakt else ([(rows[0], True)] if rows else [])


def _standorte_finden(db, daten, zentren, starts, heute, finde, abruf, uhr, pruefe_budget):
    ende = uhr() + SUCHBUDGET_S
    offen, verschoben = set(), 0
    firmen = {z['name']: z for z in daten['firmen']}
    kandidaten = {}
    sichtbar = {(z['owner_id'], z['unternehmen']) for z in daten['sichtbarkeit']}
    for job in daten['jobs']:
        if job.get('remote') or firmen.get(job['unternehmen'], {}).get('fuer_alle') is not True:
            continue
        for stadt in _staedte(job):
            mitte = zentren.get(s._stadt(stadt))
            if mitte and any(g.luftlinie_m(mitte, (start['lat'], start['lon'])) <= 80000 for start in starts
                            if firmen.get(job['unternehmen'], {}).get('fuer_alle') is True or (start['owner_id'], job['unternehmen']) in sichtbar):
                kandidaten.setdefault((job['unternehmen'], s._stadt(stadt)), (stadt, job, mitte))
    for z in list(daten['standorte']):
        pruefe_budget()
        if z['quelle'] != 'hand' or s._koordinaten(z.get('lat'), z.get('lon')):
            continue
        pair = (z['firma'], s._stadt(z['stadt']))
        if pair not in kandidaten:
            continue
        if uhr() >= ende:
            offen.add(pair)
            verschoben += 1
            continue
        fehler = getattr(abruf, 'fehler', 0)
        try:
            ort = s._geocode(z['adresse'], z['stadt'], 'hand', z.get('quelle_url') or '', abruf)
        except (requests.RequestException, http.VerbotenDurchRobots, http.RobotsNichtErreichbar, OSError, ValueError):
            ort = None
        if ort:
            neu = db.verorte_hand_standort(z, ort.lat, ort.lon, heute.isoformat())
            if neu:
                daten['standorte'][daten['standorte'].index(z)] = neu
            else:
                offen.add(pair)
        elif getattr(abruf, 'fehler', 0) > fehler:
            offen.add(pair)
    class Sicht:
        def standort_kandidaten(self):
            return [{'firma': firma, 'stadt': v[0], 'lat': v[2][0], 'lon': v[2][1]} for (firma, _), v in kandidaten.items()]
        def standorte(self):
            return daten['standorte']
        def standort_suchen(self):
            return daten['suchen']
    for firma, stadt in s.faellige_suchen(Sicht(), [(s0['lat'], s0['lon']) for s0 in starts], heute):
        pruefe_budget()
        pair = (firma, s._stadt(stadt))
        if uhr() >= ende:
            offen.add(pair)
            verschoben += 1
            continue
        fehler = getattr(abruf, 'fehler', 0)
        try:
            ort = finde(firma, stadt, _job_fuer_suche(kandidaten[pair][1]), firmen.get(firma, {}).get('careers_url') or '', abruf)
        except Exception:
            offen.add(pair)
            continue
        if ort:
            daten['standorte'].append(db.speichere_pendel_standort({'firma': firma, 'stadt': stadt,
                'adresse': ort.adresse, 'lat': ort.lat, 'lon': ort.lon, 'quelle': ort.quelle,
                'quelle_url': ort.quelle_url, 'gefunden_am': heute.isoformat()}))
        elif getattr(abruf, 'fehler', 0) > fehler:
            offen.add(pair)
            continue
        db.speichere_pendel_suche(firma, stadt, 'gefunden' if ort else 'nicht_gefunden', heute.isoformat())
    return offen, verschoben


def rechne_alle(db, fahrplan_zip, heute, *, grenzen_zip=None, finde=s.finde_buero, abruf=None, uhr=time.monotonic, _daten=None):
    zahlen = {'regionen': 0, 'nutzer': 0, 'gerechnet': 0, 'unbekannt': 0, 'verschoben': 0}
    ende = uhr() + LAUFBUDGET_S
    def pruefe_budget():
        if uhr() >= ende:
            raise _BudgetErreicht()
    try:
        return _rechne_alle(db, fahrplan_zip, heute, finde, abruf, uhr, _daten, zahlen, pruefe_budget, grenzen_zip)
    except _BudgetErreicht:
        zahlen['zeitlimit'] = 1
        zahlen['verschoben'] += 1
        return zahlen


class _BudgetErreicht(TimeoutError):
    pass


def _rechne_alle(db, fahrplan_zip, heute, finde, abruf, uhr, _daten, zahlen, pruefe_budget, grenzen_zip=None):
    daten = db.pendel_daten() if _daten is None else _daten
    if daten is None:
        return zahlen
    starts = [z for z in daten['starts'] if s._koordinaten(z.get('lat'), z.get('lon')) and type(z.get('fussweg_min')) is int and 0 <= z['fussweg_min'] <= 60]
    admins = {a['user_id'] for a in db.admin_ids()}
    eigene = sorted((z for z in starts if z['owner_id'] in admins), key=lambda z: z['owner_id'])
    andere = sorted((z for z in starts if z['owner_id'] not in admins), key=lambda z: z['owner_id'])
    offset = heute.toordinal() % len(andere) if andere else 0
    starts = (eigene + andere[offset:] + andere[:offset])[:MAX_STARTS]
    owners = {z['owner_id'] for z in starts}
    aktiv = {z['name'] for z in daten['firmen'] if z.get('aktiv') is True}
    sichtbare_firmen = {z['name'] for z in daten['firmen'] if z.get('fuer_alle') is True} | {
        z['unternehmen'] for z in daten['sichtbarkeit'] if z['owner_id'] in owners}
    daten['jobs'] = [z for z in daten['jobs'] if z['unternehmen'] in aktiv and z['unternehmen'] in sichtbare_firmen]
    tag = heute + timedelta(days=(1 - heute.weekday()) % 7)
    pfad = Path(fahrplan_zip)
    with zipfile.ZipFile(pfad) as z:
        feed = _zip_kennung(z)
        stops = _stopps(z, pruefe_budget)
        if not stops:
            raise ValueError('Leerer Fahrplan')
        merker = pfad.with_suffix(pfad.suffix + '.katalog')
        marke = f'{feed}|{ORT_VERSION}|{_grenzen_kennung(grenzen_zip)}'
        if not merker.exists() or merker.read_text(encoding='ascii') != marke or not db.pendel_haltestellen_da():
            beginn = time.monotonic()
            zahlen['orte_gesetzt'] = _mit_ort(stops, _grenzen_aus_zip(grenzen_zip))
            zahlen['ort_s'] = round(time.monotonic() - beginn)
            db.schreibe_haltestellen(zusammenfassen(stops, db.pendel_start_ids()))
            merker.write_text(marke, encoding='ascii')
        gruppen = _gruppen(stops, starts)
        dienste = g._aktive_dienste(z, tag)
        if starts and not dienste:
            zahlen['fahrplan_ungueltig'] = 1
            return zahlen
        fahrten = _fahrten(z, gruppen, stops, dienste, pruefe_budget)
    zahlen['regionen'], zahlen['nutzer'] = len(gruppen), len(starts)
    zentren = _zentren(stops, [stadt for j in daten['jobs'] for stadt in _staedte(j)])
    client = abruf or _Abruf()
    offen, zahlen['verschoben'] = _standorte_finden(db, daten, zentren, starts, heute, finde, client, uhr, pruefe_budget)
    zahlen['suchfehler'] = max(0, len(offen) - zahlen['verschoben'])
    firmen = {z['name']: z for z in daten['firmen']}
    sichtbar = {(z['owner_id'], z['unternehmen']) for z in daten['sichtbarkeit']}
    alt = {(z['owner_id'], z['job_id']): z for z in daten['zeiten']}
    jobs = {z['id']: z for z in daten['jobs']}
    for gruppe in gruppen:
        pruefe_budget()
        fp = _auszug(gruppe, fahrten, stops)
        for start in (s0 for s0 in starts if s0['owner_id'] in gruppe['owners']):
            pruefe_budget()
            owner, updates, rechnungen, anstehend = start['owner_id'], [], {}, []
            erlaubt = [j for j in daten['jobs'] if not j.get('remote') and
                       (firmen.get(j['unternehmen'], {}).get('fuer_alle') is True or (owner, j['unternehmen']) in sichtbar)]
            ids = {j['id'] for j in erlaubt}
            weg = [z['job_id'] for z in daten['zeiten'] if z['owner_id'] == owner and z['job_id'] not in ids]
            if weg:
                db.loesche_pendelzeiten(owner, weg)
            for job in erlaubt:
                pruefe_budget()
                bueros = [z for z in daten['standorte'] if z['firma'] == job['unternehmen']]
                signatur = _hash({'start': start, 'job': {k: job.get(k) for k in ('id', 'staedte', 'ort', 'arbeitsorte')},
                                  'buero': sorted(bueros, key=lambda z: z['id']), 'feed': feed, 'tag': tag.isoformat()})
                if alt.get((owner, job['id']), {}).get('eingaben_hash') == signatur:
                    continue
                vertagt, treffer = False, []
                for stadt in _staedte(job):
                    if (job['unternehmen'], s._stadt(stadt)) in offen:
                        vertagt = True
                    for buero, ungefaehr in _passende_bueros(job, stadt, bueros):
                        punkt = s._koordinaten(buero.get('lat'), buero.get('lon'))
                        if not punkt or g.luftlinie_m(punkt, (start['lat'], start['lon'])) > 80000:
                            continue
                        if buero['id'] not in rechnungen:
                            ziel = {sid: math.ceil(g.luftlinie_m(punkt, stop[1:]) * g.UMWEG / g.FUSS_M_S) for sid, stop in fp.haltestellen.items()}
                            rechnungen[buero['id']] = {sid: sek for sid, sek in ziel.items() if sek <= 15 * 60}
                        treffer.append((stadt, buero['id'], ungefaehr))
                anstehend.append((job, signatur, vertagt, treffer))
            # Ein RAPTOR-Lauf je Start für alle benötigten Büros (die Abfahrtsschleife hängt nicht vom Ziel ab).
            ziele = {bid: ziel for bid, ziel in rechnungen.items() if ziel}
            rechnungen = {**dict.fromkeys(rechnungen), **(raptor.pendel_minuten_alle(
                fp, start['haltestelle_id'], ziele, ab_s=6 * 3600 + start['fussweg_min'] * 60,
                pruefe_budget=pruefe_budget) if ziele else {})}
            for job, signatur, vertagt, treffer in anstehend:
                werte = []
                for stadt, bid, ungefaehr in treffer:
                    wert = rechnungen[bid]
                    if wert and wert[0] + start['fussweg_min'] <= 180:
                        werte.append((wert[0] + start['fussweg_min'], wert[1], stadt, bid, ungefaehr))
                if vertagt:
                    continue  # Keine bekannten Werte durch einen vorübergehenden Abruffehler ersetzen.
                best = min(werte) if werte else None
                updates.append({'job_id': job['id'], 'minuten': best[0] if best else None, 'umstiege': best[1] if best else None,
                    'stadt': best[2] if best else None, 'standort_id': best[3] if best else None, 'ungefaehr': best[4] if best else False,
                    'berechnet_am': heute.isoformat(), 'eingaben_hash': signatur})
            for i in range(0, len(updates), 20000):
                teil = updates[i:i + 20000]
                firmen_teil = {jobs[row['job_id']]['unternehmen'] for row in teil}
                snapshot = [{k: b.get(k) for k in _STANDORTFELDER} for b in daten['standorte'] if b['firma'] in firmen_teil]
                if db.speichere_pendelzeiten(owner, {k: start[k] for k in _STARTFELDER}, snapshot, teil):
                    zahlen['gerechnet'] += len(teil)
                    zahlen['unbekannt'] += sum(z['minuten'] is None for z in teil)
                else:
                    zahlen['verschoben'] += len(teil)
    return zahlen


def main(db=datenbank, heute=None, laden=g.lade_fahrplan, pfad=Path('.pruefung/pendeln/gtfs.zip'),
         grenzen=Path('.pruefung/pendeln/vg250.zip')):
    try:
        heute = heute or datetime.now(ZoneInfo('Europe/Berlin')).date()
        daten = db.pendel_daten()
        if daten is None:
            print('Pendelzeit: Migration 036 fehlt; Lauf übersprungen.')
            return 0
        feed = laden(pfad, FAHRPLAN_URL, heute)
        if feed is None:
            print('Pendelzeit: Fahrplan fehlt; gespeicherte Zeiten bleiben erhalten.')
            return 1
        zahlen = rechne_alle(db, feed, heute, grenzen_zip=laden(grenzen, GRENZEN_URL, heute), _daten=daten)
        if zahlen.get('fahrplan_ungueltig'):
            print('Pendelzeit: Fahrplan deckt Dienstag nicht ab; gespeicherte Zeiten bleiben erhalten.')
        print('Pendelzeit: ' + json.dumps(zahlen, sort_keys=True))
        return 0
    except Exception:
        print('Pendelzeit: Lauf fehlgeschlagen; gespeicherte Zeiten bleiben erhalten.')
        return 1


if __name__ == '__main__':
    sys.exit(main())
