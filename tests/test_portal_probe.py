import pytest
import requests

from scraper import http, portal_probe as pp

PHENOM = '<script>phApp.ddo = {"siteConfig": {}};</script>'
RADANCY = '<link href="https://tbcdn.talentbrew.com/x.css"><div class="TalentBrew">'
WORKDAY = '<a href="https://x.wd5.myworkdayjobs.com/de-DE/site">Jobs</a>'


def test_plattform_erkennt_beispiele():
    assert pp.plattform("<html>" + PHENOM) == "phenom"
    assert pp.plattform("<html>" + RADANCY) == "radancy"
    assert pp.plattform("<html>" + WORKDAY) == "workday"
    assert pp.plattform("<html><body>Hallo</body></html>") == "unbekannt"
    assert pp.plattform("") == "unbekannt"
    assert pp.plattform(None) == "unbekannt"


@pytest.mark.parametrize("name", ["Deutschland", "Germany", "DE", "germany", " Deutschland "])
def test_deutschland_wert_varianten(name):
    f = {"country": [{"name": name, "count": 12}, {"name": "France", "count": 3}]}
    assert pp.deutschland_wert(f) == name.strip()


def test_deutschland_wert_ohne_treffer():
    assert pp.deutschland_wert({"country": [{"name": "France", "count": 3}, {"name": "Denmark", "count": 1}]}) is None
    assert pp.deutschland_wert({"category": [{"name": "Germany", "count": 1}]}) is None
    assert pp.deutschland_wert({}) is None
    assert pp.deutschland_wert({"country": []}) is None


def test_facetten_aus_aggregations_liste():
    antwort = {"refineSearch": {"totalHits": 40, "data": {"jobs": [{"title": "A"}], "aggregations": [
        {"field": "country", "value": {"Germany": 12, "France": 3}},
        {"field": "city", "value": [{"name": "Berlin", "count": 2}]}]}}}
    f = pp.facetten_aus(antwort)
    assert f["country"] == [{"name": "Germany", "count": 12}, {"name": "France", "count": 3}]
    assert f["city"] == [{"name": "Berlin", "count": 2}]
    assert pp.deutschland_wert(f) == "Germany"
    assert pp.facetten_aus({}) == {}


def test_antwort_zahlen():
    a = {"refineSearch": {"totalHits": 40, "hits": 10, "data": {"jobs": [{"title": "Eins"}, {"title": "Zwei"}, {"title": "Drei"}, {"title": "Vier"}]}}}
    assert pp.treffer(a) == (40, ["Eins", "Zwei", "Drei"])
    assert pp.treffer({}) == (None, [])


def test_phenom_basis_aus_adresse():
    assert pp.phenom_basis("https://careers.abb/dach/de/sitemap_index.xml#/job/") == ("https://careers.abb/dach/de", "dach", "de")
    assert pp.phenom_basis("https://jobs.thermofisher.com/de/de/sitemap_index.xml#/job/")[0] == "https://jobs.thermofisher.com/de/de"
    assert pp.phenom_basis("https://jobs.sap.com/sitemap.xml#/jobs/") is None
    assert pp.phenom_basis("https://careers.hitachi.com/sitemap.xml") is None


def test_widgets_koerper():
    k = pp.widgets_koerper("dach", "de", None)
    assert k["size"] == 10 and k["ddoKey"] == "refineSearch" and k["lang"] == "de_dach" and k["country"] == "dach"
    assert k["selected_fields"] == {}
    assert pp.widgets_koerper("dach", "de", "Germany")["selected_fields"] == {"country": ["Germany"]}


def test_radancy_ortslink_und_zahl_und_titel():
    html = ('<a href="/en/sitemap">Karte</a><a href="/en/location/united-states-jobs/1/2/3">US</a>'
            '<a href="/en/location/germany-jobs/4/5/2921044">Deutschland</a>')
    assert pp.ortsseiten_link(html, "https://jobs.x.com") == "https://jobs.x.com/en/location/germany-jobs/4/5/2921044"
    assert pp.ortsseiten_link("<a href='/job/x'>x</a>", "https://jobs.x.com") is None
    seite = ('<section data-total-results="123"><a href="/job/muenchen/a/1/2"><h2>Ingenieur (m/w/d)</h2></a>'
             '<a href="/job/berlin/b/1/3"><h2>Analyst &amp; Co</h2></a></section>')
    assert pp.radancy_zahl(seite) == 123
    assert pp.radancy_titel(seite) == ["Ingenieur (m/w/d)", "Analyst & Co"]
    assert pp.radancy_zahl("<p>nichts</p>") is None


