"""Lebenszeichen des privaten Wächters (E1d), ohne Netz."""
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from scraper import lebenszeichen

JETZT = datetime(2026, 12, 10, 5, 0, tzinfo=UTC)
LAUF = {"id": 1, "created_at": "2026-12-10T04:00:00Z", "updated_at": "2026-12-10T04:01:00Z", "conclusion": "failure"}


def _lauf(monkeypatch, status=200, body=None):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    anfragen, gesendet = [], []

    def get(url, headers=None, params=None, **kw):
        anfragen.append((url, params))
        if isinstance(status, Exception):
            raise status
        return SimpleNamespace(status_code=status, json=lambda: {"workflow_runs": []} if body is None else body)

    code = lebenszeichen.main(["--repo", "o/r"], get=get, senden=lambda t: gesendet.append(t) or True, jetzt=JETZT)
    return code, gesendet, anfragen


def test_lauf_beliebigen_ausgangs_der_letzten_39_h_genuegt(monkeypatch):
    code, gesendet, anfragen = _lauf(monkeypatch, body={"workflow_runs": [LAUF]})
    assert code == 0 and gesendet == []
    url, params = anfragen[0]
    assert url.endswith("/repos/o/r/actions/workflows/waechter.yml/runs") and params["created"] == ">=2026-12-08T14:00:00Z"


def test_kein_lauf_meldet_telegram_und_rot(monkeypatch):
    code, gesendet, _ = _lauf(monkeypatch)
    assert code == 1 and gesendet == ["Privater Wächter ohne Lauf seit 39 h"]

# ausfall("github", "lesefehler")  -- nur Zugang (401/403) und 404 sind Handlungsbedarf; ein GitHub-Ausfall (5xx, Netz) ist nicht Sache des Backups
@pytest.mark.parametrize("status,code_soll,telegram", [(401, 1, True), (403, 1, True), (404, 1, False), (502, 0, False)])
def test_lesefehler_je_art(monkeypatch, capsys, status, code_soll, telegram):
    code, gesendet, _ = _lauf(monkeypatch, status)
    assert code == code_soll and bool(gesendet) is telegram
    assert f"/repos/o/r/actions/workflows/waechter.yml/runs: HTTP {status}" in capsys.readouterr().out
    assert all("Privater Wächter ohne Lauf" not in t for t in gesendet)


def test_netzfehler_ist_nur_hinweis(monkeypatch, capsys):
    code, gesendet, _ = _lauf(monkeypatch, ConnectionError("geheim"))
    assert code == 0 and gesendet == [] and "geheim" not in capsys.readouterr().out
