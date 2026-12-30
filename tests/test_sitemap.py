import json
import re
from datetime import date, timedelta
from pathlib import Path

import pytest
import requests

from scraper import http
from scraper.ats import ADAPTER, sitemap

FIX = Path(__file__).parent / "fixtures"
ATS_ID = "https://www.dm-jobs.de/sitemap/jobs.xml#/job/"
SITEMAP = "https://www.dm-jobs.de/sitemap/jobs.xml"
DM = "https://www.dm-jobs.de/job/senior-it-inhouse-consultant-w-m-d/273760/"
FILIALE = "https://www.dm-jobs.de/job/mitarbeiter-filiale-w-m-d-in-76131-karlsruhe/273761/"
LEITUNGSRECHT = "https://www.dm-jobs.de/job/consultant-leitungsrecht-w-m-d/273762/"  # liefert die Porsche-Fixture
SCHLUESSEL = {"ext_id", "titel", "ort", "remote", "url", "beschreibung_kurz", "text",
              "abteilung", "arbeitsmodell", "vertragsart", "abschnitte", "arbeitsorte"}


def _lies(name):
    return (FIX / name).read_text(encoding="utf-8")


class Antwort:
    """Wie requests: ohne charset im Content-Type dekodiert .text als ISO-8859-1."""

    def __init__(self, inhalt, typ="text/html; charset=utf-8"):
        self.content = inhalt.encode("utf-8")
        self.headers = {"content-type": typ}
        self.text = self.content.decode("utf-8" if "charset" in typ else "latin-1")


def _http_fehler(code):
    antwort = requests.Response()
    antwort.status_code = code
    return requests.HTTPError(f"{code} Error", response=antwort)


def _fake(monkeypatch, seiten):
    """seiten: URL -> Text, Antwort oder Ausnahme. Unbekannte URL: hole wirft wie bei HTTP 404."""
    abgerufen = []

    def hole(url):
        abgerufen.append(url)
        wert = seiten.get(url, _http_fehler(404))
        if isinstance(wert, Exception):
            raise wert
        return wert if isinstance(wert, Antwort) else Antwort(wert)

    monkeypatch.setattr(http, "hole", hole)
    return abgerufen


def _standard(monkeypatch, **ersetzt):
    seiten = {SITEMAP: _lies("sitemap_jobs.xml"), DM: _lies("sitemap_dm.html"),
              LEITUNGSRECHT: _lies("sitemap_porsche.html")}
    return _fake(monkeypatch, {**seiten, **ersetzt})


def _sitemap(*urls):
    return ('<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")


def _job(i):
    return f"https://www.dm-jobs.de/job/data-engineer-{i}/{i}/"


def _seite(**jp):
    return ('<html><script type="application/ld+json">'
            + json.dumps({"@type": "JobPosting", "title": "Data Engineer", **jp}) + "</script></html>")


def test_sitemap_filter_und_duplikat(monkeypatch):
    abgerufen = _standard(monkeypatch)
    stellen = sitemap.hole_stellen(ATS_ID)
    # Duplikat, Nicht-Job-URL, Filiale und image:loc nie abgerufen
    assert abgerufen == [SITEMAP, DM, LEITUNGSRECHT]
    assert [s["url"] for s in stellen] == [DM, LEITUNGSRECHT]
    for s in stellen:
        assert set(s) == SCHLUESSEL
        assert s["beschreibung_kurz"] == s["text"][:300]
    assert ADAPTER["sitemap"] is sitemap.hole_stellen


def test_filter_mit_zwei_teilen_verlangt_beide(monkeypatch):
    _standard(monkeypatch)
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID + "#leitungsrecht")] == [LEITUNGSRECHT]


def test_vorfilter_spart_abruf(monkeypatch):
    abgerufen = _standard(monkeypatch)
    sitemap.hole_stellen(ATS_ID)
    assert FILIALE not in abgerufen


