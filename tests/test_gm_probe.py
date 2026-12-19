"""Probe Google/Microsoft (Plan 2026-12-18 Task 1): Attrappen mit erfundenen Werten, kein Netz."""
from types import SimpleNamespace as S

import requests

from scraper import gm_probe

GEHEIM = "GEHEIMER-BESCHREIBUNGSTEXT-" * 5


def antwort(daten=None, text="", status=200):
    return S(status_code=status, text=text or "", headers={}, json=lambda: daten)


def fehler429(wartezeit="120"):
    return requests.HTTPError(response=S(status_code=429, headers={"Retry-After": wartezeit}))


def ms_suche(n=4):
    jobs = [{"id": 1000 + i, "name": f"Titel {i}", "positionUrl": f"/careers/job/{1000 + i}",
             "detailUrl": f"/api/pcsx/position_details?position_id={1000 + i}", "geheim": GEHEIM} for i in range(n)]
    return {"status": 200, "data": {"count": 77, "positions": jobs}}


def log_sammler():
    zeilen = []
    return zeilen, zeilen.append


def test_geruest_nennt_nur_schluessel_und_typen():
    g = "\n".join(gm_probe.geruest({"a": {"b": [{"c": GEHEIM, "d": 5}]}, "e": None}))
    assert GEHEIM not in g and "a.b: list[1]" in g and "a.b[].c: str" in g and "a.b[].d: int" in g and "e: null" in g


def test_microsoft_zwei_abrufe_drei_titel_kein_text():
    urls = []
    def hole(url, **kw):
        urls.append(url)
        if "position_details" in url:
            return antwort({"positions": [{"jobDescription": GEHEIM, "name": "Detail"}]})
        return antwort(ms_suche())
    zeilen, log = log_sammler()
    gm_probe.microsoft(hole, log)
    protokoll = "\n".join(zeilen)
    assert len(urls) == 2 and "page=" not in "".join(urls)
    assert urls[1].startswith("https://apply.careers.microsoft.com/api/pcsx/position_details")
    assert "Titel 0" in protokoll and "Titel 2" in protokoll and "Titel 3" not in protokoll
    assert GEHEIM not in protokoll and "77" in protokoll and f"{len(GEHEIM)}" in protokoll


def test_microsoft_nimmt_positions_statt_laengerer_filterliste():
    # Probe-Lauf 50509089558: eine Filterliste mit 50 Optionen war länger als die Stellenliste
    daten = ms_suche()
    daten["data"]["filterDef"] = {"allFilters": [{"title": "Ort", "options": [{"label": f"Ort {i}"} for i in range(50)]}]}
    urls = []
    def hole(url, **kw):
        urls.append(url)
        return antwort(daten if len(urls) == 1 else {})
    zeilen, log = log_sammler()
    gm_probe.microsoft(hole, log)
    protokoll = "\n".join(zeilen)
    assert "Titel 0" in protokoll and "Seitengröße: 4" in protokoll and len(urls) == 2


def test_microsoft_429_beendet_ohne_zweiten_abruf():
    urls = []
    def hole(url, **kw):
        urls.append(url)
        raise fehler429("90")
    zeilen, log = log_sammler()
    gm_probe.microsoft(hole, log)
    assert len(urls) == 1 and "Retry-After: 90" in "\n".join(zeilen)


def test_microsoft_detail_429_wird_nicht_wiederholt():
    urls = []
    def hole(url, **kw):
        urls.append(url)
        if len(urls) == 1:
            return antwort(ms_suche())
        raise fehler429("5")
    zeilen, log = log_sammler()
    gm_probe.microsoft(hole, log)
    assert len(urls) == 2 and "Retry-After: 5" in "\n".join(zeilen)


def test_google_linkzaehler_zaehlt_verschiedene_stellen():
    html = ('<a href="jobs/results/123456-a-b?x=1">A</a><a href="jobs/results/123456-a-b?x=2">A</a>'
            '<a href="jobs/results/777-c">C</a>')
    assert gm_probe.google_links(html) == ["jobs/results/123456-a-b", "jobs/results/777-c"]
    assert gm_probe.google_links("<html>nichts</html>") == []


def test_google_roh_mit_links_ohne_browser_und_ohne_page():
    html = ('<script>AF_initDataCallback({});</script><h3>Titel A</h3><h3>Titel B</h3><h3>Titel C</h3><h3>Titel D</h3>'
            '<a href="jobs/results/11-x">x</a><span>2026-12-10</span><span>2026-12-09</span>')
    urls = []
    def hole(url, **kw):
        urls.append(url)
        if len(urls) == 1:
            return antwort(text=html)
        return antwort(text='<script type="application/ld+json">{"@type":"JobPosting","title":"T","zusatz":1}</script>')
    def browser(url, pruefe):
        raise AssertionError("kein Browser nötig")
    zeilen, log = log_sammler()
    gm_probe.google(hole, browser, log)
    protokoll = "\n".join(zeilen)
    assert len(urls) == 2 and not any("page=" in u for u in urls) and urls[0].endswith("location=Germany&sort_by=date")
    assert "Titel C" in protokoll and "Titel D" not in protokoll and "AF_initDataCallback: ja" in protokoll
    assert "absteigend" in protokoll and "zusatz" in protokoll


def test_google_ohne_links_nimmt_browser_und_liest_detail():
    urls, browser_urls = [], []
    def hole(url, **kw):
        urls.append(url)
        if len(urls) == 1:
            return antwort(text="<html>leer</html>")
        return antwort(text="<html>ohne ld</html>")
    def browser(url, pruefe):
        browser_urls.append(url)
        return {"jobposting": None, "titel": "", "text": "", "links": ["https://www.google.com/about/careers/applications/jobs/results/55-z"]}
    zeilen, log = log_sammler()
    gm_probe.google(hole, browser, log)
    assert len(browser_urls) == 1 and "page=" not in browser_urls[0]
    assert urls[1].endswith("/jobs/results/55-z") and "JSON-LD: nein" in "\n".join(zeilen)


def test_google_429_roh_beendet_teil():
    urls = []
    def hole(url, **kw):
        urls.append(url)
        raise fehler429("300")
    def browser(url, pruefe):
        raise AssertionError("nach 429 kein Browser")
    zeilen, log = log_sammler()
    gm_probe.google(hole, browser, log)
    assert len(urls) == 1 and "Retry-After: 300" in "\n".join(zeilen)


def test_google_browser_429_beendet_teil():
    def hole(url, **kw):
        return antwort(text="<html></html>")
    def browser(url, pruefe):
        raise ValueError("HTTP 429")
    zeilen, log = log_sammler()
    gm_probe.google(hole, browser, log)
    assert "429" in "\n".join(zeilen) and "keine Wiederholung" in "\n".join(zeilen)
