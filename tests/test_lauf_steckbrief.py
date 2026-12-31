"""Prüftest für den Steckbrief aller Läufe (docs/laeufe.yml)."""
from pathlib import Path

import pytest

from scraper import lauf_steckbrief as steckbrief

ROOT = Path(__file__).resolve().parent.parent
WF = ROOT / ".github/workflows"


def _wf(ordner, timeout=30):
    """Synthetischer Workflow „probe“ mit einem Speicherschritt, der nach Fehlern läuft."""
    (ordner / "probe.yml").write_text(
        "name: probe\non:\n  workflow_dispatch:\njobs:\n  lauf:\n    runs-on: ubuntu-latest\n"
        f"    timeout-minutes: {timeout}\n    steps:\n"
        "      - name: Speichern\n        if: always()\n        run: echo ok\n"
        "      - name: Ohne\n        run: echo ok\n", encoding="utf-8")
    return ordner


def _voll(**ueberschreiben):
    e = {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja",
         "dienste": {"probe-dienst": {"504": "teilweise"}}, "grenzen": {"budget_min": 10},
         "mindestergebnis": "x >= 1", "fortsetzung": "nicht nötig", "speichern_schritte": ["Speichern"]}
    e.update(ueberschreiben)
    return e


def _tests_mit_marker(ordner):
    (ordner / "test_x.py").write_text('# ausfall("probe-dienst", "504")\ndef test_a(): ...\n', encoding="utf-8")
    return ordner


def test_jeder_oeffentliche_workflow_hat_steckbrief_und_umgekehrt():
    sb = steckbrief.lade(ROOT / "docs/laeufe.yml")
    assert steckbrief.pruefe(sb, WF, "oeffentlich", ROOT / "tests") == []
    assert len([n for n, e in sb.items() if e["repo"] == "privat"]) == 12
    assert sb["waechter"]["nachstart"] == sb["privat/waechter"]["nachstart"] == "melden"  # sonst startet er sich selbst nach


def test_beispielmarker_der_tests_gilt_nicht_fuer_echte_dienste(tmp_path):
    maengel = steckbrief.pruefe({"probe": _voll(dienste={"cc": {"504": "teilweise"}})}, _wf(tmp_path, timeout=60),
                                "oeffentlich", ROOT / "tests")
    assert 'probe: kein Test für ausfall("cc", "504")' in maengel


def test_zeitplan_trotz_on_als_true():
    assert steckbrief.zeitplaene(WF / "taeglich.yml") == ["23 4 * * *"]
    assert steckbrief.zeitplaene(WF / "anzeige-lesen.yml") == []


def test_job_minuten():
    assert steckbrief.job_minuten(WF / "einrichtung.yml") == 350


def test_umgebauter_eintrag_braucht_alle_felder(tmp_path):
    maengel = steckbrief.pruefe({"probe": {"repo": "oeffentlich", "umgebaut": True}}, _wf(tmp_path), "oeffentlich", tmp_path)
    assert {"probe: dienste fehlt", "probe: grenzen fehlt", "probe: mindestergebnis fehlt",
            "probe: fortsetzung fehlt", "probe: speichern_schritte fehlt"} <= set(maengel)


def test_budget_plus_puffer_passt_in_zeitgrenze(tmp_path):
    maengel = steckbrief.pruefe({"probe": _voll(grenzen={"budget_min": 20})}, _wf(tmp_path, timeout=30), "oeffentlich", _tests_mit_marker(tmp_path))
    assert "probe: budget_min 20 + 15 > Zeitgrenze 30" in maengel


@pytest.mark.parametrize("grenzen", [{"max_firmen": 5}, ["budget_min", 10], "10"])
def test_grenzen_brauchen_budget_min_als_dict(tmp_path, grenzen):
    maengel = steckbrief.pruefe({"probe": _voll(grenzen=grenzen)}, _wf(tmp_path), "oeffentlich", _tests_mit_marker(tmp_path))
    assert "probe: grenzen.budget_min fehlt" in maengel


