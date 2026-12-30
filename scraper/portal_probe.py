"""Portal-Probe (Plan 2026-12-06 Task 0): Welche Karriereportal-Plattform steckt hinter einer Sitemap-Firma, und liefert ihre
öffentliche Länderauswahl (Phenom: `/widgets`, Radancy: Deutschland-Ortsseite) schon nur Deutschland-Stellen? Nur lesen,
nichts speichern. Höchstens 4 Anfragen je Firma (plus robots.txt), alles über scraper/http.py (1 Anfrage/s je Domain).

Das Actions-Protokoll ist öffentlich: nur Firmen aus data/companies.csv, nie private Datenbank-Firmen.
Eingabe (Umgebungsvariable FIRMEN oder 1. Argument): leer/„standard“ = Firmen mit Phenom-ähnlichem Pfad + die großen
Rückstands-Firmen aus P72; „alle“; eine Zahl N (die ersten N); sonst Firmennamen mit Komma getrennt.
„adapter:Name1,Name2“ = echter Test des Phenom-Adapters (CLAUDE.md 9) mit den Sitemap-Kennungen als bekannte Stellen.
"""
import os
import re
import sys
import time
from html import unescape
from urllib.parse import urljoin, urlsplit

from scraper import http
from scraper.companies import lade_unternehmen

ZEITGRENZE_S = 17 * 60  # der Workflow bricht bei 20 Minuten hart ab; vorher sauber aufhören
# Rückstands-Firmen aus STATUS P72 (die übrigen der 22 sind dort nicht namentlich genannt)
P72_FIRMEN = {"thales group", "hitachi ltd", "hitachi", "thermo fisher scientific inc.", "abb ltd", "abb",
              "stryker corporation", "danaher corp", "danaher corporation"}
_PHENOM_PFAD = re.compile(r"^/([a-z]{2,6})/([a-z]{2})(?:/|$)")
_PHENOM_SITEMAP = re.compile(r"^/[a-z]{2,6}/[a-z]{2}/sitemap")
_DE_NAMEN = {"deutschland", "germany", "de", "ger", "deu", "allemagne", "alemania", "germania"}


def plattform(html):
    html = html or ""
    if "phApp.ddo" in html:
        return "phenom"
    if "TalentBrew" in html or "talentbrew" in html:
        return "radancy"
    if "myworkdayjobs" in html:
        return "workday"
    return "unbekannt"


def deutschland_wert(facetten):
    """Name des Deutschland-Eintrags in der Länder-Facette (genau so muss er im Filter stehen) oder None."""
    for schluessel, eintraege in (facetten or {}).items():
        if "country" not in schluessel.lower() and "land" not in schluessel.lower():
            continue
        for e in eintraege or []:
            name = str(e.get("name", "")).strip()
            if name.lower() in _DE_NAMEN:
                return name
    return None


def facetten_aus(antwort):
    """Facetten aus einer refineSearch-Antwort: {"country": [{"name", "count"}, ...], ...} (Form nicht live geprüft)."""
    daten = ((antwort or {}).get("refineSearch") or {}).get("data") or {}
    aus = {}
    for a in daten.get("aggregations") or []:
        feld, wert = a.get("field"), a.get("value")
        if not feld:
            continue
        if isinstance(wert, dict):
            aus[feld] = [{"name": k, "count": v} for k, v in wert.items()]
        elif isinstance(wert, list):
            aus[feld] = [{"name": str(w.get("name", w.get("value", ""))), "count": w.get("count")}
                         for w in wert if isinstance(w, dict)]
    return aus


def treffer(antwort):
    """(totalHits, bis zu 3 Beispieltitel) einer refineSearch-Antwort."""
    r = (antwort or {}).get("refineSearch") or {}
    titel = [str(j.get("title", "")) for j in (r.get("data") or {}).get("jobs") or [] if isinstance(j, dict)]
    return r.get("totalHits"), titel[:3]


def phenom_basis(adresse):
    """(Basisadresse mit Region/Sprache, Region, Sprache) aus Adressen wie https://careers.abb/dach/de/sitemap_index.xml."""
    t = urlsplit(adresse or "")
    m = _PHENOM_PFAD.match(t.path or "")
    if not m or not t.hostname or t.scheme not in ("http", "https"):
        return None
    return f"{t.scheme}://{t.netloc}/{m.group(1)}/{m.group(2)}", m.group(1), m.group(2)


