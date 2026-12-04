"""Tests für RAPTOR auf dem erfundenen Mini-Fahrplan (Dienstag)."""
import shutil
from datetime import date
from pathlib import Path

import pytest

from scraper.gtfs_region import region_auszug
from scraper.raptor import fruehste_ankuenfte, pendel_minuten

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


def test_fruehste_ankuenfte_zaehlt_umstiege(fp):
    ank = fruehste_ankuenfte(fp, "S1", 6 * 3600, 9 * 3600)
    assert ank["S2"] == (7 * 3600 + 20 * 60, 0)
    assert ank["S3"] == (7 * 3600 + 35 * 60, 1)
