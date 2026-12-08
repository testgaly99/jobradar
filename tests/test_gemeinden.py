import math

import pytest

from scraper import gemeinden

A, F = 6378137.0, 1 / 298.257222101  # GRS80


def _meridianbogen(lat, schritte=2000):
    """Unabhängige Prüfung: Meridianbogen per Simpson-Integration."""
    e2 = F * (2 - F)
    phi = math.radians(lat)
    f = lambda t: A * (1 - e2) / (1 - e2 * math.sin(t) ** 2) ** 1.5
    h = phi / schritte
    summe = f(0) + f(phi) + sum((4 if i % 2 else 2) * f(i * h) for i in range(1, schritte))
    return summe * h / 3


def test_utm32_aequator_mittelmeridian():
    assert gemeinden.utm32(0.0, 9.0) == pytest.approx((500000.0, 0.0), abs=1e-6)


def test_utm32_hochwert_auf_mittelmeridian_ist_meridianbogen():
    for lat in (47.3, 48.137, 54.9):
        e, n = gemeinden.utm32(lat, 9.0)
        assert e == pytest.approx(500000.0, abs=1e-6)
        assert n == pytest.approx(0.9996 * _meridianbogen(lat), abs=0.01)


def test_utm32_symmetrisch_um_mittelmeridian():
    e1, n1 = gemeinden.utm32(48.0, 7.5)
    e2, n2 = gemeinden.utm32(48.0, 10.5)
    assert e1 + e2 == pytest.approx(1_000_000.0, abs=1e-6) and n1 == pytest.approx(n2, abs=1e-6)


def test_utm32_muenchen_plausibel():
    e, n = gemeinden.utm32(48.13743, 11.57549)  # Marienplatz
    assert 690_000 < e < 693_000 and 5_333_000 < n < 5_336_500