def test_vorfilter_umlaute(monkeypatch):
    verkaeufer = "https://www.dm-jobs.de/job/verkaeufer-in-teilzeit/12345/"
    schueler = "https://www.dm-jobs.de/job/schuelerpraktikum-dm-markt-w-m-d-in-76131-karlsruhe/355/"
    controller = "https://www.dm-jobs.de/job/controller-in/678/"
    xml = _sitemap(verkaeufer, schueler, controller)
    abgerufen = _fake(monkeypatch, {SITEMAP: xml, controller: _lies("sitemap_porsche.html")})
    assert len(sitemap.hole_stellen(ATS_ID)) == 1
    assert abgerufen == [SITEMAP, controller]


def test_bekannte_werden_nicht_geladen(monkeypatch):
    abgerufen = _standard(monkeypatch)
    erste = "job-senior-it-inhouse-consultant-w-m-d-273760"
    stellen = sitemap.hole_stellen(ATS_ID, bekannte=frozenset({erste}))
    assert DM not in abgerufen
    assert stellen[0] == {"ext_id": erste, "unveraendert": True}
    assert stellen[1]["url"] == LEITUNGSRECHT and set(stellen[1]) == SCHLUESSEL


def test_jsonld_felder(monkeypatch):
    _standard(monkeypatch)
    s = sitemap.hole_stellen(ATS_ID)[1]  # Porsche-Seite: Text vor dem JSON, Beschreibung HTML-escaped
    assert s["titel"] == "Consultant Leitungsrecht & Grunderwerb (f/m/d) - IE2S GmbH"
    assert s["ort"] == "Ludwigsburg, Frankfurt am Main, DE"
    assert (s["remote"], s["vertragsart"], s["abteilung"], s["arbeitsmodell"]) == (False, "Vollzeit", "", "")
    assert "<" not in s["text"] and "&lt;" not in s["text"] and "Beratung von Kunden" in s["text"]
    assert [a["titel"] for a in s["abschnitte"]] == ["Aufgaben", "Anforderungen"]


def test_nuxt_payload(monkeypatch):
    # Controlware (job-shop/Nuxt): das JobPosting steckt in der @graph-Liste des Nuxt-Schema-Skripts
    _standard(monkeypatch, **{DM: _lies("sitemap_controlware.html")})
    s = sitemap.hole_stellen(ATS_ID)[0]
    assert (s["titel"], s["ort"], s["vertragsart"]) == ("DevOps Engineer (m/w/d)", "Deutschland", "")
    assert "Übernahme der Architektur" in s["text"]
    assert "Linux-Administration" in s["text"]  # Profil steht in "responsibilities"


def test_dm_volltext(monkeypatch):
    # dm: JSON-LD hat nur einen Anrisstext, Aufgaben/Profil stehen im Seiten-HTML
    _standard(monkeypatch)
    s = sitemap.hole_stellen(ATS_ID)[0]
    assert s["titel"].startswith("Senior IT Inhouse Consultant Analytics & Reporting")
    assert (s["remote"], s["arbeitsmodell"], s["ort"], s["vertragsart"]) == (True, "Remote", "DE", "Vollzeit")
    assert "Als Inhouse Consultant" in s["text"] and "BI-Tool" in s["text"] and "<" not in s["text"]
    assert {"Deine Aufgaben", "Das bringst Du mit"} <= {a["titel"] for a in s["abschnitte"]}


@pytest.mark.parametrize("jp,ort", [
    ({"jobLocation": "Berlin"}, "Berlin"),
    ({"jobLocation": {"address": "Hauptstraße 1, 10115 Berlin"}}, "Hauptstraße 1, 10115 Berlin"),
    ({"jobLocation": {"address": {"addressLocality": "Berlin", "addressCountry": {"name": "DE"}}},
      "applicantLocationRequirements": {"@type": "Country", "name": "Germany"}}, "Berlin, DE"),
    ({"applicantLocationRequirements": {"@type": "Country", "name": "DE"}}, "DE"),
])
def test_ort_varianten(monkeypatch, jp, ort):
    # schema.org erlaubt Text statt Place/PostalAddress; applicantLocationRequirements nur ohne jobLocation
    _fake(monkeypatch, {SITEMAP: _sitemap(_job(1)), _job(1): _seite(**jp)})
    assert sitemap.hole_stellen(ATS_ID)[0]["ort"] == ort