def widgets_koerper(region, sprache, land):
    """Körper der Suchanfrage, wie ihn die öffentliche Phenom-Suchseite selbst sendet (Feldnamen nicht live geprüft)."""
    return {"lang": f"{sprache}_{region}", "deviceType": "desktop", "country": region, "pageName": "search-results",
            "ddoKey": "refineSearch", "sortBy": "", "subsearch": "", "from": 0, "jobs": True, "counts": True,
            "all_fields": ["category", "country", "state", "city", "type"], "size": 10, "clearAll": False,
            "jdsource": "facets", "isSliderEnable": False, "pageId": "page11", "siteType": "external", "keywords": "",
            "global": True, "selected_fields": {"country": [land]} if land else {}, "locationData": {}}


def ortsseiten_link(html, basis):
    for m in re.finditer(r'href="([^"]*/location/[^"]*)"', html or "", re.I):
        if re.search(r"germany|deutschland", m.group(1), re.I):
            return urljoin(basis + "/", unescape(m.group(1)))
    return None


def radancy_zahl(html):
    m = (re.search(r'data-total-results="(\d+)"', html or "")
         or re.search(r"(\d[\d.,]*)\s+(?:Jobs?|Stellen|Ergebnisse|Results)\b", html or "", re.I))
    return int(re.sub(r"\D", "", m.group(1))) if m else None


def _sauber(text, n=80):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", unescape(text))).strip()[:n].replace("|", "/")


def radancy_titel(html):
    t = [_sauber(m.group(1)) for m in re.finditer(r'<a[^>]+href="[^"]*/job/[^"]*"[^>]*>\s*<h[23][^>]*>(.*?)</h[23]>', html or "", re.S | re.I)]
    return [x for x in t if x][:3]


def aktive_sitemap_firmen(zeilen):
    return [z for z in zeilen if z.get("aktiv") == "ja" and z.get("status") == "aktiv" and z.get("ats_typ") == "sitemap"]


def auswahl(firmen, eingabe=""):
    """Firmenzeilen mit derselben Sitemap werden zu einer Gruppe (eine Probe genügt)."""
    gruppen = {}
    for f in firmen:
        g = gruppen.setdefault(f["ats_id"].partition("#")[0], {"namen": [], "careers_url": f.get("careers_url") or "", "ats_id": f["ats_id"]})
        g["namen"].append(f["name"])
    alle = list(gruppen.values())
    e = (eingabe or "").strip().lower()
    if e in ("", "standard"):
        return [g for g in alle if _PHENOM_SITEMAP.match(urlsplit(g["ats_id"]).path or "") or any(n.lower() in P72_FIRMEN for n in g["namen"])]
    if e == "alle":
        return alle
    if e.isdigit():
        return alle[:int(e)]
    gewuenscht = {n.strip() for n in e.split(";" if ";" in e else ",") if n.strip()}  # Semikolon: Namen mit Komma
    return [g for g in alle if gewuenscht & {n.lower() for n in g["namen"]}]


def _text(antwort):
    return antwort.content.decode("utf-8", "replace") if getattr(antwort, "content", None) else antwort.text


def _zeile(name, plat, robots, gesamt, de, titel, hinweis=""):
    s = f"{name} | {plat} | {robots} | {gesamt} | {de} | {'; '.join(titel)}"
    return s + (f" | {hinweis}" if hinweis else "")


def pruefe_firma(g):
    name = " / ".join(g["namen"])
    plat = "?"
    try:
        start = g["careers_url"] or g["ats_id"]
        t = urlsplit(start)
        basis = f"{t.scheme}://{t.netloc}"
        html = _text(http.hole(start))  # Anfrage 1
        plat = plattform(html)
        if plat == "phenom":
            geraten = ""
            pb = phenom_basis(g["ats_id"]) or phenom_basis(start)
            if not pb:
                pb, geraten = (basis, "global", "en"), "Basis geraten"
            ziel, region, sprache = pb
            widgets = ziel + "/widgets"
            if not http._darf(basis, widgets):
                return _zeile(name, plat, "nein", "-", "-", [])
            unf = http.sende(widgets, widgets_koerper(region, sprache, None)).json()  # Anfrage 2
            gesamt, _ = treffer(unf)
            fac = facetten_aus(unf)
            wert = deutschland_wert(fac)
            hinweis = f"Facetten: {','.join(fac)}; size=10; {geraten}".strip("; ")
            if wert is None:
                return _zeile(name, plat, "ja", gesamt, "keine Deutschland-Facette", [], hinweis)
            de, titel = treffer(http.sende(widgets, widgets_koerper(region, sprache, wert)).json())  # Anfrage 3
            return _zeile(name, plat, "ja", gesamt, de, titel, f"{hinweis}; Wert={wert}")
        if plat == "radancy":
            link = ortsseiten_link(html, basis)
            if not link:  # Anfrage 2 (Ersatz): die Seitenübersicht des Portals
                link = ortsseiten_link(_text(http.hole(basis + "/en/sitemap")), basis)
            if not link:
                return _zeile(name, plat, "-", "-", "kein Ortslink", [])
            if not http._darf(basis, link):
                return _zeile(name, plat, "nein", "-", "-", [])
            seite = _text(http.hole(link))
            return _zeile(name, plat, "ja", "-", radancy_zahl(seite), radancy_titel(seite), link)
        return _zeile(name, plat, "-", "-", "-", [])
    except Exception as e:  # eine Firma darf die Probe nie kippen
        return f"{name} | {plat} | Fehler ({type(e).__name__})" if plat != "?" else f"{name} | Fehler ({type(e).__name__})"