def test_auswahl_standard_alle_namen_anzahl():
    firmen = [
        {"name": "A", "ats_id": "https://a.com/dach/de/sitemap_index.xml#/job/"},
        {"name": "B", "ats_id": "https://b.com/sitemap.xml#/job/"},
        {"name": "ABB", "ats_id": "https://careers.abb/sitemap.xml#/job/"},
        {"name": "ABB Zwei", "ats_id": "https://careers.abb/sitemap.xml#/job/"},
        {"name": "Thales Group", "ats_id": "https://t.com/sitemap.xml#/job/"},
        {"name": "C", "ats_id": "https://c.com/sitemap.xml#/job/"},
    ]
    namen = lambda eingabe: [g["namen"] for g in pp.auswahl(firmen, eingabe)]
    assert namen("") == [["A"], ["ABB", "ABB Zwei"], ["Thales Group"]]
    assert namen("standard") == namen("")
    assert [n[0] for n in namen("alle")] == ["A", "B", "ABB", "Thales Group", "C"]
    assert namen("2") == [["A"], ["B"]]
    assert namen("B, C") == [["B"], ["C"]]
    assert namen("abb zwei") == [["ABB", "ABB Zwei"]]


def test_nur_aktive_sitemap_firmen():
    z = [{"name": "X", "aktiv": "ja", "status": "aktiv", "ats_typ": "sitemap", "ats_id": "https://x.de/s.xml"},
         {"name": "Y", "aktiv": "nein", "status": "aktiv", "ats_typ": "sitemap", "ats_id": "https://y.de/s.xml"},
         {"name": "Z", "aktiv": "ja", "status": "offen", "ats_typ": "sitemap", "ats_id": "https://z.de/s.xml"},
         {"name": "W", "aktiv": "ja", "status": "aktiv", "ats_typ": "greenhouse", "ats_id": "w"}]
    assert [f["name"] for f in pp.aktive_sitemap_firmen(z)] == ["X"]


class Resp:
    def __init__(self, text="", js=None, status=200):
        self.text, self._js, self.status_code = text, js, status

    def json(self):
        return self._js


def _gruppe(ats="https://careers.abb/dach/de/sitemap_index.xml#/job/"):
    return {"namen": ["ABB"], "careers_url": "https://careers.abb/global/en", "ats_id": ats}


def test_pruefe_firma_phenom_hoechstens_vier_anfragen(monkeypatch):
    log = []
    unfiltert = {"refineSearch": {"totalHits": 50, "data": {"jobs": [], "aggregations": [{"field": "country", "value": {"Germany": 9}}]}}}
    gefiltert = {"refineSearch": {"totalHits": 9, "data": {"jobs": [{"title": "T1"}, {"title": "T2"}, {"title": "T3"}, {"title": "T4"}]}}}
    bodies = []
    monkeypatch.setattr(pp.http, "_darf", lambda basis, url, pruefe=None: True)
    monkeypatch.setattr(pp.http, "hole", lambda url, pruefe=None: (log.append(("GET", url)), Resp(PHENOM))[1])

    def sende(url, daten, pruefe=None):
        log.append(("POST", url))
        bodies.append(daten)
        return Resp(js=gefiltert if daten["selected_fields"] else unfiltert)
    monkeypatch.setattr(pp.http, "sende", sende)
    z = pp.pruefe_firma(_gruppe())
    assert len(log) == 3 and log[1][1] == "https://careers.abb/dach/de/widgets"
    assert bodies[1]["selected_fields"] == {"country": ["Germany"]}
    assert z.startswith("ABB | phenom | ja | 50 | 9 | T1; T2; T3")


def test_pruefe_firma_phenom_robots_gesperrt_keine_widgets_anfrage(monkeypatch):
    monkeypatch.setattr(pp.http, "_darf", lambda basis, url, pruefe=None: False)
    monkeypatch.setattr(pp.http, "hole", lambda url, pruefe=None: Resp(PHENOM))
    monkeypatch.setattr(pp.http, "sende", lambda *a, **k: pytest.fail("robots verbietet es"))
    assert pp.pruefe_firma(_gruppe()).startswith("ABB | phenom | nein | - | - |")


def test_pruefe_firma_phenom_ohne_deutschland_facette(monkeypatch):
    unfiltert = {"refineSearch": {"totalHits": 50, "data": {"jobs": [], "aggregations": [{"field": "country", "value": {"France": 9}}]}}}
    monkeypatch.setattr(pp.http, "_darf", lambda basis, url, pruefe=None: True)
    monkeypatch.setattr(pp.http, "hole", lambda url, pruefe=None: Resp(PHENOM))
    aufrufe = []
    monkeypatch.setattr(pp.http, "sende", lambda url, daten, pruefe=None: (aufrufe.append(1), Resp(js=unfiltert))[1])
    z = pp.pruefe_firma(_gruppe())
    assert len(aufrufe) == 1 and z.startswith("ABB | phenom | ja | 50 | keine Deutschland-Facette |")