def test_textfelder_getrennt(monkeypatch):
    _fake(monkeypatch, {SITEMAP: _sitemap(_job(1)), _job(1): _seite(description="Ende.", responsibilities="Anfang")})
    assert sitemap.hole_stellen(ATS_ID)[0]["text"] == "Ende. Anfang"


def test_ohne_charset_wird_utf8_gelesen(monkeypatch):
    _standard(monkeypatch, **{LEITUNGSRECHT: Antwort(_lies("sitemap_porsche.html"), "text/html")})
    assert "Europas größten Infrastrukturprojekten" in sitemap.hole_stellen(ATS_ID)[1]["text"]


def test_ohne_jsonld_und_404_uebersprungen(monkeypatch):
    seiten = {SITEMAP: _lies("sitemap_jobs.xml"), DM: _lies("sitemap_ohne_jsonld.html")}
    abgerufen = _fake(monkeypatch, seiten)  # LEITUNGSRECHT fehlt -> HTTP 404
    assert sitemap.hole_stellen(ATS_ID) == []
    assert LEITUNGSRECHT in abgerufen


def test_kaputtes_json_uebersprungen(monkeypatch):
    kaputt = _lies("sitemap_porsche.html").replace('"title":', '"title"', 1)
    _standard(monkeypatch, **{LEITUNGSRECHT: kaputt})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [DM]


def test_sitemap_fehler_kippt_firma(monkeypatch):
    _fake(monkeypatch, {})
    with pytest.raises(requests.HTTPError):
        sitemap.hole_stellen(ATS_ID)


def test_abgelaufen(monkeypatch):
    gestern = (date.today() - timedelta(days=1)).isoformat()
    heute = date.today().isoformat()
    _standard(monkeypatch, **{LEITUNGSRECHT: _lies("sitemap_porsche.html").replace("2099-12-31", gestern)})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [DM]
    _standard(monkeypatch, **{LEITUNGSRECHT: _lies("sitemap_porsche.html").replace("2099-12-31", heute + "T23:59")})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [DM, LEITUNGSRECHT]


def test_sitemapindex(monkeypatch):
    index = ('<?xml version="1.0"?><sitemapindex xmlns="https://www.sitemaps.org/schemas/sitemap/0.9">'
             "<sitemap><loc>https://www.dm-jobs.de/sitemap/teil1.xml</loc></sitemap></sitemapindex>")
    abgerufen = _fake(monkeypatch, {SITEMAP: index, "https://www.dm-jobs.de/sitemap/teil1.xml": _lies("sitemap_jobs.xml"),
                                    DM: _lies("sitemap_dm.html"), LEITUNGSRECHT: _lies("sitemap_porsche.html")})
    assert len(sitemap.hole_stellen(ATS_ID)) == 2
    assert abgerufen[:2] == [SITEMAP, "https://www.dm-jobs.de/sitemap/teil1.xml"]


def test_ext_id_form(monkeypatch):
    _standard(monkeypatch)
    ids = [s["ext_id"] for s in sitemap.hole_stellen(ATS_ID)]
    ids += [sitemap._ext_id(u) for u in (
        "https://jobportal.bundesbank.de/index.php?ac=jobad&id=212",
        "https://jobs.neura-robotics.com/offer/rt-kernel-engineer-human/0a1b%20c",
        "https://x.de/job/" + "sehr-lang-" * 30 + "/1/",
        "https://x.de/",
    )]
    assert ids[:3] == ["job-senior-it-inhouse-consultant-w-m-d-273760", "job-consultant-leitungsrecht-w-m-d-273762",
                       "index.php-ac-jobad-id-212"]
    for i in ids:
        assert re.fullmatch(r"[A-Za-z0-9._~-]{1,200}", i), i
    assert len(ids[-2]) == 32 and len(ids[-1]) == 32  # zu lang bzw. leer -> sha256


