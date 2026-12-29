import pytest
import requests

from scraper import http

UA = "jobradar/1.0"  # Q909: kein Repo-Link, der über Commits zum Nutzer führt


class Antwort:
    def __init__(self, status=200, text=""):
        self.status_code, self.text = status, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


@pytest.fixture(autouse=True)
def sauber(monkeypatch):
    http._robots.clear()
    http._zuletzt.clear()
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    yield


def fake_get(robots_text="", aufrufe=None):
    def get(url, **kw):
        if aufrufe is not None:
            aufrufe.append((url, kw))
        if url.endswith("/robots.txt"):
            return Antwort(200, robots_text)
        return Antwort(200, "ok")
    return get


def test_frist_keine_neue_anfrage(monkeypatch):
    # Lauf 48099876705: Einrichtungs-Budget griff nur zwischen Firmen; nach der Frist geht keine Anfrage mehr raus
    import time
    aufrufe = []
    monkeypatch.setattr(requests, "get", fake_get("User-agent: *\nAllow: /\n", aufrufe))
    with http.frist(time.monotonic() - 1):
        with pytest.raises(http.FristAbgelaufen):
            http.hole("https://frist.example/x")
    assert aufrufe == [] and not issubclass(http.FristAbgelaufen, Exception)  # kein `except Exception` schluckt sie
    assert http.hole("https://frist.example/x").text == "ok"  # nach dem Block wieder ohne Frist


def test_robots_verbot_wirft(monkeypatch):
    monkeypatch.setattr(requests, "get", fake_get("User-agent: *\nDisallow: /privat\n"))
    with pytest.raises(http.VerbotenDurchRobots):
        http.hole("https://example.com/privat/x")
    assert http.hole("https://example.com/offen").text == "ok"


