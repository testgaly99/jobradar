"""Lever: Postings-API, Erkennung, Einrichtung (alle Daten erfunden, kein Netz)."""
import time
from datetime import date

import pytest

from scraper import db, einrichtung as e, http, uebernahme
from scraper.ats import ADAPTER, lever
from scraper.ats_erkennung import erkenne_portal
from scraper.filter import ist_relevant

UUID = "0a902372-6643-46d6-a293-0da10653e0a1"
STELLE = {"id": UUID, "text": " Senior Product Manager ", "country": "DE", "workplaceType": "hybrid",
          "categories": {"location": "Berlin", "allLocations": ["Berlin", "Paris"], "commitment": "Full-time", "department": "Product", "team": "Core"},
          "description": "<div><h3>Über uns</h3><p>Wir bauen Dinge.</p></div>", "additional": "<p>Wir freuen uns.</p>",
          "lists": [{"text": "Dein Profil", "content": "<li>Fünf Jahre Erfahrung</li><li>Deutsch C1</li>"}],
          "hostedUrl": f"https://jobs.lever.co/Beispiel/{UUID}"}


def _hole(monkeypatch, daten):
    urls = []
    monkeypatch.setattr(http, "hole", lambda u: urls.append(u) or type("A", (), {"json": lambda self: daten})())
    return lever.hole_stellen("Beispiel"), urls


def test_stelle_vollstaendig(monkeypatch):
    (s,), urls = _hole(monkeypatch, [STELLE])
    assert urls == ["https://api.lever.co/v0/postings/Beispiel?mode=json"]
    assert (s["ext_id"], s["titel"], s["ort"], s["remote"], s["url"]) == (UUID, "Senior Product Manager", "Berlin, Paris, DE", False, STELLE["hostedUrl"])
    assert (s["abteilung"], s["arbeitsmodell"], s["vertragsart"]) == ("Product", "Hybrid", "Vollzeit")
    assert "Deutsch C1" in s["text"] and "Wir freuen uns" in s["text"] and s["text"].startswith(s["beschreibung_kurz"])
    assert {"titel": "Dein Profil", "punkte": ["Fünf Jahre Erfahrung", "Deutsch C1"]} in s["abschnitte"]
    assert s["abschnitte"][-1] == {"titel": "Weitere Informationen", "punkte": ["Wir freuen uns."]}
    assert ist_relevant(s["titel"], s["ort"], s["remote"])[0]


def test_fehlende_angaben_und_kaputte_eintraege(monkeypatch):
    stellen, _ = _hole(monkeypatch, [{"id": "x", "text": "Analyst", "categories": None, "workplaceType": "remote", "country": None}, "kaputt"])
    assert stellen[0]["ort"] == "" and stellen[0]["remote"] is True and stellen[0]["vertragsart"] == ""
    assert stellen[1] == {"uebersprungen": "kein Objekt"}
    with pytest.raises(ValueError):  # Fehlerobjekt statt Liste darf nie „0 Stellen“ heißen (sonst schlössen alle Stellen)
        _hole(monkeypatch, {"ok": False, "error": "Document not found"})


@pytest.mark.parametrize("pfad", ["", "/", f"/{UUID}", f"/{UUID}/apply"])
def test_erkennung(pfad):
    k = erkenne_portal("https://jobs.lever.co/Beispiel" + pfad).kandidat
    assert (k.ats_typ, k.ats_id) == ("lever", "Beispiel")


@pytest.mark.parametrize("url", ["https://jobs.lever.co/", "https://jobs.lever.co/a/b/c", "https://jobs.eu.lever.co/beispiel", "https://www.lever.co/beispiel"])
def test_keine_erkennung(url):
    assert erkenne_portal(url).status == "nicht_erkannt"


def test_link_auf_lever_ist_ein_portal_nicht_zwei():
    seite = type("S", (), {"text": '<a href="https://jobs.lever.co/Beispiel">Jobs</a>', "url": "https://www.beispiel.example", "content": b""})()

    def holen(u, **kw):
        if u == "https://www.beispiel.example":
            return seite
        raise http.requests.ConnectionError("kein Netz im Test")
    r = e.richte_ein({"name": "Beispiel", "website": "https://www.beispiel.example"}, holen=holen,
                     adapter={"lever": lambda i: [{"titel": "Product Manager", "ort": "Berlin", "remote": False}]})
    assert (r["status"], r["ats_typ"], r["ats_id"]) == ("aktiv", "lever", "Beispiel")
    assert "diagnose" not in r


def test_unbekannter_diagnosewert_erreicht_die_datenbank_nie():
    seite = type("S", (), {"text": '<iframe src="https://jobs.lever.co/Beispiel"></iframe>', "url": "https://www.beispiel.example", "content": b""})()
    s = e._suche("https://www.beispiel.example", lambda u, **kw: seite, e._Robots(lambda u: seite), budget=1)
    assert s["diagnose"] != "anbieter_lever"  # Check in Migration 040 kennt den Wert nicht


LEVER = {"name": "L", "status": "portal_nicht_unterstuetzt", "status_grund": "lever", "careers_url": "https://jobs.lever.co/Beispiel"}


def test_oeffentliche_firma_mit_jetzt_lesbarem_portal_ist_sofort_faellig():
    heute = date(2026, 12, 27)
    stand = {"datum": "2026-12-27", "suche": e.SUCHVERSION}
    assert e.faellig(LEVER, stand, heute)
    assert not e.faellig(dict(LEVER, careers_url="https://jobs.eu.lever.co/beispiel"), stand, heute)  # sonst jede Nacht erneut
    assert not e.faellig(dict(LEVER, careers_url="https://x.wd3.myworkdayjobs.com/y", status_grund="workday"), stand, heute)


@pytest.mark.parametrize("nur_neue", [True, False])
def test_private_firma_mit_jetzt_lesbarem_portal_kommt_dran(monkeypatch, nur_neue):
    workday = dict(LEVER, name="W", status_grund="workday", careers_url="https://x.wd3.myworkdayjobs.com/y")
    monkeypatch.setattr(db, "db_firmen", lambda status=None: [dict(LEVER), workday] if status == "portal_nicht_unterstuetzt" else [])
    monkeypatch.setattr(db, "listen_je_firma", lambda: {})
    monkeypatch.setattr(db, "herkunft_da", lambda: False)
    gespeichert = []
    monkeypatch.setattr(db, "setze_einrichtung", lambda n, f: gespeichert.append((n, f["status"])))
    monkeypatch.setattr(e, "richte_ein", lambda f: dict(f, status="aktiv"))
    e._db_firmen(time.monotonic(), 1000, nur_neue, finden=lambda n: {}, heute=date(2026, 12, 27))
    assert gespeichert == [("L", "aktiv")]


def test_uebernahme_laesst_lever_zu():
    assert ADAPTER["lever"] is lever.hole_stellen
    assert uebernahme._ats_erlaubt({"ats_typ": "lever", "ats_id": "Beispiel"})
    assert not uebernahme._ats_erlaubt({"ats_typ": "lever", "ats_id": "a/b"})
