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


def test_trockenlauf_schliesst_nichts(monkeypatch, capsys):
    monkeypatch.setattr(ort_probe, "lade_unternehmen", lambda p: [{"name": "A", "hauptsitz": "New York"}])
    monkeypatch.setattr(ort_probe.db, "_alle_zeilen", lambda *a: [])
    monkeypatch.setattr(ort_probe.db, "rollieren_da", lambda: False)
    en = "You will lead contracting for clinical trials across the region. " * 10
    monkeypatch.setattr(ort_probe.db, "unzugeordnete_offene", lambda seit: [
        {"id": f"A:de-jobs-{i}", "unternehmen": "A", "titel": "Analyst", "ort": ort, "text": text, "abschnitte": None}
        for i, (ort, text) in enumerate((("København Ø", en), ("Neckarsulm", "")))])
    monkeypatch.setattr(ort_probe.db, "_req", lambda *a, **k: pytest.fail("darf nichts schreiben"))
    ort_probe.main("A")
    aus = capsys.readouterr().out
    assert "[('de', 2)]" in aus and "würde schließen: 1; Orte: [('København Ø', 1)]" in aus and "würde behalten: 1" in aus
