import pytest

from scraper import ort_probe


def test_fremd_erkennt_polnisch_bulgarisch_ungarisch_nicht_deutsch():
    zeilen = [{"titel": t} for t in ("Komisjoner w dz. artykułów", "Касиер", "Árufeltöltő munkatárs", "Kommissionierer Kühlwaren (m/w/d)", None)]
    assert [z["titel"] for z in ort_probe.fremd(zeilen)] == ["Komisjoner w dz. artykułów", "Касиер", "Árufeltöltő munkatárs"]


def test_nur_oeffentliche_firmen(monkeypatch):
    monkeypatch.setattr(ort_probe, "lade_unternehmen", lambda p: [{"name": "Oeffentlich"}])
    monkeypatch.setattr(ort_probe.db, "_alle_zeilen", lambda *a: pytest.fail("darf die DB nicht lesen"))
    with pytest.raises(SystemExit):
        ort_probe.main("Privat")