def test_abbruch_nach_5_ausfaellen_in_folge(monkeypatch):
    urls = [_job(i) for i in range(6)]
    ausfaelle = [requests.Timeout("t"), requests.ConnectionError("c"), _http_fehler(503), _http_fehler(502),  # 429: eigener Test
                 requests.Timeout("t")]
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **dict(zip(urls, ausfaelle)),
                                    urls[5]: _lies("sitemap_porsche.html")})
    with pytest.raises(RuntimeError, match="www.dm-jobs.de"):
        sitemap.hole_stellen(ATS_ID)
    assert abgerufen == [SITEMAP] + urls[:5]  # die 6. Seite wird nicht mehr versucht


def test_404_und_robots_kein_abbruch(monkeypatch):
    # 404/410 und robots.txt-Sperren sind Einzelfehler einer Anzeige, kein Ausfall des Hosts
    urls = [_job(i) for i in range(8)]
    fehler = {u: _http_fehler(404) for u in urls[:5]} | {urls[5]: _http_fehler(410),
                                                        urls[6]: http.VerbotenDurchRobots(urls[6])}
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **fehler, urls[7]: _lies("sitemap_porsche.html")})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [urls[7]]
    assert abgerufen == [SITEMAP] + urls


def test_geladene_seite_setzt_serie_zurueck(monkeypatch):
    # 4 Ausfälle, Treffer, 4 Ausfälle, geladene Seite ohne JobPosting, 4 Ausfälle, Treffer: kein Abbruch
    urls = [_job(i) for i in range(15)]
    seiten = {u: requests.Timeout("t") for u in urls} | {
        urls[4]: _lies("sitemap_porsche.html"), urls[9]: _lies("sitemap_ohne_jsonld.html"), urls[14]: _lies("sitemap_dm.html")}
    _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **seiten})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [urls[4], urls[14]]


class Bytes(Antwort):
    def __init__(self, inhalt):
        self.content, self.headers, self.text = inhalt, {"content-type": "application/gzip"}, ""


def test_gezippte_sitemap(monkeypatch):
    import gzip
    abgerufen = _fake(monkeypatch, {SITEMAP + ".gz": Bytes(gzip.compress(_lies("sitemap_jobs.xml").encode())),
                                    DM: _lies("sitemap_dm.html"), LEITUNGSRECHT: _lies("sitemap_porsche.html")})
    assert len(sitemap.hole_stellen(SITEMAP + ".gz#/job/")) == 2
    assert abgerufen[0] == SITEMAP + ".gz"


def test_mikrodaten_successfactors(monkeypatch):
    # SuccessFactors-Karriereseiten (VW, Aldi, BASF …): JobPosting als Microdata, Titel nur in og:title
    url = "https://jobs.beispiel.de/Karriere/job/Muenchen-Data-Analyst-%28mwd%29-BY-80331/1234/"
    _fake(monkeypatch, {SITEMAP: _sitemap(url), url: _lies("sitemap_successfactors.html")})
    s = sitemap.hole_stellen(SITEMAP + "#/job/")[0]
    assert s["titel"] == "Data Analyst (m/w/d)"
    assert s["ort"] == "München, DE"
    assert "SQL-Abfragen" in s["text"] and "<" not in s["text"] and "Jobsegment" not in s["text"]
    assert [a["titel"] for a in s["abschnitte"]] == ["Ihre Aufgaben", "Ihr Profil"]


def test_tagesgrenze_vertagt_rest(monkeypatch):
    urls = [_job(i) for i in range(4)]
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **{u: _seite() for u in urls}})
    monkeypatch.setattr(sitemap, "MAX_NEU", 2)
    monkeypatch.setattr(sitemap, "_tag", lambda: 0)  # Startpunkt der Tagesgrenze fest
    bekannt = sitemap._ext_id(urls[3])
    stellen = sitemap.hole_stellen(ATS_ID, bekannte=frozenset({bekannt}))
    assert abgerufen == [SITEMAP] + urls[:2]
    assert {"ext_id": bekannt, "unveraendert": True} in stellen  # Bekannte zählen nie gegen die Grenze
    assert stellen.count({"uebersprungen": "vertagt"}) == 1


