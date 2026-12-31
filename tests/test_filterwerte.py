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
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(61)), {}, HEUTE) == ["lange_online"]
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(60)), {}, HEUTE) == []
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(90), status="geschlossen"), {}, HEUTE) == []


def test_ghost_wieder_neu():
    index = lambda *z: f.geschlossen_index(z)
    zu = lambda tage, **kw: {"unternehmen": "Acme", "titel": "Data Analyst (m/w/d)", "geschlossen_am": vor(tage), **kw}
    assert f.ghost_gruende(stelle(), index(zu(100)), HEUTE) == ["wieder_neu"]
    assert f.ghost_gruende(stelle(), index(zu(200), zu(100)), HEUTE) == ["wieder_neu"]  # irgendeine Schließung im Fenster reicht
    assert f.ghost_gruende(stelle(titel=""), index(zu(100, titel="(m/w/d)")), HEUTE) == []
    assert f.ghost_gruende(stelle(), index(zu(200)), HEUTE) == []
    assert f.ghost_gruende(stelle(), index(zu(100, unternehmen="Andere AG")), HEUTE) == []
    assert f.ghost_gruende(stelle(), index(zu(100, titel="Data Engineer")), HEUTE) == []
    assert f.ghost_gruende(stelle(erstmals_gesehen=vor(70)), index(zu(100)), HEUTE) == ["lange_online", "wieder_neu"]


def test_aenderungen_normiert_jeden_titel_hoechstens_dreimal(monkeypatch):
    """P201: offen × geschlossen wären hier 90.000 Vergleiche, im echten Bestand eine Milliarde."""
    echt, rufe = f.norm_titel_streng, []
    monkeypatch.setattr(f, "norm_titel_streng", lambda t: rufe.append(t) or echt(t))
    offen = [stelle(id=f"o{i}", titel=f"Analyst {i}") for i in range(300)]
    zu = [{"unternehmen": "Acme", "titel": f"Analyst {i + 299}", "geschlossen_am": vor(5)} for i in range(300)]
    erg = f.aenderungen(offen, zu, HEUTE)
    assert [i for i in erg if "wieder_neu" in erg[i]["f_ghost"]] == ["o299"]
    assert len(rufe) <= 3 * 600


def test_filterwerte_aus_steckbrief_ki_und_text():
    s = stelle(text="Befristet auf 2 Jahre. 30 Tage Urlaub.", erstmals_gesehen=vor(70),
               steckbrief={"gehalt": gehalt(5000, 6000, "Monat"), "erfahrung_jahre": 3},
               ki={"abschluss": "Master oder Promotion", "fuehrung": "ja", "vertrieb": "kein", "buerotage": 2,
                   "remote_gebiet": "eu", "workation": True, "variabel": None, "vermittler": False,
                   "geschaeftsmodell": "beratung", "kundenbranche": ["Bank"], "rahmen": []})
    assert f.filterwerte(s, HEUTE, {}) == {
        "f_gehalt_min": 60000, "f_gehalt_max": 72000, "f_erfahrung": 3, "f_abschluss": 3, "f_fuehrung": True,
        "f_vertrieb": "kein", "f_buerotage": 2, "f_remote_gebiet": "eu", "f_workation": True, "f_befristet": True,
        "f_urlaubstage": 30, "f_variabel": None, "f_vermittler": False, "f_kundenbranche": ["Bank"],
        "f_ghost": ["lange_online"]}


def test_filterwerte_ohne_angaben_ist_alles_none():
    r = f.filterwerte(stelle(text=None, steckbrief=None, ki=None), HEUTE, {})
    assert r["f_ghost"] == []
    assert all(v is None for k, v in r.items() if k != "f_ghost") and len(r) == 15


def test_filterwerte_fuehrung_nein_und_leere_kundenbranche():
    r = f.filterwerte(stelle(ki={"fuehrung": "nein", "kundenbranche": [], "rahmen": []}), HEUTE, {})
    assert r["f_fuehrung"] is False and r["f_kundenbranche"] is None


