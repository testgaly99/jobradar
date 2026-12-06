"""Regionsauszug aus einem GTFS-Fahrplan (DELFI/gtfs.de) und gecachter Download.

Nur Standardbibliothek. Die CSV-Dateien werden aus dem ZIP gestreamt, im
Speicher bleibt nur, was im Radius liegt und am gewünschten Tag fährt.

Bekannte Vereinfachungen (bewusst): Umstiege gelten als Luftlinie <= 400 m, die
Fußzeit ist Luftlinie x 1,3 bei 4,5 km/h; transfers.txt wird nicht gelesen.
"""
import csv
import io
import math
import time
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from scraper.http import USER_AGENT

MAX_ALTER_TAGE = 30
MAX_DOWNLOAD_BYTES = 2 * 1024 ** 3
MAX_ZEILE_ZEICHEN = 1024 * 1024
UMSTIEG_M = 400  # Umsteige-Fußweg zwischen Haltestellen: höchstens 400 m Luftlinie
UMWEG = 1.3  # Fußweg = Luftlinie x 1,3
FUSS_M_S = 4.5 / 3.6  # 4,5 km/h


@dataclass
class Fahrplan:
    haltestellen: dict  # stop_id -> (name, lat, lon)
    fahrten: list  # je Fahrt: [(stop_id, ankunft_s, abfahrt_s), ...]
    umstiege: dict  # stop_id -> [(stop_id, sekunden zu Fuß), ...]


def luftlinie_m(a: tuple, b: tuple) -> float:
    """Haversine-Abstand in Metern zwischen (lat, lon)-Paaren."""
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


SPERRE_TAGE = 7  # nach einem Fehlversuch frühestens nach 7 Tagen erneut laden


def lade_fahrplan(ziel: Path, url: str, jetzt: date, opener=urllib.request.urlopen, *, uhr=time.monotonic) -> Path | None:
    """Lädt den Fahrplan nur, wenn die Datei fehlt oder älter als 30 Tage ist.

    Bei Fehler (auch bei einer Antwort, die kein ZIP ist) bleibt die alte Datei erhalten
    und wird zurückgegeben, sonst None. Ein Fehlversuch wird in einer Merker-Datei
    (`<ziel>.fehlversuch`, ISO-Datum) festgehalten; vor Ablauf von 7 Tagen wird nicht
    erneut geladen, damit nicht jede Nacht der große Download wiederholt wird.
    """
    vorhanden = ziel.exists()
    if vorhanden and (jetzt - date.fromtimestamp(ziel.stat().st_mtime)).days <= MAX_ALTER_TAGE:
        return ziel
    alt = ziel if vorhanden else None
    merker = ziel.with_name(ziel.name + ".fehlversuch")
    try:
        if (jetzt - date.fromisoformat(merker.read_text().strip())).days < SPERRE_TAGE:
            return alt
    except (OSError, ValueError):
        pass
    tmp = ziel.with_name(ziel.name + ".tmp")
    try:
        ziel.parent.mkdir(parents=True, exist_ok=True)  # erster Lauf: daten/gtfs/ fehlt noch
        ende = uhr() + 300
        anfrage = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with opener(anfrage, timeout=300) as antwort, open(tmp, "wb") as f:
            laenge = getattr(antwort, 'headers', {}).get('Content-Length')
            if laenge is not None and (not laenge.isdecimal() or int(laenge) > MAX_DOWNLOAD_BYTES):
                raise ValueError('Fahrplan-Download zu groß')
            gelesen = 0
            while block := antwort.read(min(1 << 20, MAX_DOWNLOAD_BYTES - gelesen + 1)):
                if uhr() >= ende:
                    raise TimeoutError('Zeitlimit beim Fahrplan-Download')
                gelesen += len(block)
                if gelesen > MAX_DOWNLOAD_BYTES:
                    raise ValueError('Fahrplan-Download zu groß')
                f.write(block)
        if not zipfile.is_zipfile(tmp):
            raise ValueError("Antwort ist kein ZIP")
        tmp.replace(ziel)
        merker.unlink(missing_ok=True)
        return ziel
    except Exception:
        tmp.unlink(missing_ok=True)
        try:
            merker.write_text(jetzt.isoformat())
        except OSError:
            pass
        return alt


