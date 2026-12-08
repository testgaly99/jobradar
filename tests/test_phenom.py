"""Phenom-Adapter (Plan 2026-12-06 Task 2): Länderfilter der öffentlichen Suchseite, nur Attrappen, kein Netz."""
import json

import pytest
import requests

from scraper import http
from scraper.ats import ADAPTER, phenom, sitemap
from scraper.filter import ist_relevant

BASIS = "https://jobs.firma.example/de/de"
WIDGETS = BASIS + "/widgets"

# Form der refineSearch-Antwort wie im Probe-Lauf 47638087358 gelesen (portal_probe.treffer/facetten_aus):
# totalHits, data.jobs[].title, data.aggregations[] mit field/value. Job-Felder nach Phenom-Muster (nicht live geprüft).
UNGEFILTERT = json.loads("""{"refineSearch": {"status": 200, "hits": 1, "totalHits": 3588, "data": {
  "jobs": [{"jobId": "R-9999", "title": "Ingénieur (H/F)", "location": "Paris, France", "country": "France"}],
  "aggregations": [{"field": "country", "value": {"France": 2100, "Germany": 106, "United Kingdom": 400}},
                   {"field": "category", "value": {"Engineering": 900}}]}, "eid": ""}}""")

DETAIL = """<html><head><script type="application/ld+json">{"@context": "https://schema.org", "@type": "JobPosting",
"title": "%s", "description": "<p>Aufgaben: Entwickeln.</p><p>Profil: Studium der Informatik.</p>",
"jobLocation": [{"@type": "Place", "address": {"addressLocality": "%s", "addressCountry": "%s"}}]}</script></head></html>"""


def job(i, **kw):
    return {"jobId": f"R-{i:04d}", "jobSeqNo": f"FIRMA1GLOBALR{i:04d}EXTERNALDEDE", "title": f"Ingenieur {i} (m/w/d)",
            "location": "Berlin, Berlin, Germany", "multi_location": ["Berlin, Berlin, Germany"], "country": "Germany", **kw}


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
    """Phenom-Attrappe: ungefilterte Anfrage liefert Facetten, gefilterte blättert über `jobs`."""

    def __init__(self, jobs, total=None, grenze=100, facette="Germany", ablehnen_ueber=None, detail_status=200,
                 detail_ort=("Berlin", "DE")):
        self.jobs, self.total, self.grenze, self.facette = jobs, total, grenze, facette
        self.ablehnen_ueber, self.detail_status = ablehnen_ueber, detail_status
        self.detail_ort, self.koerper, self.details = detail_ort, [], []

    def sende(self, url, daten, pruefe=None):
        assert url == WIDGETS
        self.koerper.append(json.loads(json.dumps(daten)))
        if not daten["selected_fields"]:
            a = json.loads(json.dumps(UNGEFILTERT))
            werte = a["refineSearch"]["data"]["aggregations"][0]["value"]
            werte.pop("Germany")
            if self.facette:
                werte[self.facette] = len(self.jobs)
            return Antwort(a)
        assert daten["selected_fields"] == {"country": [self.facette]}
        if self.ablehnen_ueber and daten["size"] > self.ablehnen_ueber:
            Antwort(status=400).raise_for_status()
        von, n = daten["from"], min(daten["size"], self.grenze)
        teil = self.jobs[von:von + n]
        total = len(self.jobs) if self.total is None else self.total
        return Antwort({"refineSearch": {"status": 200, "hits": len(teil), "totalHits": total,
                                         "data": {"jobs": teil, "aggregations": []}}})

    def hole(self, url, pruefe=None):
        self.details.append(url)
        if self.detail_status != 200:
            Antwort(status=self.detail_status).raise_for_status()
        titel = next(j["title"] for j in self.jobs if f"/job/{j['jobId']}/" in url or f"/job/{j['jobSeqNo']}/" in url)
        return Antwort(text=DETAIL % (titel, *self.detail_ort))


@pytest.fixture
def portal(monkeypatch):
    def bauen(*args, **kw):
        p = Portal(*args, **kw)
        monkeypatch.setattr(http, "sende", p.sende)
        monkeypatch.setattr(http, "hole", p.hole)
        return p
    return bauen