def test_429_beendet_neue_abrufe_fuer_heute(monkeypatch):
    urls = [_job(i) for i in range(3)]
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), urls[0]: _http_fehler(429),
                                    urls[1]: _seite(), urls[2]: _seite()})
    assert sitemap.hole_stellen(ATS_ID) == [{"uebersprungen": "vertagt"}]
    assert abgerufen == [SITEMAP, urls[0]]


def test_deutsche_stellen_zuerst(monkeypatch):
    en = "https://careers.beispiel.com/global/en/job/ID1/Engineer"
    de = "https://careers.beispiel.com/de/de/job/ID2/Ingenieur"
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(en, de), en: _seite(), de: _seite()})
    sitemap.hole_stellen(SITEMAP + "#/job/")
    assert abgerufen == [SITEMAP, de, en]


def test_startpunkt_wandert_taeglich(monkeypatch):
    # Review Befund 2: nie gespeicherte Seiten (Ausland, abgelaufen) dürfen nicht jeden Tag dieselben Plätze belegen
    urls = [_job(i) for i in range(4)]
    monkeypatch.setattr(sitemap, "MAX_NEU", 2)
    geladen = []
    for tag in (100, 101):
        sitemap._ZWISCHENSPEICHER.clear()  # jeder Tag ist ein eigener Prozess
        monkeypatch.setattr(sitemap, "_tag", lambda tag=tag: tag)
        abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **{u: _seite() for u in urls}})
        sitemap.hole_stellen(ATS_ID)
        geladen += abgerufen[1:]
    assert sorted(geladen) == sorted(urls)  # nach zwei Tagen ist jede Seite einmal dran gewesen


def test_mikrodaten_ignorieren_firmenadresse_im_kopf(monkeypatch):
    url = "https://jobs.beispiel.de/Karriere/job/Muenchen-Data-Analyst-%28mwd%29-BY-80331/1234/"
    kopf = '<meta itemprop="addressLocality" content="Firmensitz Hamburg">'
    seite = _lies("sitemap_successfactors.html").replace("<head>", "<head>" + kopf)
    _fake(monkeypatch, {SITEMAP: _sitemap(url), url: seite})
    assert sitemap.hole_stellen(SITEMAP + "#/job/")[0]["ort"] == "München, DE"


def test_sitemap_mit_unkodiertem_und_zeichen(monkeypatch):
    # Abnahme thyssenkrupp: „&“ in einer Adresse macht die Sitemap formal ungültig
    kaputt = _sitemap(DM, "https://www.dm-jobs.de/job/a&b/1/").replace("&amp;", "&")
    _fake(monkeypatch, {SITEMAP: kaputt, DM: _lies("sitemap_dm.html")})
    assert DM in [s["url"] for s in sitemap.hole_stellen(ATS_ID)]


def test_sitemap_mit_anfuehrungszeichen_in_adresse(monkeypatch):
    # Abnahme 2 thyssenkrupp: unmaskiertes " in einem xhtml:link – XML ungültig, die <loc>-Einträge sind trotzdem lesbar
    kaputt = _sitemap(DM).replace("</url>", '<xhtml:link href="https://www.dm-jobs.de/job/x-"y"/1/"/></url>')
    _fake(monkeypatch, {SITEMAP: kaputt, DM: _lies("sitemap_dm.html")})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [DM]


def test_abgeschnittene_sitemap_kippt_die_firma_statt_zu_schliessen(monkeypatch):
    # Review 2 Befund 2: halbe Datei darf nie als ganze Liste gelten (sonst würden offene Stellen geschlossen)
    kaputt = _sitemap(DM, LEITUNGSRECHT).replace('&', '"').split("</url>")[0] + "</url><url><loc>https://www.dm-jobs.de/job/x\"y"
    _fake(monkeypatch, {SITEMAP: kaputt})
    with pytest.raises(ValueError):
        sitemap.hole_stellen(ATS_ID)
    _fake(monkeypatch, {SITEMAP: '<html><body><loc>https://www.dm-jobs.de/job/a/1/</loc> "kaputt</body></html>'})
    with pytest.raises(Exception):
        sitemap.hole_stellen(ATS_ID)  # HTML mit <loc> ist keine Sitemap


