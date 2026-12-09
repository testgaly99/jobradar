"""Gemeinde und Landkreis je Haltestelle aus den amtlichen Gemeindegrenzen (BKG VG250, dl-de/by-2-0; Q714/Q716).

Läuft nur auf GitHub Actions beim Haltestellen-Import. Ohne neues Paket: GeoPackage ist SQLite, die Geometrie wird mit
`struct` gelesen, die Haltestellen (WGS84) werden nach UTM32 umgerechnet, weil BKG die Grenzen nur so anbietet."""
from collections import defaultdict
import math
from pathlib import Path
import sqlite3
import struct

ZELLE_M, BAND_M = 10_000, 1_000  # Vorfilter-Gitter und waagrechte Kantenbänder für den Strahltest
_A, _F, _K0, _E0, _LAMBDA0 = 6378137.0, 1 / 298.257222101, 0.9996, 500000.0, math.radians(9.0)  # GRS80, UTM Zone 32
_N = _F / (2 - _F)
_AA = _A / (1 + _N) * (1 + _N ** 2 / 4 + _N ** 4 / 64)
_ALPHA = (_N / 2 - 2 * _N ** 2 / 3 + 5 * _N ** 3 / 16, 13 * _N ** 2 / 48 - 3 * _N ** 3 / 5, 61 * _N ** 3 / 240)
_C = 2 * math.sqrt(_N) / (1 + _N)


def utm32(lat, lon):
    """WGS84/ETRS89 → (Rechtswert, Hochwert) in UTM Zone 32 (Krüger-Reihe bis n³, Fehler im Millimeterbereich)."""
    phi, dl = math.radians(lat), math.radians(lon) - _LAMBDA0
    t = math.sinh(math.atanh(math.sin(phi)) - _C * math.atanh(_C * math.sin(phi)))
    xi, eta = math.atan2(t, math.cos(dl)), math.atanh(math.sin(dl) / math.sqrt(1 + t * t))
    e = eta + sum(a * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j, a in enumerate(_ALPHA, 1))
    n = xi + sum(a * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j, a in enumerate(_ALPHA, 1))
    return _E0 + _K0 * _AA * e, _K0 * _AA * n


def ort_text(gemeinde, kreis_art, kreis_name):
    """„Gemeinde, Lkr. Landkreis“; kreisfreie Stadt/Stadtkreis nur der Name; sonst „Kreis X“, „Region X“ usw."""
    if not kreis_name or not kreis_art or kreis_art in ('Kreisfreie Stadt', 'Stadtkreis'):
        return gemeinde
    if kreis_name.startswith(kreis_art):  # z. B. „Region Hannover“: Kreisart steckt schon im Namen
        return f'{gemeinde}, {kreis_name}'
    return f"{gemeinde}, {'Lkr.' if kreis_art == 'Landkreis' else kreis_art} {kreis_name}"


def _polygon(b, pos, o, dim):
    anzahl, = struct.unpack_from(o + 'I', b, pos)
    pos += 4
    ringe = []
    for _ in range(anzahl):
        k, = struct.unpack_from(o + 'I', b, pos)
        werte = struct.unpack_from(f'{o}{k * dim}d', b, pos + 4)
        pos += 4 + 8 * k * dim
        ringe.append(list(zip(werte[0::dim], werte[1::dim])))
    return ringe, pos


def _wkb(b, pos):
    o = '<' if b[pos] == 1 else '>'
    typ, = struct.unpack_from(o + 'I', b, pos + 1)
    pos += 5
    if typ // 1000 not in (0, 1, 2, 3):
        raise ValueError(f'Geometrietyp {typ}')
    dim = (2, 3, 3, 4)[typ // 1000]
    if typ % 1000 == 3:
        ringe, pos = _polygon(b, pos, o, dim)
        return [ringe], pos
    if typ % 1000 == 6:
        anzahl, = struct.unpack_from(o + 'I', b, pos)
        pos += 4
        flaechen = []
        for _ in range(anzahl):
            teil, pos = _wkb(b, pos)
            flaechen += teil
        return flaechen, pos
    raise ValueError(f'Geometrietyp {typ}')


def lies_geometrie(blob):
    """GeoPackage-Geometrie (Polygon/MultiPolygon, auch Z/M) → Flächen → Ringe → (x, y)."""
    if blob[:2] != b'GP' or len(blob) < 8:
        raise ValueError('keine GeoPackage-Geometrie')
    flags = blob[3]
    if flags & 0x10:  # leere Geometrie
        return []
    huelle = (0, 32, 48, 48, 64)[(flags >> 1) & 7]
    return _wkb(blob, 8 + huelle)[0]


class Grenzen:
    """Punkt-in-Fläche über alle Gemeinden; Strahltest prüft nur die Kanten im Band des Punkts (gerade/ungerade über alle
    Ringe aller Teile, dadurch zählen Löcher und Exklaven richtig)."""

    def __init__(self, gemeinden):
        self._flaechen, self._gitter = [], defaultdict(list)
        for name, flaechen in gemeinden:
            punkte = [p for f in flaechen for ring in f for p in ring]
            if not punkte:
                continue
            xs, ys = [p[0] for p in punkte], [p[1] for p in punkte]
            box = (min(xs), min(ys), max(xs), max(ys))
            baender = defaultdict(list)
            for f in flaechen:
                for ring in f:
                    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
                        if ay != by:
                            for band in range(int(min(ay, by) // BAND_M), int(max(ay, by) // BAND_M) + 1):
                                baender[band].append((ax, ay, bx, by))
            i = len(self._flaechen)
            self._flaechen.append((box, baender, name))
            for gx in range(int(box[0] // ZELLE_M), int(box[2] // ZELLE_M) + 1):
                for gy in range(int(box[1] // ZELLE_M), int(box[3] // ZELLE_M) + 1):
                    self._gitter[gx, gy].append(i)

    def ort(self, lat, lon):
        if not (46.5 < lat < 55.5 and 5 < lon < 16):  # weit außerhalb Deutschlands; schützt utm32 vor atanh(±1)
            return None
        x, y = utm32(lat, lon)
        for i in self._gitter.get((int(x // ZELLE_M), int(y // ZELLE_M)), ()):
            (x0, y0, x1, y1), baender, name = self._flaechen[i]
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            drin = False
            for ax, ay, bx, by in baender.get(int(y // BAND_M), ()):
                if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                    drin = not drin
            if drin:
                return name
        return None


def lade_grenzen(gpkg):
    """VG250-GeoPackage (Ebenen) lesen: Gemeinden `vg250_gem`, Kreisart/-name aus `vg250_krs` über die ersten fünf AGS-Ziffern.
    Nur GF = 4 (Landflächen mit Struktur), Gewässerflächen zählen nicht."""
    con = sqlite3.connect(Path(gpkg).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        spalte = con.execute("select column_name from gpkg_geometry_columns where lower(table_name) = 'vg250_gem'").fetchone()[0].replace('"', '""')
        kreise = {str(ags)[:5]: (bez, gen) for gen, bez, ags in con.execute('select GEN, BEZ, AGS from vg250_krs where GF = 4')}
        gem = [(ort_text(gen, *kreise.get(str(ags)[:5], (None, None))), lies_geometrie(blob))
               for blob, gen, ags in con.execute(f'select "{spalte}", GEN, AGS from vg250_gem where GF = 4')]
    finally:
        con.close()
    return Grenzen(gem)
