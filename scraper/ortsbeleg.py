"""Ort einer Stelle belegen statt raten (Q1134): Fehlt das Ortsfeld, steht der Ort oft in der Adresse, im Titel oder in den Kopfzeilen
der Anzeige. Ohne Beleg bleibt die Stelle unverändert, dann entscheidet filter.relevant_fuer_firma wie bisher.
Beispiele in beide Richtungen: tests/fixtures/orte_beispiele.csv.
"""
import re
from urllib.parse import unquote, urlsplit

from scraper import entfernung
from scraper.filter import (_AUSLAND_RE, _AT_RE, _CH_RE, _DE_NAME_RE, _REMOTE_RE, US_STAATEN, _deutscher_text, deutsche_staedte, deutscher_sitz,
                            fremder_ort, land)

_PLATZHALTER = re.compile(r"suchen|zurücksetzen|\bfilter\b|\bnavigator\b|^telefon$|^hybrid(?:\s*\(.*)?$", re.I)  # Knöpfe und Rubriken im Ortsfeld
# Dörfer im Verzeichnis, in Anzeigen aber die Sprache oder die Stadt im Ausland
_NIE_DEUTSCHLAND = {"deutsch", "rom", "prag", "straßburg", "luxemburg", "luxembourg", "brünn", "colmar", "salzburg", "baden", "schaffhausen",
                    "kerkrade", "vaals", "enschede", "winterswijk", "schärding", "liberec", "decin", "chomutov", "varnsdorf", "rumburk", "domazlice",
                    "slubice", "zgorzelec", "szczecin", "wissembourg", "echternach", "padborg"}
# Orte, die in Adresse, Titel und Kopfzeilen meist das Alltagswort sind; im Ortsfeld selbst gelten sie
_ALLTAG = {"stelle", "lehre", "lage", "post", "waren", "löhne", "buchen", "haus", "norden", "osten", "westen"}
_SF_ADRESSE = re.compile(r"/job/([^/]+)/\d+/?$", re.I)  # /job/<Ort>-<Titel>/<Nummer>/
_LAND_AM_ENDE = re.compile(r"(.+?)\s*[/,]\s*([^/,]+)")
_ORT_IM_TITEL = re.compile(r"\b(?:am Standort|Standort|in)\s+([^|,()/]+)|\(([^()]+)\)")
_PLZ_ORT = re.compile(r"\b\d{5}\s+([^|,()/]+)")  # „Potsdamer Straße 88, 10785 Berlin“
_LAND = re.compile(r"\b(?:Austria|Österreich|Oesterreich|Switzerland|Schweiz)\b", re.I)
_SATZ = re.compile(r"\b(?:der|die|das|den|dem|und|oder|in|im|aus|mit|für|von|zu|bei|and|or|the|of|for|with|to)\b", re.I)
_STANDORT = re.compile(r"^(?:am\s+)?Standort\s+", re.I)
_US = re.compile(rf",\s(?:{US_STAATEN})\b(?![/-]|\s+to\b)"  # nicht „AR/VR“, „MS-based“, „PA to CEO“
                 r"|\bWashington,? D\.?C\b|\bRemote,?\s*[-–(]?\s*(?:US|USA|U\.S\.)(?!\w)")