def test_neue_jobportale_gesperrt():
    from scraper import http
    for h in ('jobs.zeit.de', 'jobs.faz.net', 'stellenmarkt.sueddeutsche.de', 'www.xing.de', 'www.kununu.at', 'de.talent.com'):
        assert http.ist_portal(h), h
    assert not http.ist_portal('www.zeit.de') and not http.ist_portal('www.faz.net')


def test_rss_feed_als_sitemap(monkeypatch):
    # SuccessFactors (Hornbach): „sitemap.xml“ ist ein RSS-Stellenfeed mit <item><link> statt <url><loc>
    feed = "https://jobs.beispiel.de/sitemap.xml"
    de = "https://jobs.beispiel.de/Germany/job/Muenchen-Data-Analyst-%28gn%29-80331/1234/"
    at = "https://jobs.beispiel.de/Austria/job/Graz-Data-Analyst-%28wmd%29-8010/5678/"
    rss = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel>'
           "<title>Jobs</title><link>https://jobs.beispiel.de/</link>"
           + "".join(f"<item><title>Data Analyst</title><link>{u}</link><g:location>x</g:location></item>" for u in (de, at))
           + "</channel></rss>")
    abgerufen = _fake(monkeypatch, {feed: rss, de: _lies("sitemap_successfactors.html")})
    stellen = sitemap.hole_stellen(feed + "#/Germany/job/")
    assert [s["url"] for s in stellen] == [de] and abgerufen == [feed, de]


def test_rss_feed_eintrag_ohne_link(monkeypatch):
    feed = "https://jobs.beispiel.de/sitemap.xml"
    _fake(monkeypatch, {feed: '<rss version="2.0"><channel><item><title>x</title></item></channel></rss>'})
    with pytest.raises(ValueError):
        sitemap.hole_stellen(feed + "#/job/")


def test_verworfene_werden_nicht_geladen(monkeypatch):
    urls = [_job(i) for i in range(3)]
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **{u: _seite() for u in urls}})
    stellen = sitemap.hole_stellen(ATS_ID, verworfen=frozenset({sitemap._ext_id(urls[1])}))
    assert abgerufen == [SITEMAP, urls[0], urls[2]]
    # bekannte verworfene Seite: nicht geladen, aber gemeldet (run.py zählt sie weiter als gefunden)
    assert [s.get("url") for s in stellen] == [urls[0], None, urls[2]]
    assert stellen[1] == {"ext_id": sitemap._ext_id(urls[1]), "verworfen": True}


def test_bekannt_vor_verworfen(monkeypatch):
    urls = [_job(i) for i in range(2)]
    _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **{u: _seite() for u in urls}})
    id1 = sitemap._ext_id(urls[0])
    stellen = sitemap.hole_stellen(ATS_ID, bekannte=frozenset({id1}), verworfen=frozenset({id1}))
    assert {"ext_id": id1, "unveraendert": True} in stellen
    assert not any(s.get("verworfen") for s in stellen)


def test_verworfene_belegen_keine_rotation(monkeypatch):
    urls = [_job(i) for i in range(5)]
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **{u: _seite() for u in urls}})
    monkeypatch.setattr(sitemap, "MAX_NEU", 3)
    monkeypatch.setattr(sitemap, "_tag", lambda: 1)  # zählten Verworfene mit (5 > 3), würde der Startpunkt auf Index 3 rücken
    stellen = sitemap.hole_stellen(ATS_ID, verworfen=frozenset(sitemap._ext_id(u) for u in urls[:2]))
    assert abgerufen == [SITEMAP] + urls[2:]  # nur 3 neue = MAX_NEU: keine Rotation, Reihenfolge bleibt
    assert {"uebersprungen": "vertagt"} not in stellen


