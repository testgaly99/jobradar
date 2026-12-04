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


def test_calendar_dates_typ_1_fuegt_fahrt_hinzu(tmp_path):
    quelle = tmp_path / "q"
    shutil.copytree(MINI, quelle)
    (quelle / "calendar_dates.txt").write_text(
        "service_id,date,exception_type\nSO,20261208,1\n", encoding="utf-8")
    z = Path(shutil.make_archive(str(tmp_path / "x"), "zip", quelle))
    assert len(region_auszug(z, MUENCHEN, 80, DIENSTAG).fahrten) == 4


def test_haltestelle_ohne_fahrt_wird_verworfen(tmp_path):
    quelle = tmp_path / "q"
    shutil.copytree(MINI, quelle)
    (quelle / "stops.txt").open("a").write("S7,Leer,48.15,11.59\n")
    z = Path(shutil.make_archive(str(tmp_path / "x"), "zip", quelle))
    assert "S7" not in region_auszug(z, MUENCHEN, 80, DIENSTAG).haltestellen


def test_fehlversuch_sperrfrist(tmp_path):
    ziel = tmp_path / "gtfs.zip"
    ziel.write_bytes(b"alt")
    aufrufe = []

    def kaputt(anfrage, timeout=None):
        aufrufe.append(1)
        raise OSError("kein Netz")

    jetzt = date(2100, 1, 1)
    assert lade_fahrplan(ziel, "http://x.invalid", jetzt, opener=kaputt) == ziel
    assert lade_fahrplan(ziel, "http://x.invalid", date(2100, 1, 5), opener=kaputt) == ziel
    assert len(aufrufe) == 1  # Sperrfrist: kein zweiter Versuch
    lade_fahrplan(ziel, "http://x.invalid", date(2100, 1, 9), opener=kaputt)
    assert len(aufrufe) == 2  # nach 7 Tagen wieder


def test_antwort_kein_zip_behaelt_alte_datei(tmp_path):
    import io
    ziel = tmp_path / "gtfs.zip"
    ziel.write_bytes(b"alt")

    def html(anfrage, timeout=None):
        return io.BytesIO(b"<html>Fehlerseite</html>")

    assert lade_fahrplan(ziel, "http://x.invalid", date(2100, 1, 1), opener=html) == ziel
    assert ziel.read_bytes() == b"alt"


def test_download_legt_fehlenden_ordner_an(tmp_path):
    import io
    import zipfile
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as zf:
        zf.writestr("stops.txt", "stop_id\n")

    def ok(anfrage, timeout=None):
        return io.BytesIO(puffer.getvalue())

    ziel = tmp_path / "daten" / "gtfs" / "region.zip"
    assert lade_fahrplan(ziel, "http://x.invalid", date(2100, 1, 1), opener=ok) == ziel
    assert zipfile.is_zipfile(ziel)
