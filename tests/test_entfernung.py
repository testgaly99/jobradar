"""Entfernung einer Stelle zu München aus dem Ortsverzeichnis (Task 12); rein rechnerisch, kein Netz."""
from scraper import entfernung as e

VZ = {"münchen": e.MUENCHEN, "garching": (48.249, 11.651), "berlin": (52.52, 13.405),
      "frankfurt am main": (50.11, 8.68), "köln": (50.94, 6.96)}


def test_ortsname():
    assert e.ortsname("München (Hybrid)") == "münchen"
    assert e.ortsname("Munich, Bavaria, Germany") == "münchen"
    assert e.ortsname('  "Nuremberg"  ') == "nürnberg"
    assert e.ortsname("Frankfurt") == "frankfurt am main"
    assert e.ortsname("") == ""


def test_garching_13_bis_14_km():
    assert e.entfernung_km({"ort": "Garching"}, VZ) in (13, 14)


def test_zwei_arbeitsorte_nimmt_den_naechsten():
    s = {"ort": "Berlin", "arbeitsorte": [{"addressLocality": "Berlin"}, {"addressLocality": "München"}]}
    assert e.entfernung_km(s, VZ) == 0


def test_staedte_vor_ort():
    assert e.entfernung_km({"ort": "Berlin", "staedte": ["Garching"]}, VZ) in (13, 14)


def test_umlautrueckfall():
    assert e.entfernung_km({"ort": "Muenchen"}, VZ) == 0
    assert e.entfernung_km({"ort": "Koeln"}, VZ) > 400


def test_unbekannt_ist_none():
    for ort in ("DE", "Mehrere Standorte", "", None):
        assert e.entfernung_km({"ort": ort}, VZ) is None
    assert e.entfernung_km({}, VZ) is None
