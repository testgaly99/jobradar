import math
import sqlite3
import struct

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


# ---------- Mini-GeoPackage (künstlich, ohne Netz) ----------

def _q(lat0, lon0, lat1, lon1):
    """Rechteck in Grad als geschlossener UTM32-Ring."""
    ecken = [(lat0, lon0), (lat0, lon1), (lat1, lon1), (lat1, lon0), (lat0, lon0)]
    return [gemeinden.utm32(*p) for p in ecken]


def _wkb_polygon(ringe, o="<", z=False):
    teile = [struct.pack(o + "BI", 1 if o == "<" else 0, 1003 if z else 3), struct.pack(o + "I", len(ringe))]
    for ring in ringe:
        teile.append(struct.pack(o + "I", len(ring)))
        for x, y in ring:
            teile.append(struct.pack(o + ("ddd" if z else "dd"), x, y, *((7.0,) if z else ())))
    return b"".join(teile)


def _wkb_multi(polygone, o="<"):
    return struct.pack(o + "BII", 1 if o == "<" else 0, 6, len(polygone)) + b"".join(_wkb_polygon(p, o) for p in polygone)


def _gp(wkb, o="<", huelle=0):
    flags = (huelle << 1) | (1 if o == "<" else 0)
    return b"GP" + bytes([0, flags]) + struct.pack(o + "i", 25832) + struct.pack(o + "4d", 0, 1, 0, 1)[: 32 * huelle] + wkb


def _mini_gpkg(pfad, gem, krs):
    con = sqlite3.connect(pfad)
    con.execute("create table gpkg_geometry_columns (table_name text, column_name text)")
    con.executemany("insert into gpkg_geometry_columns values (?, ?)", [("vg250_gem", "geom"), ("vg250_krs", "geom")])
    for t in ("vg250_gem", "vg250_krs"):
        con.execute(f"create table {t} (fid integer primary key, geom blob, GEN text, BEZ text, AGS text, GF integer)")
    con.executemany("insert into vg250_gem (geom, GEN, BEZ, AGS, GF) values (?, ?, 'Gemeinde', ?, ?)", gem)
    con.executemany("insert into vg250_krs (geom, GEN, BEZ, AGS, GF) values (null, ?, ?, ?, ?)", krs)
    con.commit()
    con.close()
    return pfad


LOCH = _q(48.04, 9.04, 48.06, 9.06)
GEM = [
    (_gp(_wkb_polygon([_q(48.00, 9.00, 48.10, 9.10), LOCH])), "A", "09179111", 4),
    (_gp(_wkb_polygon([LOCH])), "B", "09179222", 4),
    (_gp(_wkb_multi([[_q(48.20, 9.20, 48.22, 9.22)], [_q(48.30, 9.30, 48.32, 9.32)]])), "C", "09162000", 4),
]
KRS = [("Testkreis", "Landkreis", "09179", 4), ("C", "Kreisfreie Stadt", "09162", 4)]


def test_ort_text_regeln():
    assert gemeinden.ort_text("Buchenau", "Landkreis", "Fürstenfeldbruck") == "Buchenau, Lkr. Fürstenfeldbruck"
    assert gemeinden.ort_text("München", "Kreisfreie Stadt", "München") == "München"
    assert gemeinden.ort_text("Karlsruhe", "Stadtkreis", "Karlsruhe") == "Karlsruhe"
    assert gemeinden.ort_text("Elmshorn", "Kreis", "Pinneberg") == "Elmshorn, Kreis Pinneberg"
    assert gemeinden.ort_text("Garbsen", "Region", "Hannover") == "Garbsen, Region Hannover"
    assert gemeinden.ort_text("Garbsen", "Region", "Region Hannover") == "Garbsen, Region Hannover"  # Art schon im Namen
    assert gemeinden.ort_text("Irgendwo", None, None) == "Irgendwo"


def test_grenzen_loch_multipolygon_aussen(tmp_path):
    g = gemeinden.lade_grenzen(_mini_gpkg(tmp_path / "t.gpkg", GEM, KRS))
    assert g.ort(48.02, 9.02) == "A, Lkr. Testkreis"
    assert g.ort(48.05, 9.05) == "B, Lkr. Testkreis"  # im Loch von A
    assert g.ort(48.21, 9.21) == "C"
    assert g.ort(48.31, 9.31) == "C"  # zweiter Teil
    assert g.ort(48.50, 9.50) is None  # außerhalb
    assert g.ort(48.05, 9.10) == g.ort(48.05, 9.10)  # auf der Kante: kein Fehler, deterministisch
    assert g.ort(90, 10) is None and g.ort(0, 99) is None  # kaputte Koordinaten: kein math domain error


def test_grenzen_nur_landflaechen(tmp_path):
    wasser = (_gp(_wkb_polygon([_q(48.00, 9.00, 48.10, 9.10)])), "Wasser", "09179999", 2)
    g = gemeinden.lade_grenzen(_mini_gpkg(tmp_path / "t.gpkg", [wasser, *GEM], KRS))
    assert g.ort(48.02, 9.02) == "A, Lkr. Testkreis"


def test_lies_geometrie_z_und_grosse_byteordnung():
    ringe = [_q(48.0, 9.0, 48.1, 9.1)]
    assert gemeinden.lies_geometrie(_gp(_wkb_polygon(ringe))) == [ringe]
    assert gemeinden.lies_geometrie(_gp(_wkb_polygon(ringe, ">", z=True), ">", huelle=1)) == [ringe]


def test_lies_geometrie_lehnt_fremdes_ab():
    with pytest.raises(ValueError):
        gemeinden.lies_geometrie(b"XX" + bytes(20))