def _drei_unbrauchbare(monkeypatch):
    urls = [_job(i) for i in range(3)]
    gestern = (date.today() - timedelta(days=1)).isoformat()
    _fake(monkeypatch, {SITEMAP: _sitemap(*urls), urls[0]: _seite(validThrough=gestern),
                        urls[1]: "<html></html>", urls[2]: _http_fehler(404)})
    return [sitemap._ext_id(u) for u in urls]


def test_meldet_abgelaufene_und_ohne_jobposting(monkeypatch):
    ids = _drei_unbrauchbare(monkeypatch)
    # Seiten ohne JobPosting kommen erst am Ende (nur gemeldet, wenn eine Seite der Firma ein JobPosting hatte)
    assert sitemap.hole_stellen(ATS_ID, verworfen=frozenset()) == [{"ext_id": i, "verworfen": True} for i in
                                                                   (ids[0], ids[2], ids[1])]


def test_ohne_verworfen_keine_marker(monkeypatch):
    _drei_unbrauchbare(monkeypatch)  # Einrichtung und Originalsuche rufen ohne verworfen: alter Vertrag, nie Marker
    assert sitemap.hole_stellen(ATS_ID) == []


def test_kein_marker_bei_sperre_oder_ausfall(monkeypatch):
    urls = [_job(i) for i in range(3)]
    _fake(monkeypatch, {SITEMAP: _sitemap(*urls), urls[0]: _http_fehler(403),
                        urls[1]: _http_fehler(500), urls[2]: requests.Timeout()})
    assert sitemap.hole_stellen(ATS_ID, verworfen=frozenset()) == []


@pytest.mark.parametrize("fehler", [http.RobotsNichtErreichbar("robots.txt 503", 503), http.VerbotenDurchRobots("x"),
                                    ValueError("Unvollständige HTTP-Antwort")])
def test_kein_marker_bei_abruffehlern_ausserhalb_requests(monkeypatch, fehler):
    url = _job(1)
    _fake(monkeypatch, {SITEMAP: _sitemap(url), url: fehler})
    assert sitemap.hole_stellen(ATS_ID, verworfen=frozenset()) == []


def test_kein_marker_bei_eigenem_fehler(monkeypatch):
    url = _job(1)
    _fake(monkeypatch, {SITEMAP: _sitemap(url), url: _seite()})

    def kaputt(*a):
        raise KeyError("title")  # Fehler in unserem Code, nicht auf der Seite: morgen wieder versuchen
    monkeypatch.setattr(sitemap, "_stelle", kaputt)
    assert sitemap.hole_stellen(ATS_ID, verworfen=frozenset()) == []


def test_kein_marker_wenn_keine_seite_ein_jobposting_hat(monkeypatch):
    urls = [_job(i) for i in range(3)]  # z. B. Wartungs- oder Bot-Seite mit Status 200 auf allen Adressen
    _fake(monkeypatch, {SITEMAP: _sitemap(*urls), **{u: "<html>Wartung</html>" for u in urls}})
    assert sitemap.hole_stellen(ATS_ID, verworfen=frozenset()) == []


def test_marker_ohne_jobposting_wenn_andere_seite_eins_hat(monkeypatch):
    urls = [_job(i) for i in range(2)]
    _fake(monkeypatch, {SITEMAP: _sitemap(*urls), urls[0]: _seite(), urls[1]: "<html></html>"})
    stellen = sitemap.hole_stellen(ATS_ID, verworfen=frozenset())
    assert [s.get("url") for s in stellen] == [urls[0], None]
    assert stellen[1] == {"ext_id": sitemap._ext_id(urls[1]), "verworfen": True}


def test_kein_jobposting_ist_valueerror():
    with pytest.raises(ValueError, match="kein JobPosting"):  # nachruesten und einrichtung fangen ValueError
        sitemap.jobposting("<html></html>")
    with pytest.raises(sitemap.KeinJobPosting):
        sitemap.jobposting("<html></html>")


