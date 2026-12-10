"""Taktgeber: keine Zeitpläne auf voller Stunde, Sperre vor Täglichem Lauf und Einrichtung."""
from pathlib import Path

import pytest
import yaml

from scraper import lauf_steckbrief

WF = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def _lade(name):
    return yaml.safe_load((WF / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("datei", sorted(p.name for p in WF.glob("*.yml")))
def test_keine_volle_stunde(datei):
    for cron in lauf_steckbrief.zeitplaene(WF / datei):
        assert cron.split()[0] != "0", f"{datei}: {cron}"


@pytest.mark.parametrize("datei,haupt", [("taeglich.yml", "lauf"), ("einrichtung.yml", "einrichtung")])
def test_sperre_vor_hauptjob(datei, haupt):
    jobs = _lade(datei)["jobs"]
    sperre = jobs["sperre"]
    assert sperre["permissions"]["actions"] == "read"
    schritte = " ".join(str(s.get("run", "")) for s in sperre["steps"])
    assert "scraper.doppellauf" in schritte and "github.event.schedule" in schritte
    job = jobs[haupt]
    assert "sperre" in job["needs"]
    assert "needs.sperre.outputs.weiter != 'false'" in job["if"] and "!cancelled()" in job["if"]


def test_einrichtung_teillauf_titel():
    name = _lade("einrichtung.yml")["run-name"]
    assert "inputs.nur_privat" in name and "'Teillauf" in name