def gefiltert(p):
    return [k for k in p.koerper if k["selected_fields"]]


def test_registriert():
    assert ADAPTER["phenom"] is phenom.hole_stellen


def test_blaettert_bis_totalhits_auch_wenn_portal_nur_10_je_seite_liefert(portal):
    p = portal([job(i) for i in range(25)], grenze=10)
    stellen = phenom.hole_stellen(BASIS)
    assert len(stellen) == 25 and not [s for s in stellen if "uebersprungen" in s]
    assert p.koerper[0]["selected_fields"] == {} and p.koerper[0]["size"] == 10  # ungefilterte Anfrage, klein
    assert [k["from"] for k in gefiltert(p)] == [0, 10, 20]
    assert all(k["size"] == phenom.SEITE for k in gefiltert(p))


def test_seitengroesse_100_spart_anfragen(portal):
    p = portal([job(i) for i in range(25)])
    phenom.hole_stellen(BASIS)
    assert [k["from"] for k in gefiltert(p)] == [0]


def test_lehnt_portal_seitengroesse_100_ab_dann_10(portal):
    p = portal([job(i) for i in range(12)], ablehnen_ueber=10)
    stellen = phenom.hole_stellen(BASIS)
    assert len(stellen) == 12
    assert [(k["from"], k["size"]) for k in gefiltert(p)] == [(0, 100), (0, 10), (10, 10)]


def test_weniger_treffer_als_totalhits_heisst_unvollstaendig(portal):
    p = portal([job(i) for i in range(5)], total=7)
    stellen = phenom.hole_stellen(BASIS)
    assert {"uebersprungen": "unvollstaendig"} in stellen
    assert len([s for s in stellen if "titel" in s]) == 5


def test_ohne_deutschland_facette_lookuperror_ohne_weitere_anfragen(portal):
    p = portal([job(1)], facette=None)
    with pytest.raises(LookupError):
        phenom.hole_stellen(BASIS)
    assert len(p.koerper) == 1 and not p.details


@pytest.mark.parametrize("wert", ["Deutschland", "DEU", "Allemagne"])
def test_facettenwert_je_portal(portal, wert):
    p = portal([job(1)], facette=wert)
    assert len(phenom.hole_stellen(BASIS)) == 1
    assert gefiltert(p)[0]["selected_fields"] == {"country": [wert]}


def test_nur_neue_stellen_laden_detailseite(portal):
    p = portal([job(1), job(2)])
    alt = sitemap._ext_id(BASIS + "/job/R-0001/Ingenieur-1-m-w-d")  # so hat der Sitemap-Weg sie gespeichert
    stellen = phenom.hole_stellen(BASIS, bekannte=frozenset({alt}))
    assert {"ext_id": alt, "unveraendert": True} in stellen
    neu = [s for s in stellen if "titel" in s]
    assert len(neu) == 1 and p.details == [neu[0]["url"]]
    assert "/job/R-0002/" in neu[0]["url"] and neu[0]["ext_id"] == sitemap._ext_id(neu[0]["url"])
    assert "Studium der Informatik" in neu[0]["text"] and neu[0]["titel"] == "Ingenieur 2 (m/w/d)"


@pytest.mark.parametrize("sitemap_url", [
    BASIS + "/job/R-0001/Ingenieur-1-m-w-d",
    BASIS + "/job/R-0001/Pr%C3%BCfingenieur-Stra%C3%9Fe",  # anderer Titel-Teil (Umlaut kodiert)
    BASIS + "/job/R-0001",
])
def test_ext_id_wie_sitemap_bekannte_werden_wiedererkannt(portal, sitemap_url):
    p = portal([job(1), job(10)])
    alt = sitemap._ext_id(sitemap_url)
    stellen = phenom.hole_stellen(BASIS, bekannte=frozenset({alt, sitemap._ext_id(BASIS + "/job/R-00011/X")}))
    assert {"ext_id": alt, "unveraendert": True} in stellen
    assert len(p.details) == 1 and "/job/R-0010/" in p.details[0]  # R-00011 ist nicht R-0001 und nicht R-0010


