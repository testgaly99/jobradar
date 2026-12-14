import csv
import json

import pytest
import requests

from scraper.quellen import commoncrawl

CDX = "https://index.commoncrawl.org/CC-MAIN-2026-47-index"


class Antwort:
    def __init__(self, text):
        self.text = text
        self.content = text.encode("utf-8")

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
        # Der Index liefert Nicht-ASCII roh in UTF-8, nicht als \uXXXX.
        return Antwort("\n".join(json.dumps({"url": u}, ensure_ascii=False) for u in seiten[nr]))
    return holen, abrufe


def test_sammelt_personio_slugs_ohne_dubletten():
    holen, abrufe = holen_mit([["https://acme.jobs.personio.de/job/1", "https://ACME.jobs.personio.de/"],
                               ["https://beta-gmbh.jobs.personio.com/?x=1", "https://jobs.personio.de/"]], gesamt=2)
    slugs, info = commoncrawl.sammle("personio", holen)
    assert slugs == {"acme", "beta-gmbh"}
    assert info == {"index": "CC-MAIN-2026-47", "seiten": 2, "von": 2, "adressen": 4}
    assert all(u.startswith(CDX) or u.endswith("collinfo.json") for u in abrufe)


def test_unicode_zeilentrenner_in_adresse_zerreisst_keine_zeile():
    # Lauf 48290934936: U+2028/U+0085 stehen in JSON-Strings unmaskiert; str.splitlines() trennte dort -> JSONDecodeError.
    holen, _ = holen_mit([["https://acme.jobs.personio.de/a b", "https://beta.jobs.personio.de/a\x85b"]], gesamt=1)
    slugs, info = commoncrawl.sammle("personio", holen)
    assert slugs == {"acme", "beta"} and info["adressen"] == 2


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


def _fehler(status):
    return requests.HTTPError(str(status), response=type("R", (), {"status_code": status})())


def test_504_wird_mit_pause_wiederholt():
    """Läufe 48185785318/48249903752: 504 vom Indexserver beim ersten Abruf beendete die ganze Probe."""
    gut, _ = holen_mit([["https://acme.jobs.personio.de/"]], gesamt=1)
    fehler, pausen = [], []

    def holen(url, pruefe=None):
        if "showNumPages" in url and len(fehler) < 2:
            fehler.append(url)
            raise _fehler(504)
        return gut(url)
    slugs, info = commoncrawl.sammle("personio", holen, schlafen=pausen.append)
    assert slugs == {"acme"} and info["index"] == "CC-MAIN-2026-47"
    assert len(pausen) == 2 and all(p >= 30 for p in pausen)


def test_dauerhaft_kaputter_neuester_index_nimmt_den_vorherigen():
    abrufe = []

    def holen(url, pruefe=None):
        abrufe.append(url)
        if url.endswith("collinfo.json"):
            return Antwort(json.dumps([{"id": "neu", "cdx-api": CDX}, {"id": "vorher", "cdx-api": "https://index.commoncrawl.org/vorher"}]))
        if url.startswith(CDX):
            raise _fehler(504)
        if "showNumPages" in url:
            return Antwort(json.dumps({"pages": 1}))
        return Antwort(json.dumps({"url": "https://acme.jobs.personio.de/"}))
    slugs, info = commoncrawl.sammle("personio", holen, schlafen=lambda _: None)
    assert slugs == {"acme"} and info["index"] == "vorher" and info["seiten"] == 1


def test_404_und_andere_fehler_werden_nicht_wiederholt():
    pausen = []

    def holen(url, pruefe=None):
        if url.endswith("collinfo.json"):
            return Antwort(json.dumps([{"id": "neu", "cdx-api": CDX}]))
        raise _fehler(403)
    with pytest.raises(requests.HTTPError):
        commoncrawl.sammle("personio", holen, schlafen=pausen.append)
    assert pausen == []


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
