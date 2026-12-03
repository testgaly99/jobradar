from datetime import date, timedelta

import pytest

from scraper import filterwerte as f

HEUTE = "2026-12-01"


def vor(tage):
    return (date.fromisoformat(HEUTE) - timedelta(days=tage)).isoformat()


def gehalt(min_, max_, zeitraum="Jahr", waehrung="EUR"):
    return {"min": min_, "max": max_, "waehrung": waehrung, "zeitraum": zeitraum}


# Review Focus 1: gleiche Umrechnung wie proJahr in web/lib/steckbrief.ts
@pytest.mark.parametrize("g, erwartet", [
    (gehalt(60000, 75000), (60000, 75000)),
    (gehalt(5000, 5000, "Monat"), (60000, 60000)),
    (gehalt(40, 50, "Stunde"), (83200, 104000)),
    (gehalt(80000, 80000, waehrung="CHF"), (None, None)),
    (gehalt(1, 2, "Woche"), (None, None)),  # unbekannter Zeitraum: die Website verwirft die Angabe
    (gehalt(70000, 60000), (None, None)),
    (None, (None, None)),
])
def test_jahresgehalt(g, erwartet):
    assert f.jahresgehalt(g) == erwartet


@pytest.mark.parametrize("text, stufe", [
    ("Master oder Promotion", 3), ("Promotion erforderlich", 4), ("Bachelor oder vergleichbare Berufserfahrung", 2),
    ("Studium Statistik oder kaufm. Ausbildung", 1), ("Abgeschlossene Berufsausbildung", 1),
    ("Master's degree in Computer Science or a PhD", 3), ("Abgeschlossenes Hochschulstudium", 2),
    ("Abgeschlossene Hochschulausbildung", 2), ("Akademische Ausbildung", 2), ("Universitätsausbildung", 2),
    ("Vocational training in electronics", 1), ("Bachelor oder Master", 2), ("Masterplan-Erfahrung", None),
    ("Sehr gute Kommunikation", None), ("", None), (None, None),
])
def test_abschluss_stufe(text, stufe):
    assert f.abschluss_stufe(text) == stufe


@pytest.mark.parametrize("text, tage", [
    ("30 Tage Urlaub", 30), ("Wir bieten 28 Urlaubstage", 28), ("Urlaubstage: 32", 32), ("30 days of annual leave", 30),
    ("25 days paid vacation", 25), ("300 Tage Urlaub", None), ("10 Tage Urlaub", None), ("Jahresurlaub von 30 Tagen", 30),
    ("Urlaub nach Absprache", None), ("", None),
])
def test_urlaubstage(text, tage):
    assert f.urlaubstage(text) == tage


@pytest.mark.parametrize("text, ki, erwartet", [
    ("Befristet auf 2 Jahre", None, True), ("Eine unbefristete Stelle", None, False),
    ("Fixed-term contract", None, True), ("Zunächst befristet, dann unbefristet", None, True),
    ("Spannende Aufgaben", None, None), ("Spannende Aufgaben", {"rahmen": ["Befristet auf 2 Jahre"]}, True),
    ("Spannende Aufgaben", {"rahmen": ["Reisen"]}, None),
])
def test_befristet(text, ki, erwartet):
    assert f.befristet(text, ki) is erwartet


def stelle(**kw):
    return {"id": "a", "unternehmen": "Acme", "titel": "Data Analyst", "status": "offen",
            "erstmals_gesehen": vor(10), **kw}


def test_ghost_lange_online_grenze():
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(61)), [], HEUTE) == ["lange_online"]
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(60)), [], HEUTE) == []
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(90), status="geschlossen"), [], HEUTE) == []


def test_ghost_wieder_neu():
    zu = lambda tage, **kw: {"unternehmen": "Acme", "titel": "Data Analyst (m/w/d)", "geschlossen_am": vor(tage), **kw}
    assert f.ghost_gruende(stelle(), [zu(100)], HEUTE) == ["wieder_neu"]
    assert f.ghost_gruende(stelle(), [zu(200)], HEUTE) == []
    assert f.ghost_gruende(stelle(), [zu(100, unternehmen="Andere AG")], HEUTE) == []
    assert f.ghost_gruende(stelle(), [zu(100, titel="Data Engineer")], HEUTE) == []
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(70)), [zu(100)], HEUTE) == ["lange_online", "wieder_neu"]


