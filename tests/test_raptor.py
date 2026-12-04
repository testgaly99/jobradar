"""Tests für RAPTOR auf dem erfundenen Mini-Fahrplan (Dienstag)."""
import shutil
from datetime import date
from pathlib import Path

import pytest

from scraper.gtfs_region import region_auszug
from scraper.raptor import fruehste_ankuenfte, pendel_minuten, pendel_minuten_alle

MINI = Path(__file__).parent / "fixtures" / "gtfs_mini"


@pytest.fixture
def fp(tmp_path):
    z = Path(shutil.make_archive(str(tmp_path / "gtfs"), "zip", MINI))
    return region_auszug(z, (48.14, 11.58), 80, date(2026, 12, 8))


def test_direkte_fahrt_20_minuten(fp):
    assert pendel_minuten(fp, "S1", {"S2": 0}) == (20, 0)


def test_mit_umstieg_35_minuten(fp):
    assert pendel_minuten(fp, "S1", {"S3": 0}) == (35, 1)


def test_fussweg_zum_buero_zaehlt(fp):
    assert pendel_minuten(fp, "S1", {"S3": 120}) == (37, 1)


def test_umstieg_per_fussweg(fp):
    # S2 -> S5 zu Fuß (~200 m), dann Linie 3 nach S4
    minuten, umstiege = pendel_minuten(fp, "S1", {"S4": 0})
    assert (minuten, umstiege) == (45, 1)


def test_ankunft_nach_neun_uhr_ist_none(fp):
    assert pendel_minuten(fp, "S1", {"S2": 0}, bis_s=7 * 3600 + 10 * 60) is None


def test_mehrere_ziele_gleich_einzelrechnung(fp):
    ziele = {"a": {"S2": 0}, "b": {"S3": 120}, "c": {"S4": 0}, "d": {"S6": 0}, "e": {"S1": 0}}
    erwartet = {k: pendel_minuten(fp, "S1", z) for k, z in ziele.items()}
    assert pendel_minuten_alle(fp, "S1", ziele) == erwartet
    assert erwartet["a"] == (20, 0) and erwartet["c"] == (45, 1)


def test_fruehste_ankuenfte_zaehlt_umstiege(fp):
    ank = fruehste_ankuenfte(fp, "S1", 6 * 3600, 9 * 3600)
    assert ank["S2"] == (7 * 3600 + 20 * 60, 0)
    assert ank["S3"] == (7 * 3600 + 35 * 60, 1)


def _fp(fahrten, umstiege=None):
    from scraper.gtfs_region import Fahrplan
    halte = {s: (s, 48.0, 11.0) for f in fahrten for s, _, _ in f}
    return Fahrplan(halte, fahrten, umstiege or {})


def _h(stunde, minute):
    return stunde * 3600 + minute * 60


def test_spaetere_abfahrt_ist_kuerzer():
    # beide Fahrten kommen um 7:50 an; die um 7:30 ist kürzer (20 statt 50 Min.)
    fp = _fp([[("A", _h(7, 0), _h(7, 0)), ("X", _h(7, 50), _h(7, 50))],
              [("A", _h(7, 30), _h(7, 30)), ("X", _h(7, 50), _h(7, 50))]])
    assert pendel_minuten(fp, "A", {"X": 0}) == (20, 0)


def test_fruehere_abfahrt_gewinnt_wenn_kuerzer():
    fp = _fp([[("A", _h(7, 0), _h(7, 0)), ("X", _h(7, 10), _h(7, 10))],
              [("A", _h(7, 30), _h(7, 30)), ("X", _h(8, 30), _h(8, 30))]])
    assert pendel_minuten(fp, "A", {"X": 0}) == (10, 0)


def test_max_umstiege_grenze():
    kette = [[("A", 0, _h(7, 0)), ("B", _h(7, 5), _h(7, 5))],
             [("B", 0, _h(7, 10)), ("C", _h(7, 15), _h(7, 15))],
             [("C", 0, _h(7, 20)), ("D", _h(7, 25), _h(7, 25))]]
    fp = _fp(kette)
    assert pendel_minuten(fp, "A", {"D": 0}, max_umstiege=1) is None
    assert pendel_minuten(fp, "A", {"D": 0}, max_umstiege=2) == (25, 2)


