from scraper.gehalt_schaetzung import schaetze


def s(titel="Data Analyst", firma="Acme", level="Senior", lo=None, hi=None, **kw):
    return {"unternehmen": firma, "titel": titel, "erfahrungslevel": level, "f_gehalt_min": lo, "f_gehalt_max": hi, **kw}


def test_firma_median_aus_zwei_stellen():
    offene = [s(lo=60000, hi=70000), s("Data Analyst (m/w/d)", lo=70000, hi=80000), s(firma="Andere", lo=1, hi=2)]
    assert schaetze(s(), offene) == {"min": 65000, "max": 75000, "quelle": "firma", "anzahl": 2}


def test_eine_firmenstelle_aber_drei_aehnliche_anderswo_ist_aehnlich():
    offene = [s(lo=60000, hi=70000)] + [s(firma=f"F{i}", lo=50000 + i * 10000, hi=60000 + i * 10000) for i in range(3)]
    # die Firmenstelle zählt in Stufe 2 nicht mit (nur andere Firmen); Median der Untergrenzen 50/60/70k, Obergrenzen 60/70/80k
    assert schaetze(s(), offene) == {"min": 60000, "max": 70000, "quelle": "aehnlich", "anzahl": 3}


def test_anderes_erfahrungslevel_zaehlt_nicht():
    offene = [s(level="Junior", lo=60000, hi=70000), s(level="Junior", lo=70000, hi=80000)]
    assert schaetze(s(), offene) is None
    assert schaetze(s(level=None), [s(level=None, lo=1, hi=2)] * 2) is None  # ohne Level wird nichts geraten


def test_unaehnlicher_titel_zaehlt_nicht():
    assert schaetze(s(), [s("Hausmeister", lo=30000, hi=40000)] * 3) is None


def test_eigene_angabe_gibt_none():
    offene = [s(lo=60000, hi=70000), s(lo=70000, hi=80000)]
    assert schaetze(s(lo=50000, hi=55000), offene) is None


def test_zu_wenig_daten():
    assert schaetze(s(), [s(lo=60000, hi=70000)]) is None
    assert schaetze(s(), [s(firma=f"F{i}", lo=1, hi=2) for i in range(2)]) is None
    assert schaetze(s(), [s(lo=None, hi=None)] * 5) is None  # Stellen ohne Angabe sind keine Datenpunkte


def test_ausland_zaehlt_in_stufe_2_nicht():
    offene = [s(firma=f"F{i}", lo=60000, hi=70000, land="Schweiz") for i in range(3)]
    assert schaetze(s(), offene) is None
    assert schaetze(s(), [dict(o, land="Deutschland") for o in offene])["quelle"] == "aehnlich"
