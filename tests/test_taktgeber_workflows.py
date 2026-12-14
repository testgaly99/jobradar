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
    assert "scraper.doppellauf" in schritte and '--cron "$ZEITPLAN"' in schritte
    job = jobs[haupt]
    assert "sperre" in job["needs"]
    assert "needs.sperre.outputs.weiter != 'false'" in job["if"] and "!cancelled()" in job["if"]


@pytest.mark.parametrize("datei", ["taeglich.yml", "einrichtung.yml"])
def test_wecker_eingabe_zeitplan(datei):
    wf = _lade(datei)
    on = wf.get("on", wf.get(True))  # PyYAML liest den Schlüssel `on` als True
    assert on["workflow_dispatch"]["inputs"]["zeitplan"]["default"] == ""
    schritt = next(s for s in wf["jobs"]["sperre"]["steps"] if s.get("id") == "sperre")
    # Eingabe nur über die Umgebung, nie als Ausdruck im Skript (sonst Shell-Einschleusung)
    assert schritt["env"]["ZEITPLAN"] == "${{ github.event.schedule || inputs.zeitplan }}"
    assert schritt["run"].endswith('--cron "$ZEITPLAN"')
    assert all("inputs.zeitplan" not in str(s.get("run", "")) for j in wf["jobs"].values() for s in j["steps"])


def test_einrichtung_privat_nur_sonntags_oder_handstart():
    schritt = next(s for s in _lade("einrichtung.yml")["jobs"]["einrichtung"]["steps"] if s.get("name") == "Firmen einrichten")
    assert schritt["env"]["EINRICHTUNG_PRIVAT"] == (
        "${{ (github.event_name == 'workflow_dispatch' && inputs.zeitplan == '') "
        "|| github.event.schedule == '13 21 * * 0' || inputs.zeitplan == '13 21 * * 0' }}")


def test_einrichtung_teillauf_titel():
    name = _lade("einrichtung.yml")["run-name"]
    assert "inputs.nur_privat" in name and "'Teillauf" in name
