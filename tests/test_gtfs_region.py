"""Tests für den GTFS-Regionsauszug und den Fahrplan-Download (ohne Netz)."""
import shutil
import urllib.error
from datetime import date
from pathlib import Path

import pytest

from scraper.gtfs_region import lade_fahrplan, region_auszug

MINI = Path(__file__).parent / "fixtures" / "gtfs_mini"
DIENSTAG = date(2026, 12, 8)
SONNTAG = date(2026, 12, 6)
MUENCHEN = (48.14, 11.58)


@pytest.fixture
def zip_pfad(tmp_path):
    return Path(shutil.make_archive(str(tmp_path / "gtfs"), "zip", MINI))


def test_haltestelle_ausserhalb_80_km_fehlt(zip_pfad):
    fp = region_auszug(zip_pfad, MUENCHEN, 80, DIENSTAG)
    assert "S6" not in fp.haltestellen
    assert {"S1", "S2", "S3", "S4", "S5"} <= set(fp.haltestellen)
    assert all(h != "S6" for f in fp.fahrten for h, _, _ in f)


def test_sonntagsfahrt_fehlt_am_dienstag(zip_pfad):
    dienstag = region_auszug(zip_pfad, MUENCHEN, 80, DIENSTAG)
    sonntag = region_auszug(zip_pfad, MUENCHEN, 80, SONNTAG)
    assert len(dienstag.fahrten) == 3
    assert len(sonntag.fahrten) == 1


def test_umstieg_fussweg_nur_unter_400_m(zip_pfad):
    fp = region_auszug(zip_pfad, MUENCHEN, 80, DIENSTAG)
    assert [h for h, _ in fp.umstiege["S2"]] == ["S5"]
    assert "S3" not in [h for h, _ in fp.umstiege["S2"]]


def test_calendar_dates_entfernt_fahrt(zip_pfad, tmp_path):
    quelle = tmp_path / "q"
    shutil.copytree(MINI, quelle)
    (quelle / "calendar_dates.txt").write_text(
        "service_id,date,exception_type\nWT,20261208,2\n", encoding="utf-8")
    z = Path(shutil.make_archive(str(tmp_path / "x"), "zip", quelle))
    assert region_auszug(z, MUENCHEN, 80, DIENSTAG).fahrten == []


def test_download_fehler_gibt_alte_datei(tmp_path):
    ziel = tmp_path / "gtfs.zip"
    ziel.write_bytes(b"alt")

    def kaputt(anfrage, timeout=None):
        raise urllib.error.URLError("kein Netz")

    # "jetzt" liegt weit nach der Datei -> älter als 30 Tage -> Download wird versucht
    assert lade_fahrplan(ziel, "http://x.invalid/gtfs.zip", date(2100, 1, 1), opener=kaputt) == ziel
    assert ziel.read_bytes() == b"alt"


def test_download_fehler_ohne_alte_datei_none(tmp_path):
    def kaputt(anfrage, timeout=None):
        raise OSError("kein Netz")

    assert lade_fahrplan(tmp_path / "n.zip", "http://x.invalid", date(2026, 12, 8), opener=kaputt) is None


def test_frische_datei_wird_nicht_neu_geladen(tmp_path):
    ziel = tmp_path / "gtfs.zip"
    ziel.write_bytes(b"neu")

    def verboten(anfrage, timeout=None):
        raise AssertionError("darf nicht laden")

    assert lade_fahrplan(ziel, "http://x.invalid", date.today(), opener=verboten) == ziel
