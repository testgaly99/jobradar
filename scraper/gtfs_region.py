"""Regionsauszug aus einem GTFS-Fahrplan (DELFI/gtfs.de) und gecachter Download.

Nur Standardbibliothek. Die CSV-Dateien werden aus dem ZIP gestreamt, im
Speicher bleibt nur, was im Radius liegt und am gewünschten Tag fährt.
"""
import csv
import io
import math
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from scraper.http import USER_AGENT

MAX_ALTER_TAGE = 30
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


def lade_fahrplan(ziel: Path, url: str, jetzt: date, opener=urllib.request.urlopen) -> Path | None:
    """Lädt den Fahrplan nur, wenn die Datei fehlt oder älter als 30 Tage ist.

    Bei Fehler bleibt die alte Datei erhalten und wird zurückgegeben, sonst None.
    """
    vorhanden = ziel.exists()
    if vorhanden and (jetzt - date.fromtimestamp(ziel.stat().st_mtime)).days <= MAX_ALTER_TAGE:
        return ziel
    tmp = ziel.with_name(ziel.name + ".tmp")
    try:
        anfrage = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with opener(anfrage, timeout=300) as antwort, open(tmp, "wb") as f:
            while block := antwort.read(1 << 20):
                f.write(block)
        tmp.replace(ziel)
        return ziel
    except Exception:
        tmp.unlink(missing_ok=True)
        return ziel if vorhanden else None


def _zeilen(z: zipfile.ZipFile, name: str):
    try:
        roh = z.open(name)
    except KeyError:
        return
    with io.TextIOWrapper(roh, encoding="utf-8-sig", newline="") as t:
        yield from csv.DictReader(t)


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
            pos = (float(r["stop_lat"]), float(r["stop_lon"]))
            if luftlinie_m(mitte, pos) <= radius_km * 1000:
                halte[r["stop_id"]] = (r["stop_name"], *pos)
        dienste = _aktive_dienste(z, tag)
        trips = {r["trip_id"] for r in _zeilen(z, "trips.txt") if r["service_id"] in dienste}
        je_fahrt: dict = {}
        for r in _zeilen(z, "stop_times.txt"):
            if r["trip_id"] in trips and r["stop_id"] in halte:
                je_fahrt.setdefault(r["trip_id"], []).append((
                    int(r["stop_sequence"]), r["stop_id"],
                    _sekunden(r["arrival_time"]), _sekunden(r["departure_time"])))
    fahrten = [[(s, an, ab) for _, s, an, ab in sorted(halte_)] for halte_ in je_fahrt.values()]
    fahrten = [f for f in fahrten if len(f) > 1]
    # shortcut: Paarvergleich O(n²), reicht für Regionsauszüge, bei Zehntausenden Halten Raster nutzen
    umstiege = {a: [(b, round(luftlinie_m(halte[a][1:], halte[b][1:]) * UMWEG / FUSS_M_S))
                    for b in halte if b != a and luftlinie_m(halte[a][1:], halte[b][1:]) <= UMSTIEG_M]
                for a in halte}
    return Fahrplan(halte, fahrten, {a: u for a, u in umstiege.items() if u})
