"""Feste Beispiele in beide Richtungen (Q1134). Jede gemeldete falsche Stelle kommt zuerst als Zeile in die CSV, dann wird die Regel geändert."""
import csv
from pathlib import Path

import pytest

from scraper.filter import relevant_fuer_firma
from scraper.ortsbeleg import mit_ort, orte_aus

DE = "Du verantwortest die Planung und arbeitest für ein Team, das wir gerade aufbauen und mit dem wir wachsen. " * 5
EN = "You will lead the planning and work with teams across the region to deliver complex projects. " * 5
ORTE = orte_aus({o: (50.0, 9.0) for o in ("idstein", "wildau", "norderstedt", "cuxhaven", "göppingen", "teutschenthal", "heidelberg", "bobenheim-roxheim",
                                 "wiesmoor", "tostedt", "nagold", "schaffhausen", "halle", "deutsch", "brunn", "baden", "landsberg am lech",
                                 "leverkusen", "bayreuth", "bremerhaven", "dortmund", "berlin", "aachen", "zeven", "henstedt-ulzburg", "buchen", "prag",
                                 "dillenburg, lkr. lahn-dill-kreis", "bühl, lkr. rastatt", "stelle, lkr. harburg", "lage, lkr. lippe",
                                 "ohne, lkr. grafschaft bentheim", "salzburg, lkr. westerwaldkreis",
                                 "hannover", "stein, lkr. plön", "bergen, lkr. celle", "langenwang", "riederich", "lörrach")})

with open(Path(__file__).parent / "fixtures" / "orte_beispiele.csv", encoding="utf-8", newline="") as f:
    BEISPIELE = list(csv.DictReader(f, delimiter=";"))


def _stelle(z):
    s = {"titel": z["titel"], "ort": z["ort"], "remote": z["remote"] == "ja", "url": "https://jobs.muster.example" + z["url"], "sprache": z["sprache"],
         "text": DE if z["textsprache"] == "de" else EN, "abschnitte": [{"titel": "Über die Stelle", "punkte": z["kopfzeilen"].split("|") if z["kopfzeilen"] else []}]}
    return s if z["ort"] else {**s, "ort_unbekannt": True}


def _urteil(z, orte):
    firma = {"hauptsitz": z["hauptsitz"], "careers_url": "https://jobs.muster.example"}
    s = mit_ort(_stelle(z), firma, orte)
    return relevant_fuer_firma(s, firma, orte), s["ort"]


@pytest.mark.parametrize("z", BEISPIELE, ids=lambda z: f"{z['erwartet']}: {z['titel'][:40]}")
def test_beispiele(z):
    (bleibt, grund), ort = _urteil(z, ORTE)
    assert (bleibt, grund if not bleibt else "") == ((True, "") if z["erwartet"] == "behalten" else (False, "Ausland")), ort
    if z["erwartet"] == "behalten":
        assert ort == z["ort_danach"]


def test_orte_aus_ergaenzt_kurznamen_und_streicht_auslandsstaedte():
    a, b, c = (48.7, 9.6), (48.2, 11.6), (48.1, 12.6)
    orte = orte_aus({"göppingen, lkr. göppingen": a, "garching": b, "garching, lkr. altötting": c, "rom, lkr. parchim": c, "prag": c, "deutsch": c})
    assert (orte["göppingen"], orte["garching"]) == (a, b) and not {"rom", "prag", "deutsch"} & set(orte)


def test_orte_aus_streicht_haltestellen_im_ausland():
    # Das Verzeichnis entsteht aus Haltestellen, auch von Fernbussen und jenseits der Grenze (246 Orte außerhalb des Kartenausschnitts)
    orte = orte_aus({"warsaw": (52.23, 20.99), "poznan": (52.4, 16.91), "maastricht": (50.8, 5.7), "enschede": (52.22, 6.89), "szczecin": (53.51, 14.72),
                     "görlitz": (51.15, 14.99), "selfkant": (51.02, 5.88), "oberstdorf": (47.41, 10.28), "list, lkr. nordfriesland": (55.02, 8.43)})
    assert set(orte) == {"görlitz", "selfkant", "oberstdorf", "list", "list, lkr. nordfriesland"}


def test_sammlung_deckt_beide_richtungen():
    arten = [z["erwartet"] for z in BEISPIELE]
    assert min(arten.count("behalten"), arten.count("ausland")) >= 25 and set(arten) == {"behalten", "ausland"}


def test_ohne_verzeichnis_kein_ort_ergaenzt():
    nach = {z["titel"]: _urteil(z, {}) for z in BEISPIELE}
    assert nach["Tourismuskauffrau (m/w/d) für unser DERPART Reisebüro"] == ((True, "ort unbekannt, deutsch"), "")
    assert nach["Laborant:in EFZ Biologie 2027"][0] == (False, "Ausland")
    assert nach["Associate Clinical Consultant"] == ((True, ""), "Deutschland")


def test_eingabe_bleibt_unveraendert_und_kaputte_abschnitte_stoeren_nicht():
    s = {"titel": "Analyst", "ort": "", "remote": False, "url": None, "text": None, "abschnitte": [None, {"titel": None, "punkte": None}, "x"]}
    kopie = dict(s)
    assert mit_ort(s, {}, ORTE) == kopie and s == kopie