def test_pruefe_firma_radancy(monkeypatch):
    start = RADANCY + '<a href="/en/location/germany-jobs/4/5/2921044">DE</a>'
    seite = '<div data-total-results="77"><a href="/job/a/b/1/2"><h2>Eins</h2></a></div>'
    abrufe = []

    def hole(url, pruefe=None):
        abrufe.append(url)
        return Resp(seite if "/location/" in url else start)
    monkeypatch.setattr(pp.http, "_darf", lambda basis, url, pruefe=None: True)
    monkeypatch.setattr(pp.http, "hole", hole)
    z = pp.pruefe_firma({"namen": ["R"], "careers_url": "https://jobs.r.com", "ats_id": "https://jobs.r.com/sitemap.xml#/job/"})
    assert abrufe == ["https://jobs.r.com", "https://jobs.r.com/en/location/germany-jobs/4/5/2921044"]
    assert z.startswith("R | radancy | ja | - | 77 | Eins")


def test_pruefe_firma_radancy_ortslink_aus_sitemap_seite(monkeypatch):
    abrufe = []

    def hole(url, pruefe=None):
        abrufe.append(url)
        return Resp('<a href="/en/location/germany-jobs/4/5/6">DE</a>' if url.endswith("/en/sitemap") else RADANCY)
    monkeypatch.setattr(pp.http, "_darf", lambda basis, url, pruefe=None: True)
    monkeypatch.setattr(pp.http, "hole", hole)
    pp.pruefe_firma({"namen": ["R"], "careers_url": "https://jobs.r.com", "ats_id": "x"})
    assert len(abrufe) == 3
    assert abrufe[-1] == "https://jobs.r.com/en/location/germany-jobs/4/5/6"


def test_pruefe_firma_fehler_wird_zeile_und_kippt_nichts(monkeypatch):
    monkeypatch.setattr(pp.http, "hole", lambda url, pruefe=None: (_ for _ in ()).throw(requests.ConnectionError("x")))
    z = pp.pruefe_firma(_gruppe())
    assert z.startswith("ABB | Fehler (ConnectionError)")


def test_unbekannt_nur_startseite(monkeypatch):
    abrufe = []
    monkeypatch.setattr(pp.http, "hole", lambda url, pruefe=None: (abrufe.append(url), Resp("<html></html>"))[1])
    monkeypatch.setattr(pp.http, "sende", lambda *a, **k: pytest.fail("kein POST"))
    z = pp.pruefe_firma(_gruppe("https://x.de/sitemap.xml"))
    assert len(abrufe) == 1 and z.startswith("ABB | unbekannt |")


def test_main_nur_firmen_aus_csv_und_zeitgrenze(monkeypatch, capsys):
    firmen = [{"name": f"F{i}", "aktiv": "ja", "status": "aktiv", "ats_typ": "sitemap", "careers_url": "https://x.de", "ats_id": f"https://x{i}.de/s.xml"} for i in range(3)]
    monkeypatch.setattr(pp, "lade_unternehmen", lambda p: firmen)
    zeit = iter([0, 0, 0, 99999, 99999, 99999, 99999])
    monkeypatch.setattr(pp.time, "monotonic", lambda: next(zeit))
    monkeypatch.setattr(pp, "pruefe_firma", lambda g: f"{g['namen'][0]} | ok")
    pp.main("alle")
    out = capsys.readouterr().out
    assert "F0 | ok" in out and "F2 | ok" not in out and "Zeitgrenze" in out


def test_adapter_modus_nutzt_sitemap_als_bekannte(monkeypatch, capsys):
    """Echter-Test-Modus (CLAUDE.md 9): bekannte = Sitemap-Kennungen mit /job/, Adapter unter Probegrenzen + Zielschutz."""
    from scraper.ats import phenom, sitemap
    aufrufe = {}
    monkeypatch.setattr(sitemap, "_urls", lambda s, index_aufloesen=True: [
        "https://careers.x.example/de/de/job/R1/Analyst", "https://careers.x.example/de/de/ueber-uns"])

    def hole(ats_id, bekannte=frozenset()):
        aufrufe.update(ats_id=ats_id, bekannte=bekannte, max_neu=sitemap.MAX_NEU, gepinnt=http._ipbindung.get())
        return [{"ext_id": "de-de-job-R1-Analyst", "unveraendert": True},
                {"ext_id": "n", "titel": "Controller (m/w/d)", "ort": "München"}, {"uebersprungen": "vertagt"}]
    monkeypatch.setattr(phenom, "hole_stellen", hole)
    firmen = [{"name": "X AG", "ats_id": "https://careers.x.example/de/de/sitemap.xml#/job/", "careers_url": "", "aktiv": "ja",
               "status": "aktiv", "ats_typ": "sitemap"}]
    monkeypatch.setattr(pp, "lade_unternehmen", lambda _p: firmen)
    pp.main("adapter:X AG")
    aus = capsys.readouterr().out
    assert aufrufe == {"ats_id": "https://careers.x.example/de/de", "bekannte": frozenset({"de-de-job-R1-Analyst"}),
                       "max_neu": 20, "gepinnt": True}
    assert "X AG | adapter | bekannt 1 | wiedererkannt 1 | neu geladen 1 | vertagt | Controller (m/w/d) (München)" in aus