def test_fussweg_ketten_werden_nicht_verkettet():
    fp = _fp([[("A", _h(7, 0), _h(7, 0)), ("B", _h(7, 1), _h(7, 1))]],
             {"B": [("C", 100)], "C": [("B", 100), ("D", 100)], "D": [("C", 100)]})
    ank = fruehste_ankuenfte(fp, "A", _h(7, 0), 9 * 3600)
    assert "C" in ank and "D" not in ank


def test_zeiten_ueber_24_uhr(tmp_path):
    z = _zip(tmp_path, stop_times_ersatz=("07:20:00", "25:10:00"))
    fp = region_auszug(z, (48.14, 11.58), 80, date(2026, 12, 8))
    assert fp.fahrten[0][1][1] == 25 * 3600 + 10 * 60


def _zip(tmp_path, stop_times_ersatz=None, stops_zusatz=""):
    quelle = tmp_path / "q"
    shutil.copytree(MINI, quelle)
    if stop_times_ersatz:
        t = (quelle / "stop_times.txt").read_text()
        (quelle / "stop_times.txt").write_text(t.replace(*stop_times_ersatz))
    if stops_zusatz:
        with open(quelle / "stops.txt", "a") as f:
            f.write(stops_zusatz)
    return Path(shutil.make_archive(str(tmp_path / "z"), "zip", quelle))


def test_leere_koordinaten_und_leere_zeiten_brechen_nichts(tmp_path):
    z = _zip(tmp_path, stops_zusatz="E1,Eingang,,\n")
    t = tmp_path / "q" / "stop_times.txt"
    t.write_text(t.read_text() + "t1,,,S3,4\n")
    z = Path(shutil.make_archive(str(tmp_path / "z2"), "zip", tmp_path / "q"))
    fp = region_auszug(z, (48.14, 11.58), 80, date(2026, 12, 8))
    assert "E1" not in fp.haltestellen
    assert len(fp.fahrten) == 3


def test_spaetere_abfahrt_mit_vielen_fahrten_blockiert_nicht():
    # 7:30 erreicht Y um 7:50 mit 5 Fahrten (Grenze), 7:00 um 7:55 mit 1 Fahrt und kann weiter nach Z
    kette = [[(a, _h(7, 30 + 4 * n), _h(7, 30 + 4 * n)), (b, _h(7, 32 + 4 * n), _h(7, 32 + 4 * n))]
             for n, (a, b) in enumerate([("A", "P1"), ("P1", "P2"), ("P2", "P3"), ("P3", "P4")])]
    fp = _fp(kette + [[("P4", _h(7, 46), _h(7, 46)), ("Y", _h(7, 50), _h(7, 50))],
                      [("A", _h(7, 0), _h(7, 0)), ("Y", _h(7, 55), _h(7, 55))],
                      [("Y", _h(8, 0), _h(8, 0)), ("Z", _h(8, 10), _h(8, 10))]])
    assert pendel_minuten(fp, "A", {"Z": 0}) == (70, 1)


def test_gleichstand_nimmt_weniger_umstiege():
    # 7:00:30 mit Umstieg und 7:00:00 direkt kommen beide nach aufgerundet 30 Min. an
    fp = _fp([[("A", _h(7, 0) + 30, _h(7, 0) + 30), ("B", _h(7, 10), _h(7, 10))],
              [("B", _h(7, 15), _h(7, 15)), ("X", _h(7, 30), _h(7, 30))],
              [("A", _h(7, 0), _h(7, 0)), ("X", _h(7, 30), _h(7, 30))]])
    assert pendel_minuten(fp, "A", {"X": 0}) == (30, 0)


def test_abfahrt_vom_nachbarsteig_zaehlt():
    # zwei Steige einer Station (2 Min. Fußweg); ab A2 geht es schneller als ab A1
    fp = _fp([[("A1", _h(7, 0), _h(7, 0)), ("X", _h(7, 30), _h(7, 30))],
              [("A2", _h(7, 10), _h(7, 10)), ("X", _h(7, 30), _h(7, 30))]],
             {"A1": [("A2", 120)], "A2": [("A1", 120)]})
    assert pendel_minuten(fp, "A1", {"X": 0}) == (22, 0)