def test_wartet_pro_domain(monkeypatch):
    schlaf = []
    monkeypatch.setattr(requests, "get", fake_get())
    monkeypatch.setattr(http.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(http.time, "sleep", schlaf.append)
    http.hole("https://example.com/a")
    http.hole("https://example.com/b")
    assert schlaf and max(schlaf) >= 1


def test_user_agent_gesetzt(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(requests, "get", fake_get(aufrufe=aufrufe))
    http.hole("https://example.com/a")
    assert aufrufe and all(kw["headers"]["User-Agent"] == UA for _, kw in aufrufe)
    assert all(kw["timeout"] == 30 for _, kw in aufrufe)


def test_robots_404_alles_erlaubt(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **kw: Antwort(404) if url.endswith("/robots.txt") else Antwort(200, "ok"))
    assert http.hole("https://example.com/x").text == "ok"


def test_robots_503_wirft(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, **kw: Antwort(503))
    with pytest.raises(http.RobotsNichtErreichbar):
        http.hole("https://example.com/x")


def test_robots_netzfehler_wirft(monkeypatch):
    def get(url, **kw):
        raise requests.ConnectionError("weg")
    monkeypatch.setattr(requests, "get", get)
    with pytest.raises(http.RobotsNichtErreichbar):
        http.hole("https://example.com/x")


def test_pause_gilt_je_firma_ueber_unteradressen(monkeypatch):
    # Review 2026-11-24 Befund 6: www./jobs./karriere. derselben Firma teilen sich die Sekunde
    assert http.registrierbare_domain("jobs.firma.de") == http.registrierbare_domain("www.firma.de") == "firma.de"
    assert http.registrierbare_domain("careers.firma.co.uk") == "firma.co.uk"
    assert http.registrierbare_domain("jobs.firma.org.uk") == "firma.org.uk"
    schlaf = []
    monkeypatch.setattr(http.time, "sleep", schlaf.append)
    monkeypatch.setattr(http.requests, "get", lambda *a, **k: None)
    http._zuletzt.clear()
    http._get("https://www.firma.de", "https://www.firma.de/")
    http._get("https://jobs.firma.de", "https://jobs.firma.de/")
    assert schlaf and schlaf[0] > 0


def test_sende_post_mit_robots_pause_und_user_agent(monkeypatch):
    aufrufe, posts = [], []
    monkeypatch.setattr(requests, "get", fake_get("User-agent: *\nDisallow: /privat\n", aufrufe))

    def post(url, **kw):
        posts.append((url, kw))
        return Antwort(200, "{}")
    monkeypatch.setattr(requests, "post", post)
    schlaf = []
    monkeypatch.setattr(http.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(http.time, "sleep", schlaf.append)
    assert http.sende("https://example.com/widgets", {"a": 1}).status_code == 200
    url, kw = posts[0]
    assert kw["json"] == {"a": 1} and kw["headers"]["User-Agent"] == UA and kw["timeout"] == 30 and kw["allow_redirects"] is False
    assert aufrufe and aufrufe[0][0].endswith("/robots.txt")  # robots.txt zuerst
    assert schlaf and max(schlaf) >= 1  # Pause je Domain gilt auch für POST
    with pytest.raises(http.VerbotenDurchRobots):
        http.sende("https://example.com/privat/widgets", {})
    assert len(posts) == 1


def test_sende_folgt_keiner_weiterleitung(monkeypatch):
    monkeypatch.setattr(requests, "get", fake_get())

    class Weiter(Antwort):
        headers = {"Location": "https://example.com/anders"}

        def close(self):
            pass
    monkeypatch.setattr(requests, "post", lambda url, **kw: Weiter(302))
    with pytest.raises(ValueError):
        http.sende("https://example.com/widgets", {})


def test_sende_mit_ip_bindung_nur_gepinnt(monkeypatch):
    monkeypatch.setattr(requests, "get", fake_get())
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("kein ungepinnter POST mit IP-Bindung"))
    monkeypatch.setattr(http, "_get_gepinnt", lambda url: Antwort(404))  # robots.txt: 404 = alles erlaubt
    gepostet = []
    monkeypatch.setattr(http, "_post_gepinnt", lambda url, daten: gepostet.append((url, daten)) or Antwort(200, "{}"))
    with http.zielschutz(lambda u: None, gepinnt=True):
        assert http.sende("https://example.com/widgets", {"a": 1}).status_code == 200
    assert gepostet == [("https://example.com/widgets", {"a": 1})]


def _gleichzeitig(monkeypatch, basen):
    """Höchste Zahl gleichzeitiger Anfragen, wenn je Basis ein Thread _get aufruft."""
    import threading
    stand = {"jetzt": 0, "max": 0}
    sperre = threading.Lock()
    alle_da = threading.Event()  # gesetzt, sobald alle Basen gleichzeitig in get sind

    def get(*a, **k):
        with sperre:
            stand["jetzt"] += 1
            stand["max"] = max(stand["max"], stand["jetzt"])
            if stand["jetzt"] == len(basen):
                alle_da.set()
        # parallel: weiter, sobald alle drin sind; seriell: läuft in die Frist. Eine feste Wartezeit (0,1 s)
        # flackerte, wenn der zweite Faden unter Last später startete. time.sleep ist im Fixture abgeschaltet.
        alle_da.wait(1.0)
        with sperre:
            stand["jetzt"] -= 1
    monkeypatch.setattr(http.requests, "get", get)
    threads = [threading.Thread(target=http._get, args=(b, b + "/")) for b in basen]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return stand["max"]


def test_gleiche_domain_nie_parallel(monkeypatch):
    # F4a: mehrere Firmen laufen in Threads; eine Domain bekommt trotzdem nur eine Anfrage zur Zeit
    assert _gleichzeitig(monkeypatch, ["https://jobs.firma.de", "https://www.firma.de"]) == 1


def test_verschiedene_domains_parallel(monkeypatch):
    assert _gleichzeitig(monkeypatch, ["https://a.de", "https://b.de"]) == 2


def test_robots_ausnahme_nur_commoncrawl_index(monkeypatch):
    # Q702: Betreiber erlaubt die CDX-API trotz „Disallow: /“; nur dieser Host und nur Index-Pfade
    monkeypatch.setattr(requests, "get", fake_get("User-agent: *\nDisallow: /\n"))
    assert http.hole("https://index.commoncrawl.org/CC-MAIN-2026-47-index?url=x").text == "ok"
    # Lauf 48129751724: robots.txt erlaubt collinfo.json ausdrücklich, aber robotparser nimmt die erste Regel („Disallow: /“)
    assert http.hole("https://index.commoncrawl.org/collinfo.json").text == "ok"
    for verboten in ("https://index.commoncrawl.org/anders", "https://example.com/CC-MAIN-2026-47-index"):
        with pytest.raises(http.VerbotenDurchRobots):
            http.hole(verboten)


def test_workday_rechtlich_gesperrt_ohne_abruf(monkeypatch):
    # Q708: auch robots.txt und Weiterleitungsziele werden nie angefragt; wie ein Jobportal behandelt
    aufrufe = []
    monkeypatch.setattr(requests, "get", fake_get("User-agent: *\nAllow: /\n", aufrufe))
    for url in ("https://nxp.myworkdayjobs.com/careers/siteMap.xml", "https://x.wd3.myworkdaysite.com/recruiting/x",
                "https://careers.smartrecruiters.com/Muster"):
        with pytest.raises(http.RechtlichGesperrt):
            http.hole(url)
    assert aufrufe == [] and issubclass(http.RechtlichGesperrt, http.Jobportal)
    assert not http.rechtlich_gesperrt("myworkdayjobs.com.example") and http.rechtlich_gesperrt("A.MyWorkdayJobs.com.")
