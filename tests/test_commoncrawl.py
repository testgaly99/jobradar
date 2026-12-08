import csv
import json

import pytest
import requests

from scraper.quellen import commoncrawl

CDX = "https://index.commoncrawl.org/CC-MAIN-2026-47-index"


class Antwort:
    def __init__(self, text):
        self.text = text

    def json(self):
        return json.loads(self.text)


def holen_mit(seiten, gesamt=None):
    """Attrappe für http.hole: Indexliste, Seitenzahl, dann je Seite JSON-Zeilen; fehlende Seite = 404."""
    abrufe = []

    def holen(url, pruefe=None):
        abrufe.append(url)
        if url.endswith("collinfo.json"):
            return Antwort(json.dumps([{"id": "CC-MAIN-2026-47", "cdx-api": CDX}, {"id": "alt", "cdx-api": "x"}]))
        if "showNumPages=true" in url:
            if gesamt is None:
                raise requests.HTTPError("404", response=type("R", (), {"status_code": 404})())
            return Antwort(json.dumps({"pages": gesamt}))
        nr = int(url.rsplit("page=", 1)[1])
        return Antwort("\n".join(json.dumps({"url": u}) for u in seiten[nr]))
    return holen, abrufe


def test_sammelt_personio_slugs_ohne_dubletten():
    holen, abrufe = holen_mit([["https://acme.jobs.personio.de/job/1", "https://ACME.jobs.personio.de/"],
                               ["https://beta-gmbh.jobs.personio.com/?x=1", "https://jobs.personio.de/"]], gesamt=2)
    slugs, info = commoncrawl.sammle("personio", holen)
    assert slugs == {"acme", "beta-gmbh"}
    assert info == {"index": "CC-MAIN-2026-47", "seiten": 2, "von": 2, "adressen": 4}
    assert all(u.startswith(CDX) or u.endswith("collinfo.json") for u in abrufe)


def test_greenhouse_slug_aus_pfad():
    holen, _ = holen_mit([["https://boards.greenhouse.io/acme/jobs/123", "https://boards.greenhouse.io/embed/job_app?for=x"]], gesamt=1)
    assert commoncrawl.sammle("greenhouse", holen)[0] == {"acme"}


def test_keine_treffer_ist_leer():
    holen, _ = holen_mit([], gesamt=None)
    slugs, info = commoncrawl.sammle("ashby", holen)
    assert slugs == set() and info["seiten"] == 0


def test_seitengrenze_haelt_abfragen_klein(monkeypatch):
    monkeypatch.setattr(commoncrawl, "MAX_SEITEN", 1)
    holen, abrufe = holen_mit([["https://a.recruitee.com/"], ["https://b.recruitee.com/"]], gesamt=2)
    slugs, info = commoncrawl.sammle("recruitee", holen)
    assert slugs == {"a"} and info["seiten"] == 1 and info["von"] == 2
    assert sum("page=" in u for u in abrufe) == 1


def test_unbekanntes_ats_wirft():
    with pytest.raises(KeyError):
        commoncrawl.sammle("workday", holen_mit([])[0])


def test_main_schreibt_liste_im_mandantenformat(tmp_path, capsys):
    from scraper import mandanten
    holen, _ = holen_mit([["https://acme.jobs.personio.de/"]], gesamt=1)
    pfad = tmp_path / "boards.csv"
    commoncrawl.main("personio", pfad, holen)
    with open(pfad, encoding="utf-8", newline="") as f:
        assert list(csv.DictReader(f)) == [{"ats": "personio", "slug": "acme", "company_name": ""}]
    index, zeilen, unterstuetzt = mandanten.lade_liste(pfad)
    assert zeilen == 1 and unterstuetzt == 1 and index[mandanten.schluessel("acme")]
    assert "1 Mandanten" in capsys.readouterr().out