def _zeilen(z: zipfile.ZipFile, name: str, pruefe_budget=lambda: None):
    try:
        roh = z.open(name)
    except KeyError:
        return
    with io.TextIOWrapper(roh, encoding="utf-8-sig", newline="") as t:
        def zeilen():
            nr = 0
            while True:
                if nr % 1024 == 0:
                    pruefe_budget()
                zeile = t.readline(MAX_ZEILE_ZEICHEN + 1)
                if len(zeile) > MAX_ZEILE_ZEICHEN:
                    raise ValueError('GTFS-Zeile zu groß')
                if not zeile:
                    break
                yield zeile
                nr += 1
        yield from csv.DictReader(zeilen())


def _sekunden(zeit: str) -> int:
    h, m, s = zeit.strip().split(":")  # GTFS erlaubt Stunden >= 24
    return int(h) * 3600 + int(m) * 60 + int(s)


def _aktive_dienste(z: zipfile.ZipFile, tag: date) -> set:
    wochentag = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][tag.weekday()]
    iso = tag.strftime("%Y%m%d")
    aktiv = {r["service_id"] for r in _zeilen(z, "calendar.txt")
             if r[wochentag] == "1" and r["start_date"] <= iso <= r["end_date"]}
    for r in _zeilen(z, "calendar_dates.txt"):
        if r["date"] == iso:
            (aktiv.add if r["exception_type"] == "1" else aktiv.discard)(r["service_id"])
    return aktiv


def region_auszug(zip_pfad: Path, mitte: tuple[float, float], radius_km: float, tag: date) -> Fahrplan:
    """Haltestellen im Radius und die Fahrten, die am `tag` verkehren (nur Halte im Radius)."""
    with zipfile.ZipFile(zip_pfad) as z:
        halte = {}
        for r in _zeilen(z, "stops.txt"):
            if not r["stop_lat"].strip() or not r["stop_lon"].strip():
                continue  # Eingangsknoten u. ä. ohne Koordinaten überspringen
            pos = (float(r["stop_lat"]), float(r["stop_lon"]))
            if luftlinie_m(mitte, pos) <= radius_km * 1000:
                halte[r["stop_id"]] = (r["stop_name"], *pos)
        dienste = _aktive_dienste(z, tag)
        trips = {r["trip_id"] for r in _zeilen(z, "trips.txt") if r["service_id"] in dienste}
        je_fahrt: dict = {}
        for r in _zeilen(z, "stop_times.txt"):
            if r["trip_id"] in trips and r["stop_id"] in halte:
                an, ab = r["arrival_time"].strip(), r["departure_time"].strip()
                if not (an or ab):
                    continue  # Zwischenhalt ohne Zeit: weglassen (keine Interpolation)
                je_fahrt.setdefault(r["trip_id"], []).append((
                    int(r["stop_sequence"]), r["stop_id"], _sekunden(an or ab), _sekunden(ab or an)))
    fahrten = [[(s, an, ab) for _, s, an, ab in sorted(halte_)] for halte_ in je_fahrt.values()]
    fahrten = [f for f in fahrten if len(f) > 1]
    bedient = {s for f in fahrten for s, _, _ in f}
    halte = {k: v for k, v in halte.items() if k in bedient}
    return Fahrplan(halte, fahrten, _umstiege(halte))


def _umstiege(halte: dict) -> dict:
    """Fußwege zwischen Haltestellen <= 400 m Luftlinie; Nachbarsuche über ein Gitter."""
    if not halte:
        return {}
    lat0 = next(iter(halte.values()))[1]
    zelle_lat = 450 / 111320  # etwas größer als 400 m, damit der Breitenkreis-Fehler nichts verpasst
    zelle_lon = 450 / (111320 * max(math.cos(math.radians(lat0)), 0.01))
    gitter: dict = {}
    for sid, (_, lat, lon) in halte.items():
        gitter.setdefault((int(lat // zelle_lat), int(lon // zelle_lon)), []).append(sid)
    umstiege: dict = {}
    for (zy, zx), ids in gitter.items():
        for a in ids:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    for b in gitter.get((zy + dy, zx + dx), ()):
                        if a < b:  # jedes Paar nur einmal rechnen
                            d = luftlinie_m(halte[a][1:], halte[b][1:])
                            if d <= UMSTIEG_M:
                                sek = round(d * UMWEG / FUSS_M_S)
                                umstiege.setdefault(a, []).append((b, sek))
                                umstiege.setdefault(b, []).append((a, sek))
    return umstiege