def test_adapter_modus_fehler_mit_grund(monkeypatch, capsys):
    from scraper.ats import phenom, sitemap
    monkeypatch.setattr(sitemap, "_urls", lambda s, index_aufloesen=True: [])
    monkeypatch.setattr(phenom, "hole_stellen", lambda a, bekannte=frozenset(): (_ for _ in ()).throw(LookupError("Phenom: keine Deutschland-Auswahl im Portal")))
    monkeypatch.setattr(pp, "lade_unternehmen", lambda _p: [{"name": "Y", "ats_id": "https://y.example/de/de/sitemap.xml",
                                                              "careers_url": "", "aktiv": "ja", "status": "aktiv", "ats_typ": "sitemap"}])
    pp.main("adapter:y")
    assert "Y | adapter | Fehler (LookupError: Phenom: keine Deutschland-Auswahl im Portal)" in capsys.readouterr().out


def test_adapter_modus_haelt_3_wiedererkannte_zurueck_wenn_nichts_neu(monkeypatch, capsys):
    """Probe 47643861108: alles wiedererkannt = keine Beispieltitel (CLAUDE.md 9) und Detailseiten-Weg ungeprüft."""
    from scraper.ats import phenom, sitemap
    urls = [f"https://careers.x.example/de/de/job/R{i}/Analyst-{i}" for i in range(5)]
    monkeypatch.setattr(sitemap, "_urls", lambda s, index_aufloesen=True: urls)
    aufrufe = []

    def hole(ats_id, bekannte=frozenset()):
        aufrufe.append(bekannte)
        alle = sorted(sitemap._ext_id(u) for u in urls)
        return ([{"ext_id": k, "unveraendert": True} for k in alle if k in bekannte]
                + [{"ext_id": k, "titel": f"Analyst {k[-1]}", "ort": "München"} for k in alle if k not in bekannte])
    monkeypatch.setattr(phenom, "hole_stellen", hole)
    monkeypatch.setattr(pp, "lade_unternehmen", lambda _p: [{"name": "X AG", "ats_id": "https://careers.x.example/de/de/sitemap.xml#/job/",
                                                              "careers_url": "", "aktiv": "ja", "status": "aktiv", "ats_typ": "sitemap"}])
    pp.main("adapter:X AG")
    aus = capsys.readouterr().out
    assert [len(b) for b in aufrufe] == [5, 2]
    assert "X AG | adapter | bekannt 5 | wiedererkannt 5 | neu geladen 0 (3 zurückgehalten, 3 geladen) | vollständig | Analyst 0 (München); Analyst 1" in aus


def test_adapter_modus_fehlergrund_bis_300_zeichen(monkeypatch, capsys):
    """Die Schutzmeldung des Adapters trägt Beispielkennungen; 120 Zeichen schnitten sie ab."""
    from scraper.ats import phenom, sitemap
    grund = "Phenom: keine der 140 offenen Stellen " + "x" * 200 + " ENDE"
    monkeypatch.setattr(sitemap, "_urls", lambda s, index_aufloesen=True: [])
    monkeypatch.setattr(phenom, "hole_stellen", lambda a, bekannte=frozenset(): (_ for _ in ()).throw(LookupError(grund)))
    monkeypatch.setattr(pp, "lade_unternehmen", lambda _p: [{"name": "Y", "ats_id": "https://y.example/de/de/sitemap.xml",
                                                              "careers_url": "", "aktiv": "ja", "status": "aktiv", "ats_typ": "sitemap"}])
    pp.main("adapter:y")
    assert "ENDE)" in capsys.readouterr().out


def test_auswahl_namen_mit_komma_per_semikolon():
    """Task 1 Radancy: „PALO ALTO NETWORKS, INC.“ enthält ein Komma; mit Semikolon getrennt bleibt der Name ganz."""
    firmen = [{"name": "PALO ALTO NETWORKS, INC.", "ats_id": "https://jobs.p.example/sitemap.xml#/job/"},
              {"name": "BARCLAYS PLC", "ats_id": "https://search.jobs.b.example/sitemap.xml#/job/"},
              {"name": "Andere", "ats_id": "https://a.example/sitemap.xml"}]
    assert [g["namen"] for g in pp.auswahl(firmen, "PALO ALTO NETWORKS, INC.; Barclays PLC")] == [
        ["PALO ALTO NETWORKS, INC."], ["BARCLAYS PLC"]]