def test_neue_ext_id_wird_am_naechsten_tag_wiedererkannt(portal):
    portal([job(3)])
    erste = [s for s in phenom.hole_stellen(BASIS) if "titel" in s][0]
    p = portal([job(3, title="Ingenieur 3 (m/w/d) – neuer Titel")])
    assert phenom.hole_stellen(BASIS, bekannte=frozenset({erste["ext_id"]})) == [{"ext_id": erste["ext_id"], "unveraendert": True}]
    assert not p.details


def test_mehrfachstandort_mit_deutschland_bleibt(portal):
    portal([job(1, location="Boston, MA, United States",
                multi_location=["Boston, MA, United States", "München, Bayern, Germany"])], detail_ort=("Boston", "US"))
    s = phenom.hole_stellen(BASIS)[0]
    assert "Boston" in s["ort"] and "München" in s["ort"]
    assert ist_relevant(s["titel"], s["ort"], s["remote"])[0]


def test_ohne_deutschen_ort_in_liste_gilt_filter_des_portals(portal):
    portal([job(1, location="Paris, France", multi_location=None)], facette="Allemagne", detail_ort=("Paris", "FR"))
    s = phenom.hole_stellen(BASIS)[0]
    assert ist_relevant(s["titel"], s["ort"], s["remote"])[0] and "Paris" in s["ort"]


def test_titel_vorfilter_laedt_keine_detailseite(portal):
    p = portal([job(1, title="Lagerhelfer (m/w/d)"), job(2)])
    stellen = phenom.hole_stellen(BASIS)
    assert len(p.details) == 1 and "/job/R-0002/" in p.details[0]
    assert len(stellen) == 1


def test_schutz_wenn_kein_bekannter_wiedererkannt(portal):
    p = portal([job(i) for i in range(6)])
    bekannte = frozenset(f"de-de-job-ANDERS{i}-Titel" for i in range(6))
    with pytest.raises(LookupError):
        phenom.hole_stellen(BASIS, bekannte=bekannte)
    assert not p.details


def test_detailseite_404_ueberspringt_nur_diese_stelle(portal):
    portal([job(1)], detail_status=404)
    assert phenom.hole_stellen(BASIS) == []


def test_detailseite_429_vertagt(portal):
    portal([job(1), job(2)], detail_status=429)
    assert phenom.hole_stellen(BASIS) == [{"uebersprungen": "vertagt"}]


def test_ungueltige_basisadresse():
    with pytest.raises(ValueError):
        phenom.hole_stellen("https://jobs.firma.example/sitemap.xml")


def test_schutz_auch_bei_leerer_liste(portal):
    portal([])
    bekannte = frozenset(sitemap._ext_id(BASIS + f"/job/R-{i:04d}/Titel") for i in range(6))
    with pytest.raises(LookupError):  # 0 Treffer trotz Deutschland-Auswahl: nie alle offenen Stellen schließen
        phenom.hole_stellen(BASIS, bekannte=bekannte)


def test_wenige_bekannte_duerfen_verschwinden(portal):
    portal([job(7)])
    stellen = phenom.hole_stellen(BASIS, bekannte=frozenset({sitemap._ext_id(BASIS + "/job/R-0001/Alt")}))
    assert [s["ext_id"] for s in stellen] == [sitemap._ext_id(phenom.job_url(BASIS, job(7)))]


def test_adressen_mit_jobseqno_werden_wiedererkannt_und_neue_ueber_jobseqno_geladen(portal):
    """EnBW, Probe 47643861108: die Sitemap-Adressen tragen jobSeqNo statt jobId; das Feld kommt aus den bekannten Stellen."""
    p = portal([job(i) for i in range(7)])
    bekannte = frozenset(sitemap._ext_id(f"{BASIS}/job/{job(i)['jobSeqNo']}/Ingenieur-{i}-m-w-d") for i in range(6))
    stellen = phenom.hole_stellen(BASIS, bekannte=bekannte)
    assert sum(1 for s in stellen if s.get("unveraendert")) == 6
    assert p.details == [f"{BASIS}/job/{job(6)['jobSeqNo']}/Ingenieur-6-m-w-d"]


