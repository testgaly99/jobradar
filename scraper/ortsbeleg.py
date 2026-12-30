"""Ort einer Stelle belegen statt raten (Q1134): Fehlt das Ortsfeld, steht der Ort oft in der Adresse, im Titel oder in den Kopfzeilen
der Anzeige. Ohne Beleg bleibt die Stelle unverändert, dann entscheidet filter.relevant_fuer_firma wie bisher.
Beispiele in beide Richtungen: tests/fixtures/orte_beispiele.csv.
"""
import re
from urllib.parse import unquote, urlsplit

from scraper import entfernung
from scraper.filter import _AUSLAND_RE, _AT_RE, _CH_RE, _DE_NAME_RE, US_STAATEN, _deutscher_text, deutsche_staedte, land

_PLATZHALTER = re.compile(r"suchen|zurücksetzen|\bfilter\b|\bnavigator\b|^telefon$|^hybrid(?:\s*\(.*)?$", re.I)  # Knöpfe und Rubriken im Ortsfeld
# Dörfer im Verzeichnis, in Anzeigen aber die Sprache oder die Stadt im Ausland
_NIE_DEUTSCHLAND = {"deutsch", "rom", "prag", "straßburg", "luxemburg", "helsinki", "brünn", "colmar", "salzburg", "baden", "schaffhausen"}
# Orte, die in Adresse, Titel und Kopfzeilen meist das Alltagswort sind; im Ortsfeld selbst gelten sie
_ALLTAG = {"stelle", "lehre", "lage", "post", "waren", "löhne", "buchen", "haus", "norden", "osten", "westen"}
_SF_ADRESSE = re.compile(r"/job/([^/]+)/\d+/?$", re.I)  # /job/<Ort>-<Titel>/<Nummer>/
_LAND_AM_ENDE = re.compile(r"(.+?)\s*[/,]\s*([^/,]+)")
_ORT_IM_TITEL = re.compile(r"\b(?:am Standort|Standort|in)\s+([^|,()/]+)|\(([^()]+)\)")
_PLZ_ORT = re.compile(r"\b\d{5}\s+([^|,()/]+)")  # „Potsdamer Straße 88, 10785 Berlin“
_STANDORT = re.compile(r"^(?:am\s+)?Standort\s+", re.I)
_US = re.compile(rf",\s(?:{US_STAATEN})\b"
                 r"|\bWashington,? D\.?C\b|\bRemote,?\s*[-–(]?\s*(?:US|USA|U\.S\.)(?!\w)")


def orte_aus(verzeichnis):
    """db.ortsverzeichnis() für die Frage „ist das ein deutscher Ort?“: auch „göppingen“ zu „göppingen, lkr. göppingen“ (rund 4.300 Orte
    stehen nur so darin). Nicht für Entfernungen: „münster“ gibt es auch bei Augsburg (P206)."""
    kurz = {o.split(",")[0].strip(): v for o, v in verzeichnis.items()}
    return {o: v for o, v in {**kurz, **verzeichnis}.items() if o not in _NIE_DEUTSCHLAND}


def _im_verzeichnis(woerter, orte, vom_ende=False):
    """Längste Folge von 1–4 Wörtern am Anfang (oder Ende), die ein deutscher Ort ist; sonst ''."""
    for n in range(min(4, len(woerter)), 0, -1):
        teil = woerter[-n:] if vom_ende else woerter[:n]
        for name in dict.fromkeys((" ".join(teil), "-".join(teil))):
            if staedte := [s for s in deutsche_staedte(name) if n == 1]:
                return staedte[0]
            if len(name) >= 4 and "/" not in name and entfernung.ortsname(name) not in _ALLTAG and entfernung.bekannt(name, orte):
                return name
    return ""


def _kopfzeilen(abschnitte):
    zeilen = []
    for a in [a for a in abschnitte or [] if isinstance(a, dict)][:2]:
        zeilen += [a.get("titel"), *(a.get("punkte") or [])[:6]]
    sauber = (re.sub(r"\s*\(PLZ[^)]*\)|[\u200b\u00ad]", "", z).strip() for z in zeilen if isinstance(z, str))
    return [z for z in sauber if 0 < len(z) <= 60]


