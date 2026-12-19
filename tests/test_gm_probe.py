"""Probe Google/Microsoft (Plan 2026-12-18 Task 1): Attrappen mit erfundenen Werten, kein Netz."""
import json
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


def google_af(volltext=GEHEIM):
    """Synthetische Skriptdaten nach Art von Googles Positionsfeldern: Reihe von Stellen, Feld 1 = Titel."""
    stellen = [["111", "Titel A", "https://www.google.com/about/careers/applications/jobs/results/111-a",
                [["Ort Eins, Germany"]], [1765000000, 0], volltext],
               ["222", "Titel B", None, [["Ort Zwei, Germany"]], [1764000000, 0], "kurz"],
               ["333", "Titel C", None, [], None, "x"]]
    return ("<script>AF_initDataCallback({key: 'ds:0', hash: '1', data:" + json.dumps([stellen, 3]) + ", sideChannel: {}});</script>"
            "<script>AF_initDataCallback({key: 'ds:1', hash: '2', data:function(){return [1]}, sideChannel: {}});</script>")


def test_af_daten_liest_bloecke_und_markiert_unlesbare():
    daten = gm_probe.af_daten(google_af())
    assert list(daten) == ["ds:0", "ds:1"] and isinstance(daten["ds:1"], ValueError) and daten["ds:0"][1] == 3
    assert gm_probe.af_daten("<script>AF_initDataCallback({});</script>") == {}


def test_form_nennt_typen_und_laengen_nie_werte():
    zeilen = gm_probe.form([[["111", "Titel A", 1765000000, None, True], ["222", "Titel B", 1, None, False],
                             ["3", "C", 2, None, True]], 3], "ds:0")
    assert zeilen[:3] == ["ds:0: list[2]", "ds:0[0]: list[3]", "ds:0[0][0]: list[5]"]
    assert "ds:0[0][0][1]: str(7)" in zeilen and "ds:0[0][0][2]: int(10 Ziffern)" in zeilen
    assert "ds:0[0][0][3]: null" in zeilen and "ds:0[0][0][4]: bool" in zeilen and "ds:0[1]: int(1 Ziffern)" in zeilen
    assert not any(z.startswith("ds:0[0][1]") for z in zeilen)  # Reihe gleich gebauter Einträge: nur der erste
    assert "Titel" not in "\n".join(zeilen) and "111" not in "\n".join(zeilen)


def test_google_protokolliert_aufbau_der_skriptdaten_ohne_text():
    liste = (google_af() + "<h3>Titel A</h3><h3>Titel B</h3><h3>Titel C</h3>"
             '<a href="jobs/results/111-a">A</a><a href="jobs/results/222-b">B</a>')
    detail = ("<script>AF_initDataCallback({key: 'ds:0', hash: '1', data:"
              + json.dumps([["111", "Titel A", [["Ort Eins, Germany"]], GEHEIM]]) + ", sideChannel: {}});</script>")
    urls = []
    def hole(url, **kw):
        urls.append(url)
        return antwort(text=liste if len(urls) == 1 else detail)
    def browser(url, pruefe):
        raise AssertionError("kein Browser nötig")
    zeilen, log = log_sammler()
    gm_probe.google(hole, browser, log)
    protokoll = "\n".join(zeilen)
    assert len(urls) == 2  # kein zusätzlicher Abruf
    assert "Liste AF-Blöcke: ds:0 (list), ds:1 (nicht lesbar: Expecting value, Zeichen 0 im Block)" in protokoll and "Liste Aufbau ds:0" in protokoll
    assert "Titel → ds:0[0][0][1], ds:0[0][1][1], ds:0[0][2][1]" in protokoll
    assert "Stellen-ID → ds:0[0][0][0]" in protokoll and "Datum → ds:0[0][0][4][0], ds:0[0][1][4][0]" in protokoll
    assert "Ort → ds:0[0][0][3][0][0], ds:0[0][1][3][0][0]" in protokoll and "Link → ds:0[0][0][2]" in protokoll
    assert f"längste Texte → ds:0[0][0][5] ({len(GEHEIM)})" in protokoll
    assert "Detail AF-Blöcke: ds:0 (list)" in protokoll and f"längste Texte → ds:0[0][3] ({len(GEHEIM)})" in protokoll
    assert GEHEIM[:20] not in protokoll and "Ort Eins" not in protokoll and "kurz" not in protokoll
