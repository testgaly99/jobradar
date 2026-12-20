"""Eightfold-Adapter (Plan 2026-12-18 Task 2): öffentliche Suchschnittstelle, nur Attrappen, kein Netz."""
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from scraper import http
from scraper.ats import ADAPTER, eightfold, sitemap

BASIS = "https://apply.portal.example"
ATS_ID = BASIS + "#firma.example"
SUCHE = json.loads((Path(__file__).parent / "fixtures" / "eightfold_suche.json").read_text(encoding="utf-8"))

DETAIL = """<html><head><script type="application/ld+json">{"@context": "https://schema.org", "@type": "JobPosting",
"title": "%s", "description": "<p>Aufgaben: Erfundene Aufgabe.</p><p>Profil: Erfundenes Profil.</p>",
"jobLocation": [{"@type": "Place", "address": {"addressLocality": "Beispielstadt", "addressCountry": "DE"}}]}</script>
</head></html>"""


def position(i, **kw):
    p = dict(SUCHE["data"]["positions"][0])
    p.update(id=2000000000 + i, displayJobId=f"T-{i}", name=f"Ingenieur {i} (m/w/d)",
             positionUrl=f"/careers/job/{2000000000 + i}")
    p.update(kw)
    return p


class Antwort:
    def __init__(self, daten=None, status=200, text=""):
        self._daten, self.status_code, self.text = daten, status, text
        self.content, self.headers = text.encode(), {"content-type": "text/html; charset=utf-8"}

    def json(self):
        return self._daten

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code), response=self)


class Portal:
    def __init__(self, positionen, count=None, seite=10, such_status=None, detail_status=200):
        self.pos, self.count, self.seite = positionen, count, seite
        self.such_status, self.detail_status = such_status or {}, detail_status
        self.suchen, self.details = [], []

    def hole(self, url, pruefe=None):
        t = urlsplit(url)
        if t.path == "/api/pcsx/search":
            q = {k: v[0] for k, v in parse_qs(t.query, keep_blank_values=True).items()}
            assert q["domain"] == "firma.example" and q["location"] == "Germany" and q["query"] == ""
            self.suchen.append(int(q["start"]))
            if (status := self.such_status.get(int(q["start"]))):
                Antwort(status=status).raise_for_status()
            teil = self.pos[int(q["start"]):int(q["start"]) + self.seite]
            count = len(self.pos) if self.count is None else self.count
            return Antwort({"status": 200, "data": {"count": count, "positions": teil}})
        self.details.append(url)
        if self.detail_status != 200:
            Antwort(status=self.detail_status).raise_for_status()
        p = next(p for p in self.pos if url == BASIS + p["positionUrl"])
        return Antwort(text=DETAIL % p["name"])


@pytest.fixture
def portal(monkeypatch):
    def bauen(*args, **kw):
        p = Portal(*args, **kw)
        monkeypatch.setattr(http, "hole", p.hole)
        return p
    return bauen


def test_registriert():
    assert ADAPTER["eightfold"] is eightfold.hole_stellen


def test_fixture_hat_die_felder_der_probe():
    p = SUCHE["data"]["positions"][0]
    assert {"id", "displayJobId", "name", "locations", "positionUrl"} <= set(p) and SUCHE["data"]["count"] == 2


def test_blaettert_bis_gesamtzahl(portal):
    p = portal([position(i) for i in range(25)])
    stellen = eightfold.hole_stellen(ATS_ID)
    assert p.suchen == [0, 10, 20]
    assert len([s for s in stellen if "titel" in s]) == 25 and not [s for s in stellen if "uebersprungen" in s]
    s = stellen[0]
    assert s["url"] == BASIS + "/careers/job/2000000000" and "Erfundene Aufgabe" in s["text"] and s["abschnitte"]


def test_bekannte_stelle_ohne_detailabruf(portal):
    p = portal([position(1), position(2)])
    bekannt = sitemap._ext_id(BASIS + "/careers/job/2000000001")
    stellen = eightfold.hole_stellen(ATS_ID, bekannte=frozenset({bekannt}))
    assert {"ext_id": bekannt, "unveraendert": True} in stellen
    assert p.details == [BASIS + "/careers/job/2000000002"]


def test_titelvorfilter_laedt_keine_detailseite(portal):
    p = portal([position(1, name="Reinigungskraft Kantine")])
    assert eightfold.hole_stellen(ATS_ID) == [] and not p.details


def test_429_beim_blaettern_unvollstaendig(portal):
    p = portal([position(i) for i in range(25)], such_status={10: 429})
    stellen = eightfold.hole_stellen(ATS_ID)
    assert {"uebersprungen": "unvollstaendig"} in stellen and {"uebersprungen": "vertagt"} in stellen
    assert not p.details and not [s for s in stellen if "titel" in s]  # nach Listen-429 keine Detailabrufe


def test_weniger_als_gesamtzahl_ist_unvollstaendig(portal):
    portal([position(i) for i in range(5)], count=7)
    assert {"uebersprungen": "unvollstaendig"} in eightfold.hole_stellen(ATS_ID)