def test_filterwerte_aus_steckbrief_ki_und_text():
    s = stelle(text="Befristet auf 2 Jahre. 30 Tage Urlaub.", erstmals_gesehen=vor(70),
               steckbrief={"gehalt": gehalt(5000, 6000, "Monat"), "erfahrung_jahre": 3},
               ki={"abschluss": "Master oder Promotion", "fuehrung": "ja", "vertrieb": "kein", "buerotage": 2,
                   "remote_gebiet": "eu", "workation": True, "variabel": None, "vermittler": False,
                   "kundenbranche": ["Bank"], "rahmen": []})
    assert f.filterwerte(s, HEUTE, []) == {
        "f_gehalt_min": 60000, "f_gehalt_max": 72000, "f_erfahrung": 3, "f_abschluss": 3, "f_fuehrung": True,
        "f_vertrieb": "kein", "f_buerotage": 2, "f_remote_gebiet": "eu", "f_workation": True, "f_befristet": True,
        "f_urlaubstage": 30, "f_variabel": None, "f_vermittler": False, "f_kundenbranche": ["Bank"],
        "f_ghost": ["lange_online"]}


def test_filterwerte_ohne_angaben_ist_alles_none():
    r = f.filterwerte(stelle(text=None, steckbrief=None, ki=None), HEUTE, [])
    assert r["f_ghost"] == []
    assert all(v is None for k, v in r.items() if k != "f_ghost") and len(r) == 15


def test_filterwerte_fuehrung_nein_und_leere_kundenbranche():
    r = f.filterwerte(stelle(ki={"fuehrung": "nein", "kundenbranche": [], "rahmen": []}), HEUTE, [])
    assert r["f_fuehrung"] is False and r["f_kundenbranche"] is None


# --- Task 3 ---

def d(id_, ort, erstmals="2026-11-01", firma="Acme", titel="Data Analyst (m/w/d)", **kw):
    return {"id": id_, "unternehmen": firma, "titel": titel, "status": "offen", "erstmals_gesehen": erstmals,
            "staedte": [ort] if ort else [], "remote": False, **kw}


def test_dubletten_gruppe_muenchen_und_berlin():  # Review Focus 3
    r = f.dubletten([d("b", "Berlin"), d("m", "München", erstmals="2026-11-05", titel="Data Analyst")])
    assert r["b"] == {"dublette_von": None, "gruppe_staedte": ["Berlin", "München"], "gruppe_remote": False}
    assert r["m"] == {"dublette_von": "b", "gruppe_staedte": None, "gruppe_remote": False}


def test_dubletten_haupt_ist_frueheste_dann_kleinste_id_und_remote_wird_oder():
    r = f.dubletten([d("z", "Köln"), d("y", "Bonn", remote=True), d("x", "Essen", erstmals="2026-11-02")])
    assert r["y"]["dublette_von"] is None and r["y"]["gruppe_remote"] is True
    assert r["y"]["gruppe_staedte"] == ["Bonn", "Essen", "Köln"]
    assert r["z"]["dublette_von"] == "y" and r["x"]["dublette_von"] == "y"


def test_dubletten_geschlossen_firma_titel_einzeln():
    r = f.dubletten([d("a", "Berlin"), d("b", "Köln", status="geschlossen"), d("c", "Köln", firma="Andere"),
                     d("e", "Köln", titel="Data Engineer"), d("g", "Ulm", titel="")])
    assert all(v == {"dublette_von": None, "gruppe_staedte": None, "gruppe_remote": False} for v in r.values())
    assert set(r) == {"a", "b", "c", "e", "g"}


@pytest.mark.parametrize("werte, erwartet", [
    (["beratung"], None), ([None, "beratung"], None), (["beratung"] * 3 + ["handel"], "beratung"),
    (["beratung", "handel"], None), (["handel", None, "handel"], "handel"), ([], None),
])
def test_geschaeftsmodell(werte, erwartet):
    assert f.geschaeftsmodell(werte) == erwartet


def test_familie_ergaenzen():
    assert f.familie_ergaenzen(["boersennotiert"], [None, {"familienunternehmen": True}]) == ["boersennotiert", "familie"]
    assert f.familie_ergaenzen([], [{"familienunternehmen": None}, None]) == []
    assert f.familie_ergaenzen(["familie"], [{"familienunternehmen": True}]) == ["familie"]