def orte_aus(verzeichnis):
    """db.ortsverzeichnis() für die Frage „ist das ein deutscher Ort?“: auch „göppingen“ zu „göppingen, lkr. göppingen“ (rund 4.300 Orte
    stehen nur so darin). Nicht für Entfernungen: „münster“ gibt es auch bei Augsburg (P206)."""
    kurz = {o.split(",")[0].strip(): v for o, v in verzeichnis.items()}
    # Das Verzeichnis entsteht aus Haltestellen, auch von Fernbussen: „warsaw“, „katowice“. Außerhalb des Kartenausschnitts ist nichts deutsch.
    return {o: (lat, lon) for o, (lat, lon) in {**kurz, **verzeichnis}.items()
            if o not in _NIE_DEUTSCHLAND and 47.25 < lat < 55.1 and 5.85 < lon < 15.05}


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
    """(deutscher Ort, fremde Zeile): „Norderstedt / Germany“ → („Norderstedt, Deutschland“, ""), „Schaffhausen / Switzerland“ → ("", Zeile).
    Aufzählungen („München / Zürich“) und Sätze („Kunden in Österreich, Schweiz“) belegen kein Ausland."""
    fremd = ""
    for zeile in zeilen:
        if not (m := _LAND_AM_ENDE.fullmatch(zeile)):
            continue
        vorn, ende = m.groups()
        ist_land = bool(_LAND.fullmatch(ende) or _AUSLAND_RE.fullmatch(ende))
        if not (land(ende) or ist_land):
            continue
        teile = [_im_verzeichnis(teil.split(), orte, vom_ende=True) for teil in re.split(r"[/,]", vorn)]
        if _DE_NAME_RE.search(zeile):
            ort = next(filter(None, teile), "") or ", ".join(deutsche_staedte(zeile))
            return (f"{ort}, Deutschland" if ort else "Deutschland"), ""
        # „Halle / Belgium“: das Land gehört zum letzten Ort davor; „Lörrach / Basel“: eine Stadt am Ende macht die Zeile zur Aufzählung
        deutsche = teile[:-1] if ist_land else [*teile, *deutsche_staedte(vorn)]
        if land(ende) != "Deutschland" and not any(deutsche) and not any(rx.search(vorn) for rx in (_SATZ, _LAND, _AUSLAND_RE)):
            fremd = fremd or zeile
    return "", fremd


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
        if _im_verzeichnis(zeile.split(), orte) == zeile and not fremder_ort(zeile):
            return "," in zeile and ", ".join(deutsche_staedte(zeile)) or zeile
    return ""


def _ausland_belegt(stelle, adresse, sitz, sitz_deutsch):
    titel, deutsch = stelle.get("titel") or "", _deutscher_text(stelle.get("text") or "")
    if deutsche_staedte(titel) or _DE_NAME_RE.search(titel) or stelle.get("remote") and _REMOTE_RE.search(titel):  # „Remote EMEA“ ist erlaubt (Q44)
        return False
    staedte = any(not _LAND.fullmatch(m.group(1)) for rx in (_AT_RE, _CH_RE) for m in rx.finditer(titel))
    if staedte or not deutsch and _US.search(titel):
        return True
    # Ein Ländername im Titel ist oft das Verkaufsgebiet: Er zählt nur bei fremdem Sitz oder fremdsprachiger Anzeige
    if not sitz_deutsch and (fremder_ort(sitz) or not deutsch) and (_AUSLAND_RE.search(titel) or land(titel) in ("Österreich", "Schweiz")):
        return True
    # die Länderfassung der Adresse (/de-at/, /zh-cn/) belegt nichts: viele Portale zeigen jede Stelle unter jeder Fassung (Ort-Probe 30.12.2026)
    return bool(adresse and (_AUSLAND_RE.fullmatch(adresse[0]) or land(adresse[0]) in ("Österreich", "Schweiz")))


def mit_ort(stelle, firma, orte):
    """Kopie der Stelle mit belegtem deutschem `ort` oder mit `ausland: True`; ohne Beleg unverändert. `orte`: orte_aus(…)."""
    titel, ort, text = stelle.get("titel") or "", (stelle.get("ort") or "").strip(), stelle.get("text") or ""
    sitz = firma.get("hauptsitz") or ""
    sitz_deutsch = deutscher_sitz(firma, orte)
    deutsch = sitz_deutsch or stelle.get("sprache") == "de" or _deutscher_text(text)

    def belegt(neu):
        return {**{k: v for k, v in stelle.items() if k != "ort_unbekannt"}, "ort": neu}

    if ort and not _PLATZHALTER.search(ort):
        ohne = _STANDORT.sub("", ort)
        if deutsch and not stelle.get("remote") and not land(ort) and not fremder_ort(ort) and entfernung.bekannt(ohne, orte):
            return belegt(f"{ohne}, Deutschland")
        return stelle
    m = _SF_ADRESSE.search(unquote(urlsplit(stelle.get("url") or "").path))
    adresse = re.split(r"[-\s,]+", m.group(1)) if m else []
    zeilen = _kopfzeilen(stelle.get("abschnitte"))
    genannt, fremd = _land_genannt(zeilen, orte)
    if genannt:
        return belegt(genannt)
    # „Stein / Switzerland“ widerlegt „Stein“ in der Adresse, aber nicht „in Hamburg“ im Titel
    if deutsch and (gefunden := _ort_genannt(titel, adresse, [] if fremd else zeilen, orte)) and gefunden.lower() not in fremd.lower():
        return belegt(f"{gefunden}, Deutschland")
    if fremd or _ausland_belegt(stelle, adresse, sitz, sitz_deutsch):
        return {**stelle, "ausland": True}
    return stelle