def test_unveraenderte_stelle_mit_firmenerfahrung_korrigiert_steckbrief_und_level():
    s = stelle(titel="HR Business Partner", text="Mit über 75 Jahren Erfahrung sind wir etabliert. Mehrjährige Berufserfahrung im HR-Bereich.",
               steckbrief={"erfahrung_jahre": 75, "sicherheitsueberpruefung": True}, erfahrungslevel="Lead", f_erfahrung=75)
    patch = f.aenderungen([s], [], HEUTE)[s["id"]]
    assert patch["steckbrief"] == {"erfahrung_jahre": None, "sicherheitsueberpruefung": True}
    assert patch["erfahrungslevel"] == "Mid" and patch["f_erfahrung"] is None
    assert f.aenderungen([{**s, **patch}], [], HEUTE) == {}


def test_kundenbranche_nur_bei_beratung_oder_dienstleister():  # Groq-Probe 03.12.: Sales-Stelle einer Bank mit ["Bank", "Fintech"]
    ki = {"geschaeftsmodell": "finanz", "kundenbranche": ["Bank", "Fintech"], "rahmen": []}
    assert f.filterwerte(stelle(ki=ki), HEUTE, {})["f_kundenbranche"] is None
    assert f.filterwerte(stelle(ki={**ki, "geschaeftsmodell": "dienstleister"}), HEUTE, {})["f_kundenbranche"] == ["Bank", "Fintech"]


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


# --- Task 4: nur Änderungen für den Nachtlauf ---

def offen(id_, titel="Data Analyst", g=None, erstmals=vor(10), **kw):
    return {"id": id_, "unternehmen": "Acme", "titel": titel, "status": "offen", "erstmals_gesehen": erstmals,
            "staedte": ["München"], "remote": False, "erfahrungslevel": "Mid", "steckbrief": {"gehalt": g}, **kw}


def test_aenderungen_nur_abweichende_spalten():
    stellen = [offen("a", g=gehalt(60000, 70000))]
    erste = f.aenderungen(stellen, [], HEUTE)
    assert erste == {"a": {"f_gehalt_min": 60000, "f_gehalt_max": 70000, "f_ghost": [], "gruppe_remote": False}}
    assert set(erste["a"]) <= set(f.SPALTEN)
    stellen[0].update(erste["a"])
    assert f.aenderungen(stellen, [], HEUTE) == {}
    assert f.aenderungen(stellen, [], "2027-02-01") == {"a": {"f_ghost": ["lange_online"]}}  # nur der Ghost-Grund kippt


def test_aenderungen_schaetzung_zaehlt_dubletten_nicht():
    a = offen("a", g=gehalt(60000, 70000), erstmals=vor(20))
    a2 = offen("a2", g=gehalt(60000, 70000), staedte=["Berlin"])  # dieselbe Anzeige in Berlin
    ohne = offen("c", titel="Data Analyst Marketing")
    assert "f_schaetz_quelle" not in f.aenderungen([a, a2, ohne], [], HEUTE)["c"]
    b = offen("b", titel="Data Analyst Finance", g=gehalt(70000, 80000))
    c = f.aenderungen([a, a2, b, ohne], [], HEUTE)["c"]
    assert (c["f_schaetz_min"], c["f_schaetz_max"], c["f_schaetz_quelle"], c["f_schaetz_anzahl"]) == (65000, 75000, "firma", 2)


def test_firmenwerte_wikidata_nur_fuer_nie_gefragte_korrektur_gewinnt():
    leer = {"eigentuemer": None, "geschaeftsmodell": None}
    firmen = [{"name": "Neu", "wikidata_id": "Q1", **leer},
              {"name": "Alt", "wikidata_id": "Q2", **leer, "eigentuemer": ["boersennotiert"]},
              {"name": "Ohne", "wikidata_id": None, **leer},
              {"name": "Korr", "wikidata_id": "Q4", **leer}]
    stellen = [{"unternehmen": "Alt", "ki": {"familienunternehmen": True, "geschaeftsmodell": "handel"}},
               {"unternehmen": "Alt", "ki": {"geschaeftsmodell": "handel"}}, {"unternehmen": "Ohne", "ki": None}]
    wd = {"Q1": [], "Q2": ["konzerntochter"], "Q4": ["oeffentlich"]}
    r = f.firmenwerte(firmen, stellen, wd, {"Korr": {"eigentuemer": ["familie"], "geschaeftsmodell": "beratung"}})
    assert r == {"Neu": {"eigentuemer": []},  # Wikidata gefragt, belegt keine Art
                 "Alt": {"eigentuemer": ["boersennotiert", "familie"], "geschaeftsmodell": "handel"},  # Q2 nicht neu gefragt
                 "Korr": {"eigentuemer": ["familie"], "geschaeftsmodell": "beratung"}}  # "Ohne": kein Beleg, bleibt null