def pruefe_adapter(g):
    """Echter Test des Phenom-Adapters (CLAUDE.md 9) vor der CSV-Umstellung: bekannte = Sitemap-Kennungen der Firma
    (wie heute gespeichert), Probegrenzen und Zielschutz wie die Einrichtung. Nur lesen, nichts speichern."""
    from scraper.ats import phenom, sitemap
    from scraper.einrichtung import probegrenzen
    from scraper.nachruesten import pruefe_ziel
    name = " / ".join(g["namen"])
    try:
        pb = phenom_basis(g["ats_id"]) or phenom_basis(g["careers_url"])
        if not pb:
            return f"{name} | adapter | keine Phenom-Basisadresse"
        karte, _, filter_ = g["ats_id"].partition("#")
        with probegrenzen(), http.zielschutz(pruefe_ziel, gepinnt=True):
            bekannte = frozenset(sitemap._ext_id(u) for u in sitemap._urls(karte) if sitemap.im_filter(u, filter_))
            stellen = phenom.hole_stellen(pb[0], bekannte=bekannte)
            wieder = [s["ext_id"] for s in stellen if s.get("unveraendert")]
            neu = beispiel = [s for s in stellen if "titel" in s]
            zusatz = ""
            if not neu and wieder:  # alles wiedererkannt: 3 zurückhalten prüft den Detailseiten-Weg und gibt 3 Titel
                zurueck = set(wieder[:3])
                beispiel = [s for s in phenom.hole_stellen(pb[0], bekannte=bekannte - zurueck) if "titel" in s]
                zusatz = f" ({len(zurueck)} zurückgehalten, {len(beispiel)} geladen)"
        marken = ",".join(s["uebersprungen"] for s in stellen if "uebersprungen" in s) or "vollständig"
        beispiele = "; ".join(f"{_sauber(s['titel'])} ({_sauber(s.get('ort') or '?', 40)})" for s in beispiel[:3])
        return (f"{name} | adapter | bekannt {len(bekannte)} | wiedererkannt {len(wieder)} | neu geladen {len(neu)}{zusatz}"
                f" | {marken} | {beispiele}")
    except Exception as e:  # eine Firma darf die Probe nie kippen; Grund ohne Adressen (nur Klassen-/Adaptertext)
        grund = f"{type(e).__name__}: {_sauber(str(e), 300)}" if isinstance(e, (LookupError, ValueError)) else type(e).__name__
        return f"{name} | adapter | Fehler ({grund})"


def main(eingabe=None):
    sys.stdout.reconfigure(encoding="utf-8")
    eingabe = os.environ.get("FIRMEN", "") if eingabe is None else eingabe
    if eingabe.strip().lower().startswith("adapter:"):
        gruppen = auswahl(aktive_sitemap_firmen(lade_unternehmen("data/companies.csv")), eingabe.split(":", 1)[1])
        print(f"Adapter-Test Phenom: {len(gruppen)} Gruppen")
        print("Name | Modus | bekannt (Sitemap) | wiedererkannt | neu geladen (max. 20) | Marken | 3 Beispieltitel (Ort)")
        for g in gruppen:
            print(pruefe_adapter(g), flush=True)
        return
    gruppen = auswahl(aktive_sitemap_firmen(lade_unternehmen("data/companies.csv")), eingabe)
    print(f"Portal-Probe: {len(gruppen)} Sitemap-Gruppen (Eingabe: {eingabe or 'standard'})")
    print("Name | Plattform | robots erlaubt? | Gesamt | Deutschland | 3 Beispieltitel | Hinweis")
    start = time.monotonic()
    for i, g in enumerate(gruppen):
        if time.monotonic() - start > ZEITGRENZE_S:
            print(f"Zeitgrenze erreicht: {len(gruppen) - i} Gruppen nicht geprüft")
            break
        print(pruefe_firma(g), flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
