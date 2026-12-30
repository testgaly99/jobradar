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
    monkeypatch.setattr(ort_probe.db, "ohne_land", lambda: [
        {"id": f"A:de-jobs-{i}", "unternehmen": "A", "titel": titel, "ort": ort, "text": text, "abschnitte": None}
        for i, (titel, ort, text) in enumerate((("Analyst", "København Ø", en), ("Analyst", "Neckarsulm", ""), ("Analyst in Berlin", "", "")))])
    monkeypatch.setattr(ort_probe.db, "_req", lambda *a, **k: pytest.fail("darf nichts schreiben"))
    ort_probe.main("A")
    aus = capsys.readouterr().out
    assert "[('de', 3)]" in aus and "würde schließen: 1; Orte: [('København Ø', 1)]" in aus and "würde behalten: 1" in aus
    assert "würde Ort ergänzen: 1; Orte: [('Berlin, Deutschland', 1)]" in aus


DE = "Du verantwortest die Planung und arbeitest für ein Team, das wir gerade aufbauen und mit dem wir wachsen. " * 5
EN = "You will lead the planning and work with teams across the region to deliver complex projects. " * 5
FIRMEN = {"A": {"name": "A", "hauptsitz": "Berlin"}, "B": {"name": "B", "hauptsitz": "New York"}}


def _zeile(id_, firma="A", **k):
    return {"id": f"{firma}:{id_}", "unternehmen": firma, "titel": "Analyst (m/w/d)", "ort": "", "url": "https://x.example/jobs/1", "remote": False,
            "text": DE, "abschnitte": None, **k}


def test_gegenprobe_leert_den_ort_und_zaehlt_falsches_ausland_und_falsche_orte():
    zeilen = [_zeile("1", ort="Berlin, Germany", titel="Analyst in Berlin"), _zeile("2", ort="Hamburg, Germany", titel="Analyst in Berlin"),
              _zeile("3", ort="Köln, Germany", titel="Analyst Wien"), _zeile("4", ort="Bonn, Germany")]
    e = ort_probe.gegenprobe(zeilen, FIRMEN, {})
    assert (e["geprueft"], e["ort_gefunden"]) == (4, 2)
    assert [z["id"] for z, _ in e["ort_abweichend"]] == ["A:2"] and [z["id"] for z in e["falsch_ausland"]] == ["A:3"]
    assert zeilen[0]["ort"] == "Berlin, Germany"


def test_bestand_zaehlt_je_firma():
    zeilen = [_zeile("1", titel="Analyst Wien"), _zeile("2", titel="Analyst in Berlin"), _zeile("3"),
              _zeile("4", "B", titel="Trader - Greater Phoenix, AZ Area", text=EN, remote=True)]
    e = ort_probe.bestand(zeilen, FIRMEN)
    assert {f: {k: len(v) for k, v in arten.items()} for f, arten in e.items()} == {
        "A": {"ausland": 1, "ort": 1, "": 1}, "B": {"ausland": 1}}


def test_alle_nennt_private_firmen_nie(monkeypatch, capsys):
    monkeypatch.setattr(ort_probe, "lade_unternehmen", lambda p: [FIRMEN["A"]])
    monkeypatch.setattr(ort_probe.db, "rollieren_da", lambda: False)
    monkeypatch.setattr(ort_probe.db, "db_firmen", lambda: [{"name": "Geheim GmbH", "hauptsitz": "Berlin"}])
    monkeypatch.setattr(ort_probe.db, "ohne_land", lambda: [_zeile("1", titel="Analyst in Berlin"), _zeile("2", "Geheim GmbH", titel="Geheimtitel in Berlin")])
    monkeypatch.setattr(ort_probe.db, "_req", lambda m, p, params: [_zeile("3", ort="Berlin, Germany", titel="Analyst in Berlin"),
                                                                    _zeile("4", "Geheim GmbH", ort="Berlin, Germany", titel="Geheimtitel Wien")]
                        if m == "GET" and params["offset"] == 0 else [])
    ort_probe.main("alle")
    aus = capsys.readouterr().out
    assert "Geheim" not in aus and "geheim" not in aus
    assert "Private Firmen (nur Zahlen): Gegenprobe 1 geprüft, 0 mit Ort, 0 falscher Ort, 1 zu Unrecht Ausland; Bestand 0 schließen, 1 Ort ergänzen, 0 unklar" in aus
    assert "Gegenprobe: 1 geprüft, 1 mit Ort, 0 falscher Ort, 0 zu Unrecht Ausland" in aus
    assert "Bestand: 0 schließen, 1 Ort ergänzen, 0 unklar" in aus and "Berlin" in aus