def test_filterwerte_aus_abschnitten():
    s = stelle(text=None, abschnitte=[{"titel": "Wir bieten", "punkte": ["30 Tage Urlaub"]}])
    assert f.filterwerte(s, HEUTE, {})["f_urlaubstage"] == 30


def test_filterwerte_ohne_inhalt_behaelt():
    s = stelle(text=None, abschnitte=None, f_urlaubstage=28, f_befristet=True, f_erfahrung=3, erfahrungslevel="Mid",
               steckbrief={"erfahrung_jahre": f.MAX_ERFAHRUNGSJAHRE + 1})
    patch = f.aenderungen([s], [], HEUTE).get(s["id"], {})
    assert not {"f_urlaubstage", "f_befristet", "f_erfahrung", "steckbrief", "erfahrungslevel"} & set(patch)

# --- Studium per Textregel (Q1143–Q1145) ---

_FUELL = " Wir freuen uns auf deine Bewerbung im Team." * 6  # unter 200 Zeichen urteilt die Regel nicht


@pytest.mark.parametrize("titel, text, erwartet", [
    ("Buchhalter", "Abgeschlossene kaufmännische Ausbildung.", "nein"),
    ("Kaufmann", "Kaufmaennische Berufsausbildung und erste Erfahrung.", "nein"),
    ("Technician", "Completed vocational training as a mechatronics technician.", "nein"),
    ("Anlagenbediener", "Ausbildung als Industriemechaniker.", "nein"),
    ("Bankberater", "Du verfügst über eine abgeschlossene Bankausbildung.", "nein"),
    ("Data Analyst", "Abgeschlossenes Studium der Informatik.", "ja"),
    ("Specialist", "University degree in chemistry.", "ja"),
    ("Analyst", "Bachelor’s or Master’s degree in a relevant discipline.", "ja"),
    ("Controller", "Abgeschlossenes Studium oder kaufmännische Ausbildung.", None),
    ("Spezialist Betrugsabwehr", "Volljurist oder abgeschlossene Ausbildung im Versicherungswesen.", None),
    ("Coordinator", "Completed apprenticeship as a carpenter or studies in logistics.", None),
    ("Oberarzt Neurochirurgie", "Ausbildung der Assistenzärzte. Abgeschlossene Facharztausbildung.", None),
    ("Field Service Engineer", "Abgeschlossene technische Ausbildung.", None),  # akademischer Titel schützt
    ("Regionalleiter", "Gehalt auf Grundlage der Berufserfahrung, der Ausbildung und der Qualifikation.", None),
    ("Sales Executive", "Conditions may apply for roles in vocational training.", None),
    ("Trainer", "Angebote zur Aus- und Weiterbildung.", None),
    ("Client Support", "We place a high degree of value in our people.", None),
    ("Lagerhelfer", "Kurse an der Volkshochschule.", None),
    ("Support", "Clean master data in the ERP system.", None),
    # Q1145: gleichwertige Alternative bleibt für die KI
    ("Einkaufsspezialist", "Abgeschlossene kaufmännische Ausbildung oder vergleichbare Qualifikation.", None),
    ("IT Support", "Abgeschlossene Ausbildung im IT-Bereich oder ein vergleichbarer Abschluss.", None),
    ("Operator", "Erfolgreich eine Ausbildung zum Kaufmann für Spedition oder vergleichbar abgeschlossen.", None),
    ("Metallbauer", "Ausbildung als Metallbauer, Schlosser oder vergleichbarer Beruf.", None),
    ("Leitung Cash Management", "Ausbildung zum Bankkaufmann oder eine vergleichbare Aus- bzw. Weiterbildung.", None),
    # Funde der unabhängigen Prüfung an echten Anzeigen (31.12.2026)
    ("Personalreferent", "Einen Studienabschluss mit dem Schwerpunkt Personal oder eine abgeschlossene kaufmännische Ausbildung.", None),
    ("IT-Spezialist", "Ausbildung als Techniker, Meister oder Ingenieur.", None),
    ("Bauleiter", "Abgeschlossene Berufsausbildung. Dipl.-Ing., Bautechniker, Meister.", None),
    ("Erzieher", "Abgeschlossene Ausbildung als Erzieher:in, Kindheitspädagogin, Sozialpädagogin.", None),
    ("Logopäde", "Abgeschlossene Ausbildung als Logopäde oder Sprachheilpädagoge.", None),
    ("Lehrkraft im Bildungszentrum", "Stützlehrkraft im Rahmen einer Berufsausbildung.", None),
    ("Fachkraft für Arbeitssicherheit", "Ausbildung zur Fachkraft für Arbeitssicherheit gemäß § 7 ASiG.", None),
    ("Erzieher", "Abgeschlossene Ausbildung als Erzieher, sozialpädagogische Erfahrung.", "nein"),
])
def test_studium_regel(titel, text, erwartet):
    assert f.studium_regel(titel, text + _FUELL) == erwartet