def test_gleiche_sitemap_wird_nur_einmal_geladen_filter_je_zeile(monkeypatch):
    a, b = "https://www.dm-jobs.de/offer/1/", "https://www.dm-jobs.de/other/2/"
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(a, b), a: _seite(), b: _seite()})
    s1 = sitemap.hole_stellen(SITEMAP + "#/offer/")
    s2 = sitemap.hole_stellen(SITEMAP + "#/other/")
    assert abgerufen.count(SITEMAP) == 1
    assert [s["url"] for s in s1] == [a] and [s["url"] for s in s2] == [b]


def test_sitemap_fehler_wird_nicht_zwischengespeichert(monkeypatch):
    _fake(monkeypatch, {SITEMAP: _http_fehler(503)})
    with pytest.raises(requests.HTTPError):
        sitemap.hole_stellen(ATS_ID)
    abgerufen = _fake(monkeypatch, {SITEMAP: _sitemap(_job(1)), _job(1): _seite()})
    assert [s["url"] for s in sitemap.hole_stellen(ATS_ID)] == [_job(1)]
    assert abgerufen.count(SITEMAP) == 1


OHNE_JP = "https://www.dm-jobs.de/job/analyst-ohne-etikett/273770/"


def test_rueckfall_liest_seite_ohne_jobposting(monkeypatch, capsys):
    seite = (FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8")
    _standard(monkeypatch, **{SITEMAP: _lies("sitemap_jobs.xml").replace(DM, OHNE_JP), OHNE_JP: seite})
    stellen = [s for s in ADAPTER["sitemap"](ATS_ID, verworfen=frozenset()) if "titel" in s]
    s = next(s for s in stellen if s["url"] == OHNE_JP)
    assert s["titel"] == "Data Analyst (m/w/d)" and s["ort"] == "München" and s["ext_id"] == sitemap._ext_id(OHNE_JP)
    assert set(s) >= SCHLUESSEL and "ohne_jobposting: 1" in capsys.readouterr().out


def test_rueckfall_ohne_bewerben_wird_verworfen(monkeypatch, capsys):
    blog = (FIX / "stellenseite_blog.html").read_text(encoding="utf-8")
    _standard(monkeypatch, **{SITEMAP: _lies("sitemap_jobs.xml").replace(DM, OHNE_JP), OHNE_JP: blog})
    stellen = ADAPTER["sitemap"](ATS_ID, verworfen=frozenset())
    assert {"ext_id": sitemap._ext_id(OHNE_JP), "verworfen": True} in stellen
    assert "kein_bewerben: 1" in capsys.readouterr().out


def test_jobposting_hat_vorrang_vor_rueckfall(monkeypatch):
    seite = _lies("sitemap_dm.html").replace("</body>", '<a href="/bewerben">Jetzt bewerben</a></body>')
    _standard(monkeypatch, **{DM: seite})
    s = next(s for s in ADAPTER["sitemap"](ATS_ID) if s.get("url") == DM)
    assert "ort_unbekannt" not in s  # JSON-LD-Pfad, kein Rückfall


def test_stelle_selbst_bleibt_ohne_rueckfall():
    # eightfold/phenom nutzen _stelle direkt: dort kein Rückfall
    with pytest.raises(sitemap.KeinJobPosting):
        sitemap._stelle((FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8"), OHNE_JP, "x", "2026-12-26")


def test_rueckfall_treffer_reicht_fuer_marker_ohne_jedes_jsonld(monkeypatch):
    gut, blog = _job(1), _job(2)
    _fake(monkeypatch, {SITEMAP: _sitemap(gut, blog), gut: _lies("stellenseite_bewerben.html"), blog: _lies("stellenseite_blog.html")})
    stellen = sitemap.hole_stellen(ATS_ID, verworfen=frozenset())
    assert [s["url"] for s in stellen if "titel" in s] == [gut]
    assert {"ext_id": sitemap._ext_id(blog), "verworfen": True} in stellen
