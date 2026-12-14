import types

import pytest
import requests

from scraper import claude_cli, http, ki, lauf
from scraper import fehler as fehler_mod


def _antwort(status):
    return types.SimpleNamespace(status_code=status)


def _kein_telegram(text):
    pytest.fail(f"unerwartete Telegram-Meldung: {text}")


@pytest.fixture(autouse=True)
def _actions_pfade(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))


@pytest.mark.parametrize("fehler", [
    requests.Timeout(), requests.ConnectionError(),
    requests.HTTPError(response=_antwort(504)), requests.HTTPError(response=_antwort(429)),
    ki.Erschoepft("TPD"), ki.GroqWeg("x"), claude_cli.AboLimit("x"), http.RobotsNichtErreichbar("x"),
    fehler_mod.DatenbankFehler("GET", "jobs", status=503)])
def test_fremd_voruebergehend(fehler):
    assert lauf.ist_fremd(fehler)


@pytest.mark.parametrize("fehler", [
    ValueError("x"), KeyError("x"), http.VerbotenDurchRobots("x"),
    requests.HTTPError(response=_antwort(404)), requests.HTTPError(response=_antwort(403)),
    fehler_mod.DatenbankFehler("GET", "jobs", status=400), claude_cli.UngueltigeAntwort("x")])
def test_eigener_fehler_oder_dauerhaft(fehler):
    assert not lauf.ist_fremd(fehler)


def test_vollstaendig(tmp_path, capsys):
    assert lauf.abschliessen("backup", 3, 1, senden=_kein_telegram) == 0
    assert "ERGEBNIS backup vollstaendig 3" in capsys.readouterr().out
    assert "ausgang=vollstaendig" in (tmp_path / "out").read_text()


def test_fremder_ausfall_gruen_mit_notiz(tmp_path):
    code = lauf.abschliessen("mandantenliste", 0, 1, requests.HTTPError(response=_antwort(504)),
                             fortschritt="Seite 3 von 30", senden=_kein_telegram)
    assert code == 0
    notiz = (tmp_path / "summary").read_text(encoding="utf-8")
    assert "HTTP 504" in notiz and "Seite 3 von 30" in notiz and "nächster Lauf macht weiter" in notiz
    assert "ausgang=teilweise" in (tmp_path / "out").read_text()


def test_mindestergebnis_verfehlt_ist_rot_und_meldet_sofort():
    gesendet = []
    assert lauf.abschliessen("pendelzeiten", 0, 1, senden=gesendet.append) == 1
    assert gesendet == ["pendelzeiten: Handlungsbedarf – Mindestergebnis verfehlt (0 < 1)"]
    gesendet.clear()  # fremde Gründe (als `teilweise` übergeben) stehen mit im Grund, sonst sieht man bei Supabase-Ausfall nur „0 < 1“
    assert lauf.abschliessen("taeglich", 0, 1, teilweise="3 Firmen verschoben; supabase: HTTP 503", senden=gesendet.append) == 1
    assert gesendet == ["taeglich: Handlungsbedarf – Mindestergebnis verfehlt (0 < 1); 3 Firmen verschoben; supabase: HTTP 503"]


def test_eigener_fehler_rot_ohne_privaten_text():
    gesendet = []
    assert lauf.abschliessen("linksammlung", 0, 0, ValueError("geheim"), senden=gesendet.append) == 1
    assert "ValueError" in gesendet[0] and "geheim" not in gesendet[0]


def test_ohne_actions_umgebung_kein_absturz(monkeypatch):
    monkeypatch.delenv("GITHUB_OUTPUT")
    monkeypatch.delenv("GITHUB_STEP_SUMMARY")
    assert lauf.abschliessen("x", 1, 1, senden=_kein_telegram) == 0
