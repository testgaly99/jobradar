"""Freigabe-Anfrage (E4): Telegram-Link-Knopf zu einem PR, ohne Netz."""
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from scraper import freigabe, telegram

ROOT = Path(__file__).resolve().parent.parent
PR = {"number": 7, "state": "open", "draft": False, "title": "Link-Knopf",
      "body": "## Zusammenfassung\n\nSchickt einen Knopf. Danach mehr Text.\n", "head": {"sha": "abcdef1234567"},
      "html_url": "https://github.com/o/r/pull/7"}


def _get(status=200, body=PR):
    def get(url, **kw):
        if isinstance(status, Exception):
            raise status
        return SimpleNamespace(status_code=status, json=lambda: body)
    return get


def _lauf(get, senden_ok=True):
    gesendet = []

    def senden(text, knopf=None):
        gesendet.append((text, knopf))
        return senden_ok
    code = freigabe.main(["--repo", "o/r", "--pr", "7"], get=get, senden=senden)
    return code, gesendet


def test_nachricht_mit_titel_satz_commit_und_knopf(capsys):
    code, gesendet = _lauf(_get())
    assert code == 0
    assert gesendet == [("Freigabe erbeten: o/r PR #7\nLink-Knopf\nSchickt einen Knopf.\nStand abcdef1",
                         ("PR ansehen und mergen", "https://github.com/o/r/pull/7"))]
    log = capsys.readouterr().out
    assert "gesendet" in log and "Link-Knopf" not in log  # Nachrichtentext nie ins öffentliche Protokoll


@pytest.mark.parametrize("body,satz", [(None, "(ohne Beschreibung)"), ("", "(ohne Beschreibung)"),
                                       ("x" * 300, "x" * 199 + "…"), ("Erst! Dann", "Erst!")])
def test_erster_satz(body, satz):
    assert freigabe.erster_satz(body) == satz


# ausfall("github", "5xx")
def test_github_5xx_ist_handlungsbedarf(capsys):
    code, gesendet = _lauf(_get(502))
    assert code == 1 and gesendet == [] and "HTTP 502" in capsys.readouterr().out


# ausfall("github", "401")
def test_github_ohne_zugang_ist_handlungsbedarf(capsys):
    code, gesendet = _lauf(_get(401))
    assert code == 1 and gesendet == []


def test_github_netzfehler_ist_handlungsbedarf(capsys):
    code, gesendet = _lauf(_get(ConnectionError("weg")))
    assert code == 1 and gesendet == []


# ausfall("github", "pr-zu")
@pytest.mark.parametrize("aenderung", [{"state": "closed"}, {"draft": True}])
def test_geschlossener_oder_entwurfs_pr_wird_nicht_angefragt(capsys, aenderung):
    code, gesendet = _lauf(_get(body={**PR, **aenderung}))
    assert code == 1 and gesendet == []


@pytest.mark.parametrize("aenderung", [{"html_url": "https://boese.example/pull/7"}, {"head": None}, {"title": 5}])
def test_unerwartete_antwort_wird_nicht_gesendet(capsys, aenderung):
    code, gesendet = _lauf(_get(body={**PR, **aenderung}))
    assert code == 1 and gesendet == [] and "unerwartete Antwort" in capsys.readouterr().out


# ausfall("telegram", "fehler")
def test_telegram_fehler_ist_handlungsbedarf(capsys):
    code, gesendet = _lauf(_get(), senden_ok=False)
    assert code == 1 and len(gesendet) == 1


def test_telegram_knopf_nur_am_letzten_stueck():
    calls = []

    def post(url, **kw):
        calls.append(kw["json"])
        return SimpleNamespace(ok=True, json=lambda: {"ok": True})
    assert telegram.sende("a" * 5000, post=post, token="t", chat="c", knopf=("K", "https://github.com/x"))
    assert "reply_markup" not in calls[0]
    assert calls[1]["reply_markup"] == {"inline_keyboard": [[{"text": "K", "url": "https://github.com/x"}]]}


@pytest.mark.parametrize("datei", [ROOT / ".github/workflows/freigabe-anfrage.yml"])
def test_workflow_nur_handstart_nur_lesend_eingabe_ueber_env(datei):
    wf = yaml.safe_load(datei.read_text(encoding="utf-8"))
    on = wf.get("on", wf.get(True))
    assert set(on) == {"workflow_dispatch"} and on["workflow_dispatch"]["inputs"]["pr"]["type"] == "number"
    assert wf["permissions"] == {"contents": "read", "pull-requests": "read"}
    for job in wf["jobs"].values():
        assert "permissions" not in job
        for schritt in job["steps"]:
            assert "inputs." not in schritt.get("run", "")  # keine Shell-Einsetzung der Eingabe
