"""Notbremse des Täglichen Laufs (P181): beendet einen Hänger vor dem GitHub-Limit, rettet den Bericht, endet rot."""
import signal
import time

import pytest

from scraper import db, run
from tests.test_lauf_ausgang import _main, _umgebung  # noqa: F401  (_umgebung ist eine Fixture)
from tests.test_run import aufbau  # noqa: F401  (Fixture)

nur_mit_wecker = pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="signal.setitimer fehlt (Windows)")


@pytest.fixture
def kurz(monkeypatch):
    monkeypatch.setattr(run, "NOTBREMSE_MIN", 1.5 / 60)
    monkeypatch.setattr(run, "ABZUG_VORHER_S", 1)


@nur_mit_wecker
def test_haenger_in_einer_phase_rot_mit_endbericht(aufbau, monkeypatch, kurz, capfd):
    main, _, _ = _main(aufbau, monkeypatch)
    gespeichert = []
    monkeypatch.setattr(db, "speichere_lauf", lambda b, lauf_id=None: gespeichert.append(dict(b)) or 1)
    monkeypatch.setattr(db, "snapshot_nachruesten", lambda: time.sleep(20))  # fängt nichts ab
    start = time.monotonic()
    assert main() == 1
    assert time.monotonic() - start < 10
    assert len(gespeichert) == 2 and "frist" in gespeichert[-1]
    fehlerausgabe = capfd.readouterr().err
    assert "most recent call first" in fehlerausgabe and "LaufUeberzug" in fehlerausgabe


@nur_mit_wecker
def test_abgefangene_notbremse_endet_trotzdem_rot(aufbau, monkeypatch, kurz):
    main, _, _ = _main(aufbau, monkeypatch)

    def verschluckt():
        try:
            time.sleep(20)
        except Exception:
            pass
    monkeypatch.setattr(db, "snapshot_nachruesten", verschluckt)
    assert main() == 1


@nur_mit_wecker
def test_normaler_lauf_schaltet_den_wecker_ab(aufbau, monkeypatch):
    main, _, _ = _main(aufbau, monkeypatch)
    assert main() == 0
    assert signal.getitimer(signal.ITIMER_REAL)[0] == 0


def test_ohne_setitimer_laeuft_der_lauf_normal(aufbau, monkeypatch):
    monkeypatch.delattr(signal, "setitimer", raising=False)
    main, _, _ = _main(aufbau, monkeypatch)
    assert main() == 0
