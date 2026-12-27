"""JobPosting ohne lesbares Ortsfeld: „Ort fehlt“ ist nicht „Ausland“ (27.12.2026, 119 aktive Firmen ohne eine Stelle)."""
import pytest

from scraper import db, run
from scraper.ats import sitemap
from scraper.filter import relevant_fuer_firma
from tests.fakedb import FakeDB

FIRMA = {"name": "Muster AG", "hauptsitz": "Neutraubling", "careers_url": "https://career.muster.example"}
DE_TEXT = "Ihre Aufgaben und Ihr Profil: Bewerbung oder Rückfrage an uns. Wir bieten viel. " * 5
EN_TEXT = "Your tasks and your profile, please apply with us today. " * 6


def seite(kopf="", text=DE_TEXT, titel="Ingenieur Regelungstechnik (m/w/d)", lang="de-DE"):
    return (f'<html lang="{lang}"><body><div itemscope itemtype="http://schema.org/JobPosting">'
            f'<h1><span itemprop="title">{titel}</span></h1>{kopf}'
            f'<span itemprop="description">{text}</span></div></body></html>')


def lies(html, pfad="4711"):
    return sitemap._stelle(html, f"https://career.muster.example/job/{pfad}/123/", "123", "2026-12-28")


@pytest.mark.parametrize("html, pfad, ort", [
    (seite('<meta itemprop="streetAddress" content="Neutraubling, DE, 93073">'), "x", "Neutraubling, DE, 93073"),
    (seite('<span class="jobGeoLocation">München, DE, 80995</span>'), "x", "München, DE, 80995"),
    (seite(), "M%C3%BCnchen-Ingenieur-%28mwd%29-BY-80995", "München"),
    (seite(), "Hintertupfing-Ingenieur-%28mwd%29-BY-93073", "Deutschland"),
    (seite(titel="Ingenieur in Hamburg"), "x", "Hamburg"),
])
def test_ort_aus_ersatzquelle(html, pfad, ort):
    s = lies(html, pfad)
    assert s["ort"] == ort and "ort_unbekannt" not in s
    assert relevant_fuer_firma(s, FIRMA) == (True, "")


def test_deutscher_ort_schlaegt_unlesbare_strasse():
    s = lies(seite('<meta itemprop="streetAddress" content="Industriestr. 1"><span class="jobGeoLocation">München, DE</span>'))
    assert s["ort"] == "München, DE"


@pytest.mark.parametrize("kopf, pfad", [
    ('<meta itemprop="streetAddress" content="Shanghai, CN, 200000">', "x"),
    ('<span class="jobGeoLocation">Milano, IT, 20121</span>', "x"),
    ("", "US-Boston-Engineer-MA-02139"),
])
def test_ausland_bleibt_ausland_auch_bei_deutschem_sitz(kopf, pfad):
    s = lies(seite(kopf, EN_TEXT, "Control Engineer", "en-US"), pfad)
    assert relevant_fuer_firma(s, FIRMA) == (False, "Ausland")


def test_ohne_jeden_ort_zaehlt_der_deutsche_anzeigentext_nicht_die_seitensprache():
    s = lies(seite())
    assert s["ort"] == "" and s["ort_unbekannt"] is True
    assert relevant_fuer_firma(s, FIRMA) == (True, "ort unbekannt, deutsch")
    # englischer Text auf deutsch eingestellter Seite: könnte überall sein, bleibt draußen
    assert relevant_fuer_firma(lies(seite(text=EN_TEXT)), FIRMA) == (False, "Ausland")


def test_vorhandener_ort_bleibt_unveraendert():
    s = lies(seite('<meta itemprop="addressLocality" content="Lyon"><meta itemprop="addressCountry" content="FR">'), "München-Titel")
    assert s["ort"] == "Lyon, FR" and "sprache" not in s


def test_strassenfeld_nur_ohne_ort_sonst_falsche_arbeitsorte():
    s = lies(seite('<meta itemprop="addressLocality" content="München"><meta itemprop="streetAddress" content="München, DE, 80995">'))
    assert s["ort"] == "München" and s["arbeitsorte"] == []


@pytest.fixture
def lauf(monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr(db, "_req", fake)
    monkeypatch.setattr(db, "_deutsch", None)
    monkeypatch.setattr(db, "_verworfene", True)
    gesehen = []

    def adapter(_, bekannte, verworfen):
        gesehen.append("alt" in verworfen)
        return []
    monkeypatch.setattr(run, "ADAPTER", {"sitemap": adapter})
    f = {**FIRMA, "ats_typ": "sitemap", "ats_id": "x"}
    return fake, gesehen, lambda heute: run._firma(f, heute)


def test_firma_ohne_stellen_vergisst_alte_sperren_einmal(lauf):
    fake, gesehen, starte = lauf
    db.merke_verworfene("Muster AG", ["alt"], "2026-12-10")
    db.merke_verworfene("Andere", ["alt"], "2026-12-10")
    assert not starte("2026-12-28")["fehler"]
    db.merke_verworfene("Muster AG", ["alt"], "2026-12-28")
    assert not starte("2026-12-29")["fehler"]
    assert gesehen == [False, True]
    assert {z["firma"] for z in fake.t["verworfene_seiten"].values()} == {"Muster AG", "Andere"}


def test_firma_mit_stellen_behaelt_ihre_sperren(lauf, monkeypatch):
    _, gesehen, starte = lauf
    monkeypatch.setattr(db, "lade_offene", lambda name: [name + ":1"])
    db.merke_verworfene("Muster AG", ["alt"], "2026-12-10")
    starte("2026-12-28")
    assert gesehen == [True]


def test_bericht_nennt_beispielorte_verworfener_stellen(lauf, monkeypatch):
    _, _, starte = lauf
    s = [{"ext_id": str(i), "titel": "Engineer", "ort": o, "remote": False, "url": "https://x.example", "beschreibung_kurz": "",
          "text": "t", "abteilung": "", "arbeitsmodell": "", "vertragsart": ""} for i, o in enumerate(["", "", "Lyon, FR", "Rom", "Oslo", "Wien"])]
    monkeypatch.setattr(run, "ADAPTER", {"sitemap": lambda *a, **k: s})
    assert starte("2026-12-28")["ausland_orte"] == ["(leer)", "Lyon, FR", "Rom"]


@pytest.mark.parametrize("titel", ['["Laborleiter (m/w/d)"]', '{"name": "Laborleiter"}', "null", "7"])
def test_titel_ist_kein_text_dann_rueckfall_statt_absturz(titel):
    # Einrichtung 27.12.2026: eine Firma mit 20 × AttributeError; ohne Texttitel zählt die sichtbare Überschrift
    html = f'<script type="application/ld+json">{{"@type": "JobPosting", "title": {titel}}}</script>'
    with pytest.raises(sitemap.KeinJobPosting):
        sitemap._stelle(html, "https://career.muster.example/job/x/1/", "1", "2026-12-28")