def test_schutzmeldung_nennt_treffer_und_beispielkennungen(portal):
    """Ohne Beispiele bleibt im öffentlichen Protokoll offen, welches Kennungsfeld das Portal in Adressen nutzt."""
    portal([job(i) for i in range(6)])
    with pytest.raises(LookupError, match=r"unter 6 Treffern.*ANDERS0-Titel.*R-0000.*FIRMA1GLOBALR0000EXTERNALDEDE"):
        phenom.hole_stellen(BASIS, bekannte=frozenset(f"de-de-job-ANDERS{i}-Titel" for i in range(6)))


@pytest.mark.parametrize("nummern, grenze, erwartet, luecke", [
    ([0, 1, 1, 2, 2], 2, "wiederholt (Vorseite): 2", True),  # instabile Sortierung beim Blättern
    ([0, 0, 1], 100, "wiederholt (gleiche Seite): 1", False),  # Mehrfachorte: nichts fehlt (Regel A, Q709)
])
def test_wiederholte_jobid_steht_im_hinweis(portal, capsys, nummern, grenze, erwartet, luecke):
    """Probe 47643861108: PwC 365 von 370, Thales 105 von 106; die Art der Wiederholung zeigt die Ursache (P73 (3))."""
    portal([job(i) for i in nummern], grenze=grenze)
    assert ({"uebersprungen": "unvollstaendig"} in phenom.hole_stellen(BASIS)) is luecke
    assert erwartet in capsys.readouterr().out


class Verrutscht(Portal):
    """P73 (3) Ursache B: die zweite Seite beginnt eine Stelle zu früh (Wiederholung aus der Vorseite, eine fehlt).
    dauerhaft=False: nur im ersten Durchgang (wie PwC/Thales in Probe 48109833078)."""

    def __init__(self, jobs, dauerhaft=False, **kw):
        super().__init__(jobs, **kw)
        self.durchgang, self.dauerhaft = 0, dauerhaft

    def sende(self, url, daten, pruefe=None):
        a = super().sende(url, daten, pruefe)
        if daten["selected_fields"]:
            self.durchgang += daten["from"] == 0
            von = daten["from"]
            if von == self.grenze and (self.durchgang == 1 or self.dauerhaft):
                a._daten["refineSearch"]["data"]["jobs"] = self.jobs[von - 1:von - 1 + self.grenze]
        return a


@pytest.fixture
def verrutscht(monkeypatch):
    def bauen(*args, **kw):
        p = Verrutscht(*args, **kw)
        monkeypatch.setattr(http, "sende", p.sende)
        monkeypatch.setattr(http, "hole", p.hole)
        return p
    return bauen


def test_zweiter_durchgang_schliesst_luecke(verrutscht, capsys):
    p = verrutscht([job(i) for i in range(30)], grenze=10)
    stellen = phenom.hole_stellen(BASIS)
    assert {"uebersprungen": "unvollstaendig"} not in stellen and len([s for s in stellen if "titel" in s]) == 30
    starts = [k["size"] for k in gefiltert(p) if k["from"] == 0]
    assert starts == [phenom.SEITE, phenom.ZWEITE_SEITE]  # genau ein Zusatzdurchgang, andere Seitengröße
    assert "zweiter Durchgang neu: 1" in capsys.readouterr().out


def test_dauerhaft_verrutscht_bleibt_unvollstaendig_hoechstens_ein_zusatzdurchgang(verrutscht):
    p = verrutscht([job(i) for i in range(30)], grenze=10, dauerhaft=True)
    assert {"uebersprungen": "unvollstaendig"} in phenom.hole_stellen(BASIS)
    assert sum(k["from"] == 0 for k in gefiltert(p)) == 2


def test_mehrfachorte_gleiche_seite_vollstaendig_ohne_zweiten_durchgang(portal):
    p = portal([job(i) for i in [0, 0, 1]])
    assert {"uebersprungen": "unvollstaendig"} not in phenom.hole_stellen(BASIS)
    assert sum(k["from"] == 0 for k in gefiltert(p)) == 1