def test_leere_speicherschritte_sind_erlaubt(tmp_path):
    e = _voll(speichern_schritte=[])
    assert steckbrief.pruefe({"probe": e}, _wf(tmp_path), "oeffentlich", _tests_mit_marker(tmp_path)) == []


def test_vollstaendiger_eintrag_ist_in_ordnung(tmp_path):
    assert steckbrief.pruefe({"probe": _voll()}, _wf(tmp_path), "oeffentlich", _tests_mit_marker(tmp_path)) == []


def test_jeder_ausfall_braucht_test_mit_marker(tmp_path):
    maengel = steckbrief.pruefe({"probe": _voll()}, _wf(tmp_path, timeout=60), "oeffentlich", tmp_path)
    assert 'probe: kein Test für ausfall("probe-dienst", "504")' in maengel


def test_unbekannte_reaktion_und_speicherschritt_ohne_always(tmp_path):
    e = _voll(dienste={"probe-dienst": {"504": "ignorieren"}}, speichern_schritte=["Ohne"])
    maengel = steckbrief.pruefe({"probe": e}, _wf(tmp_path), "oeffentlich", None)
    assert "probe: probe-dienst/504 Reaktion ignorieren unbekannt" in maengel
    assert "probe: Schritt Ohne läuft nicht nach Fehlern" in maengel


def test_workflow_ohne_steckbrief_und_steckbrief_ohne_workflow(tmp_path):
    _wf(tmp_path)
    assert "probe: Steckbrief fehlt" in steckbrief.pruefe({}, tmp_path, "oeffentlich", None)
    assert "weg: Workflow-Datei fehlt" in steckbrief.pruefe(
        {"probe": {"repo": "oeffentlich", "umgebaut": False}, "weg": {"repo": "oeffentlich", "umgebaut": False}},
        tmp_path, "oeffentlich", None)


def test_lauf_budget_ist_die_eine_zahl_aus_dem_steckbrief():
    from scraper import filterwerte, run
    grenzen = steckbrief.lade(ROOT / "docs/laeufe.yml")["taeglich"]["grenzen"]
    assert (run.LAUF_BUDGET_MIN, run.NACH_KI_MIN, run.AUSLAND_BREMSE, filterwerte.STUDIUM_NEIN_JE_LAUF) == (
        grenzen["budget_min"], grenzen["nach_ki_min"], grenzen["ausland_bremse"], grenzen["studium_nein_je_lauf"])


def test_waechter_steckbrief_passt_zum_code():
    from scraper import waechter
    e = steckbrief.lade(ROOT / "docs/laeufe.yml")["waechter"]
    tests = (ROOT / "tests/test_waechter.py").read_text(encoding="utf-8")
    fehlend = [f for f in e["dienste"]["supabase"] if f'# ausfall("supabase", "{f}")' not in tests]
    assert not fehlend, f"Steckbrief-Fall ohne Marker in tests/test_waechter.py: {fehlend}"
    assert e["grenzen"] == {"probe_ms": waechter.GRENZE_PROBE_MS, "db_summe_bytes": waechter.GRENZE_DB_BYTES,
                            "vorrat_alter_h": waechter.GRENZE_VORRAT_S // 3600, "supabase_timeout_s": waechter.SUPABASE_TIMEOUT,
                            "lauf_min": waechter.GRENZE_LAUF_MIN, "db_anfragen": waechter.GRENZE_DB_ANFRAGEN,
                            "neu_ohne_beleg": waechter.GRENZE_NEU_OHNE_BELEG, "ohne_land": waechter.GRENZE_OHNE_LAND}


def test_notbremse_liegt_zwischen_budget_und_schrittlimit():
    import yaml
    from scraper import run
    schritte = yaml.safe_load((ROOT / ".github/workflows/taeglich.yml").read_text(encoding="utf-8"))["jobs"]["lauf"]["steps"]
    limit = next(s["timeout-minutes"] for s in schritte if s.get("id") == "scraper")
    grenze = steckbrief.lade(ROOT / "docs/laeufe.yml")["taeglich"]["grenzen"]["notbremse_min"]
    assert run.LAUF_BUDGET_MIN < run.NOTBREMSE_MIN == grenze < limit
