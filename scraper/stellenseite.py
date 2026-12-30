"""Stellenseite ohne JobPosting lesen (Q1060/Q1062): Überschrift + Bewerbungs-Signal + Ort in drei Stufen + Haupttext,
als dasselbe Dict wie sitemap._stelle (ext_id setzt der Aufrufer). Ohne KI, ohne Zusatzbibliothek.

sitemap.py importiert dieses Modul, darum wird sitemap hier nur innerhalb von Funktionen importiert.
"""
import re
from html import unescape
from urllib.parse import urlsplit

from scraper.abschnitte import abschnitte, text_aus_html
from scraper.filter import deutsche_staedte, land
from scraper.ortsbeleg import _PLATZHALTER

HILFSSCHLUESSEL = ("ort_unbekannt", "sprache", "ausland")  # nur für die Filterung, vor dem Speichern entfernen
_MIN_TEXT = 200
_MAX_ORT = 80

_UNSICHTBAR = re.compile(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1\s*>", re.S | re.I)
_TAG = re.compile(r"<([a-zA-Z][\w-]*)\b[^>]*>")
_RAHMEN = {"nav", "header", "footer", "aside"}
_BANNER_ATTR = re.compile(r"""\b(?:class|id)\s*=\s*["'][^"']*(?:cookie|consent)""", re.I)
# nur Bannersätze: „Datenschutz“/„Privacy“ allein sind auch Stellentitel
_BANNER_TEXT = re.compile(r"Wir (?:respektieren|verwenden|nutzen)|We (?:value|use)|Datenschutzeinstellungen|Ihre Privatsphäre"
                          r"|Privacy (?:Policy|Settings|Preferences)|Cookie", re.I)
_ANHANG = re.compile(r"(.*\S)\s([|–-])\s+(.*)", re.S)  # gierig: trennt nur den letzten Abschnitt ab
_FIRMENANHANG = re.compile(r"\b(?:GmbH|AG|SE|KG|Inc\b\.?|Karriere|Careers|Jobs|Stellen)(?!\w)", re.I)
_SIGNAL = re.compile(r"bewerb|apply|candidatar|postuler|application", re.I)
_KNOPF = re.compile(r"<(a|button)\b([^>]*)>(.*?)</\1\s*>", re.S | re.I)
_EINGABE = re.compile(r"<(?:input|form)\b[^>]*>", re.I)
_ZIEL = re.compile(r"""\b(?:href|action|value)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)
_H1 = re.compile(r"<h1\b[^>]*>(.*?)</h1\s*>", re.S | re.I)
# „ort“/„city“/„place“ nur als eigenes Wort: sonst träfen report, support, capacity, placeholder
_ORTSFELD = re.compile(r"""<[a-zA-Z][^>]*?\b(?:class|id)\s*=\s*["'](?:[^"']*?(?:(?<!al)(?<!re)location|standort)"""
                       r"""|(?:[^"']*?[\s_-])?(?:ort|city|place(?!-(?:items|content|self)))(?=[\s_"'-]))[^>]*>""", re.I)
_BLOCKENDE = re.compile(r"</?(?:p|div|li|ul|ol|dl|dt|dd|tr|td|th|table|section|article|main|h[1-6]|br)\b[^>]*>", re.I)
_LABEL = re.compile(r"(?:Standort|Ort|Location|Arbeitsort|Einsatzort)\s*(?::\s*(.*))?", re.I)
_SAMMELTEXT = re.compile(r"\bStandorte\b|locations\b|anzeigen", re.I)  # „Alle Standorte“ ist kein Ort
# „Wartung“ nur als Seitenmeldung: als bloßes Wort träfe es Stellen in Wartung/Instandhaltung
_TOT = re.compile(r"nicht mehr (?:verfügbar|online|aktuell)|bereits besetzt|nicht gefunden|no longer (?:available|open)"
                  r"|not found|^404\b|^Wartung(?:sarbeiten|smodus)?\s*(?:$|[|–:-])|wegen Wartung|Wartungsmodus", re.I)
# Trefferliste einer Stellensuche („104 Jobs in Voerde gefunden“); „2 Stellen als Data Analyst“ bleibt eine Stelle
_TREFFERLISTE = re.compile(r"(?!.*\([mwdfx]/[mwdfx])\d[\d.]*\s+(?:offene\s+|open\s+)?(?:Jobs?|Stellen(?:angebote|anzeigen)?|Treffer|Ergebnisse|results|positions)\b"
                           r"(?:(?!\s+(?:als|as|für|for)\b)|.*\b(?:gefunden|found)$)", re.I)
_DE_PLZ = re.compile(r"-(?:BW|BY|BE|BB|HB|HH|HE|MV|NI|NW|RP|SL|SN|ST|SH|TH)-\d{5}/")  # /job/<Ort>-<Titel>-BY-93073/<id>/
_REMOTE = re.compile(r"\b(?:remote|home[- ]?office)\b", re.I)
_DEUTSCH = ("und", "oder", "Stelle", "Bewerbung", "Aufgaben", "Profil", "Wir bieten")
_VERTRAG = ((r"Vollzeit|Full[- ]time", "Vollzeit"), (r"Teilzeit|Part[- ]time", "Teilzeit"),
            (r"befristet|temporary|fixed[- ]term", "Befristet"))


def _ende(seite, m):
    """Position hinter dem schließenden Tag zu `m`; ohne einen (void, nie geschlossen) nur hinter dem öffnenden."""
    tiefe = 0
    for t in re.compile(rf"<(/?){m.group(1)}(?![\w-])[^>]*>", re.I).finditer(seite, m.start()):
        tiefe += -1 if t.group(1) else 1
        if tiefe == 0:
            return t.end()
    return m.end()


def _bereinigt(seite, rahmen=_RAHMEN):
    """Ohne Skripte, Cookie-Banner und die Seitenrahmen-Elemente aus `rahmen`."""
    seite = _UNSICHTBAR.sub(" ", seite)
    teile, bis = [], 0
    for m in _TAG.finditer(seite):
        name = m.group(1).lower()
        # html/body/main tragen oft Klassen wie „cookie-consent-aktiv“ und sind nie das Banner
        if m.start() < bis or not (name in rahmen or name not in ("html", "body", "main") and _BANNER_ATTR.search(m.group(0))):
            continue
        ende = _ende(seite, m)
        if name not in rahmen and re.search(r"<main\b", seite[m.start():ende], re.I):
            continue  # Wrapper um die ganze Stelle, kein Banner
        teile.append(seite[bis:m.start()])
        bis = ende
    teile.append(seite[bis:])
    return " ".join(teile)


def _kopftitel(seite):
    m = re.search(r"<title\b[^>]*>(.*?)</title>", seite, re.S | re.I)
    return " ".join(unescape(m.group(1)).split()) if m else ""


def _gekuerzt(titel, kopftitel):
    """Schneidet nur den letzten Abschnitt ab, und nur wenn er Firmen-/Rubrikanhang
    oder (nicht beim Bindestrich, der in Stellentiteln vorkommt) Site-Name am Ende des <title> ist."""
    if not (m := _ANHANG.fullmatch(titel)) or len(m.group(1)) < 8:
        return titel
    ende = m.group(3).strip()
    seitenname = (kopftitel != titel and m.group(2) != "-" and (k := _ANHANG.fullmatch(kopftitel))
                  and k.group(3).strip().casefold() == ende.casefold())
    return m.group(1) if seitenname or _FIRMENANHANG.search(ende) else titel


def _titel(seite):
    """(ungekürzter Titel, h1-Treffer oder None). Erst h1 im Inhalt, dann auch im <header> (viele CMS-Vorlagen; oft aber Logo)."""
    for m in (*_H1.finditer(_bereinigt(seite)), *_H1.finditer(_bereinigt(seite, ()))):
        t = text_aus_html(m.group(1))
        if t and not _BANNER_TEXT.search(t):
            return t, m
    from scraper.ats import sitemap

    og = next((a.get("content", "") for m in sitemap._META.finditer(seite)
               if (a := dict(sitemap._ATTR.findall(m.group(0)))).get("property") == "og:title"), "")
    for t in (og, _kopftitel(seite)):
        t = " ".join(unescape(t).split())
        if t and not _BANNER_TEXT.search(t):
            return t, None
    return "", None


def _bewerben(seite):
    """Link, Knopf oder Formular zum Bewerben, irgendwo auf der Seite (auch im Rahmen)."""
    seite = _UNSICHTBAR.sub(" ", seite)
    kandidaten = [(m.group(2), text_aus_html(m.group(3))) for m in _KNOPF.finditer(seite)]
    kandidaten += [(m.group(0), "") for m in _EINGABE.finditer(seite)]
    return any(_SIGNAL.search(text) or any(_SIGNAL.search(a or b) for a, b in _ZIEL.findall(attr))
               for attr, text in kandidaten)


def _ortswert(sauber):
    """Wert eines Ortsfelds (Klasse/ID) oder einer Beschriftung; auch Ausland zählt."""
    from scraper.ats import sitemap

    werte = []
    for m in _ORTSFELD.finditer(sauber):
        wert = text_aus_html(sitemap._inneres(sauber, m.start()))
        if label := _LABEL.fullmatch(wert):
            wert = (label.group(1) or "").strip()
        werte.append(wert)
    zeilen = [z for roh in _BLOCKENDE.sub("\n", " ".join(sauber.split())).split("\n") if (z := text_aus_html(roh))]
    for i, zeile in enumerate(zeilen):
        if label := _LABEL.fullmatch(zeile):
            werte.append(label.group(1) or next(iter(zeilen[i + 1:]), ""))
    # R16: der erste Kandidat gewinnt; eine spätere deutsche Stadt stammt oft aus „Ähnliche Stellen“
    return next((w for w in werte if 0 < len(w) <= _MAX_ORT and not _SAMMELTEXT.search(w) and not _PLATZHALTER.search(w)), "")


def _ort(sauber, url, titel, h1):
    """(ort, ort_unbekannt): Ortsfeld, sonst deutsche Stadt in Adresse/Titel/Umfeld der Überschrift; nie im Fließtext."""
    from scraper.ats import sitemap

    if wert := _ortswert(sauber):
        return wert, False
    start = sauber.find(h1.group(0)) if h1 else -1  # h1 im <header> fehlt hier: dann kein Umfeld
    umfeld = (text_aus_html(sauber[:start])[-400:], text_aus_html(sauber[start + len(h1.group(0)):])[:400]) if start >= 0 else ()
    for quelle in (sitemap.ort_aus_url(url) or "", titel, *umfeld):
        if staedte := deutsche_staedte(quelle):
            return ", ".join(staedte), False
    return "", True


def ort_ersatz(seite, url, titel, adresse=""):
    """Ort einer Seite mit JobPosting, aber ohne lesbares Ortsfeld darin: erste deutsche Angabe, sonst die erste überhaupt, sonst ''."""
    from scraper.ats import sitemap

    aus_url = sitemap.ort_aus_url(url) or ""
    kandidaten = [adresse, _ortswert(_bereinigt(seite)), ", ".join(deutsche_staedte(aus_url)) or aus_url,
                  "Deutschland" if _DE_PLZ.search(urlsplit(url).path) else "", ", ".join(deutsche_staedte(titel))]
    return next((k for k in kandidaten if land(k) == "Deutschland"), next((k for k in kandidaten if k), ""))


def deutscher_text(text):
    return _sprache("", text) == "de"


def _sprache(seite, text):
    m = re.search(r"""<html\b[^>]*?\slang\s*=\s*["']?([a-zA-Z]{2})""", seite, re.I)
    if m:
        return m.group(1).lower()
    return "de" if sum(bool(re.search(rf"\b{w}\b", text, re.I)) for w in _DEUTSCH) >= 3 else "en"


def _haupttext(sauber):
    """Roh-HTML des Hauptbereichs: <main>, sonst das größte <article>, sonst der ganze bereinigte Body."""
    for tag in ("main", "article"):
        bloecke = re.findall(rf"<{tag}\b[^>]*>(.*?)</{tag}\s*>", sauber, re.S | re.I)
        if bloecke:
            groesster = max(bloecke, key=lambda b: len(text_aus_html(b)))
            if len(text_aus_html(groesster)) >= _MIN_TEXT:
                return groesster
    body = re.search(r"<body\b[^>]*>", sauber, re.I)
    return sauber[body.end():] if body else sauber


def _vertragsart(text):
    return next((art for muster, art in _VERTRAG if re.search(rf"\b(?:{muster})", text, re.I)), "")


def stelle_aus_html(seite: str, url: str) -> dict | None:
    """None ohne Titel, ohne Bewerbungs-Signal oder mit weniger als 200 Zeichen Text (Blog, Suchseite)."""
    if not _bewerben(seite):
        return None
    sauber = _bereinigt(seite)
    voll, h1 = _titel(seite)
    roh = _haupttext(sauber)
    text = text_aus_html(roh)
    if not voll or len(text) < _MIN_TEXT or _TREFFERLISTE.match(voll) or _TOT.search(voll) or _TOT.search(text[:300]):
        return None
    ort, unbekannt = _ort(sauber, url, voll, h1)
    remote = bool(_REMOTE.search(voll))
    return {"titel": _gekuerzt(voll, _kopftitel(seite)), "ort": ort, "remote": remote, "url": url,
            "beschreibung_kurz": text[:300], "text": text, "abschnitte": abschnitte(roh), "abteilung": "",
            "arbeitsmodell": "Remote" if remote else "", "arbeitsorte": [], "vertragsart": _vertragsart(text),
            "ort_unbekannt": unbekannt, "sprache": _sprache(seite, text)}


def ist_stellenseite(seite: str, url: str) -> bool:
    return stelle_aus_html(seite, url) is not None
