"""Gemeinde und Landkreis je Haltestelle aus den amtlichen Gemeindegrenzen (BKG VG250, dl-de/by-2-0; Q714/Q716).

Läuft nur auf GitHub Actions beim Haltestellen-Import. Ohne neues Paket: GeoPackage ist SQLite, die Geometrie wird mit
`struct` gelesen, die Haltestellen (WGS84) werden nach UTM32 umgerechnet, weil BKG die Grenzen nur so anbietet."""
import math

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