def _land_genannt(zeilen, orte):
    """„Norderstedt / Germany“ → „Norderstedt, Deutschland“, „Schaffhausen / Switzerland“ → 'ausland', sonst ''. Deutschland gewinnt."""
    ausland = False
    for zeile in zeilen:
        if not (m := _LAND_AM_ENDE.fullmatch(zeile)):
            continue
        am_ende = land(m.group(2)) or ("Ausland" if _AUSLAND_RE.fullmatch(m.group(2)) else "")
        if am_ende and _DE_NAME_RE.search(zeile):
            teile = (_im_verzeichnis(teil.split(), orte, vom_ende=True) for teil in re.split(r"[/,]", m.group(1)))
            ort = next(filter(None, teile), "") or ", ".join(deutsche_staedte(zeile))
            return f"{ort}, Deutschland" if ort else "Deutschland"
        ausland = ausland or am_ende not in ("", "Deutschland")  # „…, 10785 Berlin“ nennt nur die Stadt
    return "ausland" if ausland else ""


def _ort_genannt(titel, adresse, zeilen, orte):
    """Deutscher Ort am Anfang der Adresse, im Titel hinter „in“/„am Standort“ oder in Klammern, oder als ganze Kopfzeile."""
    stellen = [m.group(1) or m.group(2) for m in _ORT_IM_TITEL.finditer(titel)]
    for woerter in (adresse, *(s.split() for s in stellen)):
        if ort := _im_verzeichnis(woerter, orte):
            return ort
    for zeile in zeilen:
        if (m := _PLZ_ORT.search(zeile)) and (ort := _im_verzeichnis(m.group(1).split(), orte)):
            return ort
        zeile = _STANDORT.sub("", zeile)
        if _im_verzeichnis(zeile.split(), orte) == zeile:
            return zeile
    return ""


def _ausland_belegt(titel, adresse, text, sitz_deutsch):
    if deutsche_staedte(titel):
        return False
    staedte = any(m.group(1).lower() not in ("austria", "österreich", "oesterreich", "switzerland", "schweiz")
                  for rx in (_AT_RE, _CH_RE) for m in rx.finditer(titel))
    if staedte or not _deutscher_text(text) and _US.search(titel):
        return True
    # ein Ländername im Titel ist bei deutschen Firmen oft das Verkaufsgebiet
    if not sitz_deutsch and (_AUSLAND_RE.search(titel) or land(titel) in ("Österreich", "Schweiz")):
        return True
    # die Länderfassung der Adresse (/de-at/, /zh-cn/) belegt nichts: viele Portale zeigen jede Stelle unter jeder Fassung (Ort-Probe 30.12.2026)
    return bool(adresse and (_AUSLAND_RE.fullmatch(adresse[0]) or land(adresse[0]) in ("Österreich", "Schweiz")))


def mit_ort(stelle, firma, orte):
    """Kopie der Stelle mit belegtem deutschem `ort` oder mit `ausland: True`; ohne Beleg unverändert. `orte`: orte_aus(…)."""
    titel, ort, text = stelle.get("titel") or "", (stelle.get("ort") or "").strip(), stelle.get("text") or ""
    sitz = firma.get("hauptsitz") or ""
    sitz_deutsch = (land(sitz) == "Deutschland" or entfernung.bekannt(sitz, orte)
                    or (urlsplit(firma.get("careers_url") or "").hostname or "").endswith(".de"))
    deutsch = sitz_deutsch or stelle.get("sprache") == "de" or _deutscher_text(text)

    def belegt(neu):
        return {**{k: v for k, v in stelle.items() if k != "ort_unbekannt"}, "ort": neu}

    if ort and not _PLATZHALTER.search(ort):
        ohne = _STANDORT.sub("", ort)
        if deutsch and not stelle.get("remote") and not land(ort) and not _AUSLAND_RE.search(ort) and entfernung.bekannt(ohne, orte):
            return belegt(f"{ohne}, Deutschland")
        return stelle
    m = _SF_ADRESSE.search(unquote(urlsplit(stelle.get("url") or "").path))
    adresse = re.split(r"[-\s,]+", m.group(1)) if m else []
    zeilen = _kopfzeilen(stelle.get("abschnitte"))
    genannt = _land_genannt(zeilen, orte)
    if genannt and genannt != "ausland":
        return belegt(genannt)
    if not genannt and deutsch and (gefunden := _ort_genannt(titel, adresse, zeilen, orte)):
        return belegt(f"{gefunden}, Deutschland")
    if genannt or _ausland_belegt(titel, adresse, text, sitz_deutsch):
        return {**stelle, "ausland": True}
    return stelle