def test_429_bei_detail_vertagt(portal):
    portal([position(1), position(2)], detail_status=429)
    assert eightfold.hole_stellen(ATS_ID) == [{"uebersprungen": "vertagt"}]


def test_detail_404_ueberspringt_nur_diese_stelle(portal):
    portal([position(1)], detail_status=404)
    assert eightfold.hole_stellen(ATS_ID) == []


def test_robots_verbot_wird_nicht_verschluckt(monkeypatch):
    def verboten(url, pruefe=None):
        raise http.VerbotenDurchRobots("robots.txt")
    monkeypatch.setattr(http, "hole", verboten)
    with pytest.raises(http.VerbotenDurchRobots):
        eightfold.hole_stellen(ATS_ID)


def test_notbremse_max_seiten(portal, monkeypatch):
    monkeypatch.setattr(eightfold, "MAX_SEITEN", 2)
    p = portal([position(i) for i in range(30)])
    assert {"uebersprungen": "unvollstaendig"} in eightfold.hole_stellen(ATS_ID)
    assert p.suchen == [0, 10]


@pytest.mark.parametrize("ats_id", ["", "https://apply.portal.example", "#firma.example", "kein-url#firma.example"])
def test_ungueltige_kennung(ats_id):
    with pytest.raises(ValueError):
        eightfold.hole_stellen(ats_id)


def test_max_neu_begrenzt_detailabrufe(portal, monkeypatch):
    monkeypatch.setattr(sitemap, "MAX_NEU", 3)
    p = portal([position(i) for i in range(8)])
    stellen = eightfold.hole_stellen(ATS_ID)
    assert len(p.details) == 3 and {"uebersprungen": "vertagt"} in stellen
    assert {"uebersprungen": "unvollstaendig"} not in stellen


@pytest.mark.parametrize("url", ["//fremd.example/careers/job/1", "https://fremd.example/x", "@fremd.example/x", "careers/job/1"])
def test_position_url_nur_pfad_auf_eigenem_host(portal, url):
    p = portal([position(1, positionUrl=url)])
    assert eightfold.hole_stellen(ATS_ID) == [{"uebersprungen": "unvollstaendig"}] and not p.details  # nichts geschlossen


def test_gesamtzahl_nimmt_das_maximum(portal, monkeypatch):
    p = portal([position(i) for i in range(25)])
    orig = p.hole

    def hole(url, pruefe=None):
        a = orig(url, pruefe)
        if "start=10" in url:
            a._daten["data"]["count"] = 2  # eine spätere Seite meldet eine kleinere Zahl
        return a
    monkeypatch.setattr(http, "hole", hole)
    stellen = eightfold.hole_stellen(ATS_ID)
    assert p.suchen == [0, 10, 20] and len([s for s in stellen if "titel" in s]) == 25


def bekannte(n):
    return frozenset(sitemap._ext_id(f"{BASIS}/careers/job/{3000000000 + i}") for i in range(n))


def test_schutz_leere_antwort_bei_vielen_bekannten(portal):
    p = portal([], count=0)
    with pytest.raises(LookupError):
        eightfold.hole_stellen(ATS_ID, bekannte=bekannte(8))
    assert not p.details


def test_schutz_andere_adressform_bei_vielen_bekannten(portal):
    portal([position(i) for i in range(3)])  # positionUrl-Form passt zu keiner bekannten ext_id
    with pytest.raises(LookupError) as e:
        eightfold.hole_stellen(ATS_ID, bekannte=bekannte(8))
    assert "8" in str(e.value) and "Erfundene" not in str(e.value)


def test_wenige_bekannte_duerfen_verschwinden(portal):
    portal([], count=0)
    assert eightfold.hole_stellen(ATS_ID, bekannte=bekannte(3)) == []


def test_ein_wiedererkannter_genuegt(portal):
    portal([position(i) for i in range(2)])
    bek = bekannte(7) | {sitemap._ext_id(BASIS + "/careers/job/2000000000")}
    stellen = eightfold.hole_stellen(ATS_ID, bekannte=bek)
    assert {"ext_id": sitemap._ext_id(BASIS + "/careers/job/2000000000"), "unveraendert": True} in stellen


def test_ungueltige_position_verschiebt_blaettern_nicht(portal):
    pos = [position(i) for i in range(25)]
    pos[3] = position(3, positionUrl="https://fremd.example/x")
    p = portal(pos)
    stellen = eightfold.hole_stellen(ATS_ID)
    assert p.suchen == [0, 10, 20, 25]  # Versatz zählt alle gelieferten Einträge, auch übersprungene
    assert {"uebersprungen": "unvollstaendig"} in stellen and len([s for s in stellen if "titel" in s]) == 24


def test_429_bei_vielen_bekannten_kein_schutzfehler(portal):
    p = portal([position(i) for i in range(25)], such_status={0: 429})
    stellen = eightfold.hole_stellen(ATS_ID, bekannte=bekannte(8))  # kein LookupError: „unvollstaendig“ schützt schon
    assert {"uebersprungen": "unvollstaendig"} in stellen and {"uebersprungen": "vertagt"} in stellen and not p.details