@pytest.mark.parametrize("text", [None, "", "Abgeschlossene kaufmännische Ausbildung."])
def test_studium_regel_ohne_oder_mit_sehr_kurzem_text(text):
    assert f.studium_regel("Buchhalter", text) is None


NUR_AUSBILDUNG, STUDIUM = "Abgeschlossene kaufmännische Ausbildung." + _FUELL, "Abgeschlossenes Studium der Informatik." + _FUELL


def test_aenderungen_setzt_studium_nur_ohne_ki_ergebnis():
    stellen = [stelle(id="regel", text=NUR_AUSBILDUNG), stelle(id="ja", titel="B", text=STUDIUM),
               stelle(id="ki", titel="C", text=NUR_AUSBILDUNG, studium="unklar", ki={"rahmen": []})]
    erg = f.aenderungen(stellen, [], HEUTE)
    assert erg["regel"]["studium"] == "nein" and erg["ja"]["studium"] == "ja" and "studium" not in erg["ki"]


def test_aenderungen_studium_folgt_dem_text_und_bleibt_ohne_text():
    alt = lambda **kw: f.aenderungen([stelle(**kw)], [], HEUTE)["a"]
    assert alt(studium="ja", text="Nichts zum Abschluss." + _FUELL)["studium"] is None  # Anzeige wurde geändert
    assert "studium" not in alt(studium="ja", text=STUDIUM)
    assert "studium" not in alt(studium="ja", text=None, abschnitte=None)  # vom Platzwart gekürzt
    assert "studium" not in alt(studium="nein", text=STUDIUM)  # „nein“ der Titel-Vorprüfung bleibt
    assert "studium" not in alt(studium="unklar", text=NUR_AUSBILDUNG)  # kommt nur von der KI


def test_aenderungen_hoechstens_so_viele_nein_je_lauf(monkeypatch):
    monkeypatch.setattr(f, "STUDIUM_NEIN_JE_LAUF", 2)
    stellen = [stelle(id=f"s{i}", titel=f"Kaufmann {i}", text=NUR_AUSBILDUNG) for i in range(4)]
    erste = f.aenderungen(stellen, [], HEUTE)
    nein = {i for i in erste if erste[i].get("studium") == "nein"}
    assert len(nein) == 2
    for s in stellen:
        s.update(erste.get(s["id"], {}))
    zweite = f.aenderungen(stellen, [], HEUTE)
    assert {i: p["studium"] for i, p in zweite.items()} == {i: "nein" for i in {"s0", "s1", "s2", "s3"} - nein}


def test_aenderungen_erste_portion_nicht_nach_firma_sortiert(monkeypatch):
    monkeypatch.setattr(f, "STUDIUM_NEIN_JE_LAUF", 20)
    stellen = [stelle(id=f"{firma}:{i}", titel=f"Kaufmann {i}", text=NUR_AUSBILDUNG) for firma in "ABCD" for i in range(20)]
    erg = f.aenderungen(stellen, [], HEUTE)
    assert {i[0] for i in erg if erg[i].get("studium") == "nein"} == set("ABCD")  # sonst sagt die Stichprobe nichts über die übrigen Firmen
