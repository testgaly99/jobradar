"""Vorfilter: nur Deutschland plus Remote (Europa/EMEA/EU oder weltweit), keine Ausbildung/Praktikum/etc."""
import re
from urllib.parse import urlsplit

from scraper import entfernung

_TITEL_WOERTER = (
    "Ausbildung", "Duales Studium", r"Dual(?:e[rsn]?)?(?![- ]?use\b)", r"\w*Praktikum", "Intern", "Internship", "Working Student",
    "Bachelorarbeit", "Masterarbeit", "Abschlussarbeit", "Thesis", "Filiale",
    "Unsolicited Application", "Open Application", "Spontaneous Application",
    r"\w*Fahrer(?:in(?:nen)?)?(?!-\w)",  # LKW-Fahrer, Auslieferungsfahrerin; nicht "Fahrerassistenzsysteme", "Fahrer-Assistenzsysteme"
)
# Stämme mit weiblicher/Pluralform (Werkstudentin, Aushilfen, Azubis); \w* nur hier, sonst träfe es "International"
# Nicht "Initiativ" als Stamm: träfe "Initiative". Komposita (Schülerpraktikum, -praktikant) nur bei Praktikum,
# nie bei "Ausbildung": "Ausbildungsleiter" ist eine echte Stelle
_TITEL_STAEMME = (
    "Azubi", "Auszubildende", r"\w*Praktikant", "Werkstudent", "Minijob", "Aushilfe", r"\w*Verkäufer", "Kassier", "Kassenkr[aä]ft", "Kassenmitarbeiter",
    "Initiativbewerbung",
    # nicht-akademische Berufe: der Nutzer will nur Stellen mit Studium
    "Warenverräum", "Reinigungskr[aä]ft", "Filialleit", "Servicekr[aä]ft", r"\w*Mechatroniker", r"\w*Elektroniker",
    r"\w*Monteur", r"\w*Lagerist", "Schülerjob",
    # P41 (03.12.2026): nie „Kurier“ (Kurierdienste), nie „Kommissionierung“/„Zustellnetz“ (Leitungsstellen)
    r"\w*Zusteller", "Postbot", r"\w*Kommissionierer", "Lagermitarbeiter", "Lagerarbeiter",
    "Produktionsmitarbeiter", r"\w*Sortierer", "Sortierkr[aä]ft", "Küchenhilfe",
    "Lokführer", r"\w*Triebfahrzeugführer", "Zugbegleiter", "Sicherheitsmitarbeiter", "Sicherheitskr[aä]ft",
    "Hausmeister",
    # Q1033–Q1037 (26.12.2026): Einzelhandel, Handwerk/Produktion, Pflege, Abiprogramme, kaufmännische Ausbildungsberufe.
    # Bleiben (KI entscheidet): Meister, Führungskraft, Quereinsteiger, Vertrieb; Techniker nur ohne „Ingenieur“ im Titel (stellenart)
    "Bedientheke", "Frischetheke", "Thekenkr[aä]ft", r"(?:Bäcker|Metzger|Fleischer)(?!ei|meister)",
    r"Mitarbeiter\w*\s+(?:\(m/w/d\)\s+)?(?:im|in der|in)\s+(?:Verkauf|Einzelhandel|Markt)", "Verkaufsmitarbeiter", "Marktmitarbeiter",
    "Verkaufskr[aä]ft", "Verkaufshilfe", "Marktleit",
    r"\w*Mechaniker", "Maschinenbediener", r"\w*Anlagenführer", "Maschinenführer", r"\w*Schwei[sß]er", r"\w*Schlosser",
    r"\w*Elektriker", r"\w*Lackierer", "Vorarbeiter", "Fertigungsmitarbeiter", "Transportarbeiter", "Facharbeiter", r"\w*helfer",
    "Lagerfachkr[aä]ft", r"Fachkraft für Lagerlogistik", "Pflegefachkr[aä]ft", r"\w*Krankenpfleger", r"\w*Altenpfleger",
    r"Medizinische\w*\s+Fachangestellte", "Abiturientenprogramm", r"Abi-?Programm", r"\w*Handelsfachwirt",
    r"\w*Sachbearbeiter", r"\w*Buchhalter", "Kundenberater", "Kundenbetreuer", "Bankkauf", r"Kauf(?:mann|frau|leute)\s+für",
    "Disponent", r"\w*Techniker",
)
_INGENIEUR_RE = re.compile(r"ingenieur|engineer", re.IGNORECASE)
_TECHNIKER_RE = re.compile(r"\b\w*Techniker\w*", re.IGNORECASE)
_TITEL_RE = re.compile(
    r"\b(" + "|".join(_TITEL_WOERTER) + "|" + "|".join(s + r"\w*" for s in _TITEL_STAEMME) + r")\b",
    re.IGNORECASE,
)

# shortcut: Städteliste deckt Kleinstädte nicht ab, Länderfeld des ATS nutzen, wo vorhanden
_STAEDTE = (
    "Berlin", "Hamburg", "Munich", "München", "Muenchen", "Cologne", "Köln", "Koeln", "Frankfurt",
    "Stuttgart", "Düsseldorf", "Duesseldorf", "Leipzig", "Dortmund", "Essen", "Bremen", "Dresden",
    "Hannover", "Hanover", "Nuremberg", "Nürnberg", "Nuernberg", "Duisburg", "Bochum", "Wuppertal",
    "Bielefeld", "Bonn", "Münster", "Muenster", "Karlsruhe", "Mannheim", "Augsburg", "Wiesbaden",
    "Mönchengladbach", "Gelsenkirchen", "Braunschweig", "Kiel", "Chemnitz", "Aachen", "Halle",
    "Magdeburg", "Freiburg", "Krefeld", "Mainz", "Lübeck", "Erfurt", "Rostock", "Potsdam",
    "Gilching", "Gauting", "Metzingen", "Weissach", "Zuffenhausen",
)
_DE_NAME = r"Germany|Deutschland|Allemagne|Alemania|Germania"
_DE_RE = re.compile(r"\b(" + "|".join(_STAEDTE) + "|" + _DE_NAME + r")\b", re.IGNORECASE)
_DE_NAME_RE = re.compile(rf"\b(?:{_DE_NAME})\b", re.IGNORECASE)
_DE_CODE = re.compile(r"(?<![A-Z]{2}\s)\bDE\b|\bDE\b(?!\s[A-Z]{2})")  # nicht „SAN SALVADOR DE JUJUY“
# Bundesstaaten der USA; Delaware fehlt absichtlich (DE = Deutschland)
US_STAATEN = ("A[KLRZ]|C[AOT]|DC|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY]")
# „Hanover, PA“, „New Berlin, United States“: gleichnamige Orte in Nordamerika
_NAMENSVETTER = re.compile(r"[^,;|]*\b(?i:" + "|".join(_STAEDTE) + r")\b[^,;|]*,\s*(?:(?i:United States(?: of America)?|USA|Canada)|US|"
                           + US_STAATEN + r")\b")


def _ohne_namensvettern(ort_text):
    """Ort ohne nordamerikanische Namensvettern deutscher Städte; ist Deutschland ausdrücklich genannt, unverändert."""
    if "," not in ort_text or _DE_NAME_RE.search(ort_text) or _DE_CODE.search(ort_text):
        return ort_text
    return _NAMENSVETTER.sub("", ort_text)


_REMOTE_RE = re.compile(r"\b(Europe|EMEA|EU)\b", re.IGNORECASE)
# Remote ohne Länderbeschränkung (Q44): Ortstext nur aus "Remote" und Weltweit-Wörtern, z. B. "Remote - Worldwide", "Anywhere".
# Strenger als "enthält global": "Global Ventures, New York" bleibt draußen.
_WELTWEIT_RE = re.compile(r"(?:\b(?:remote|worldwide|anywhere|global|weltweit)\b|[\s,()\-/|])+", re.IGNORECASE)


# Nutzer (Q23): Stellen unter 35 Wochenstunden ausblenden, ab 35 behalten. Nur mit Wochenbezug, sonst träfe es "24h-Service".
_WOCHENSTUNDEN_RE = re.compile(r"(\d{1,2}(?:[,.]\d+)?)\s*(?:h|std\.?|stunden|hours|hrs)\s*(?:/|pro|per|je|a)\s*(?:wo|week|wk)",
                               re.IGNORECASE)
_TEILZEIT_RE = re.compile(r"teilzeit|part[- ]?time", re.IGNORECASE)
_VOLLZEIT_RE = re.compile(r"vollzeit|voll-|full[- ]?time", re.IGNORECASE)


def _ist_teilzeit(titel: str) -> bool:
    if stunden := [float(z.replace(",", ".")) for z in _WOCHENSTUNDEN_RE.findall(titel)]:
        return max(stunden) < 35
    return bool(_TEILZEIT_RE.search(titel)) and not _VOLLZEIT_RE.search(titel)


def stellenart(titel: str) -> str | None:
    """Ausgeschlossene Stellenart im Titel (Ausbildung, nicht-akademischer Beruf …), sonst None."""
    if _INGENIEUR_RE.search(titel):
        titel = _TECHNIKER_RE.sub("", titel)  # Q1037: „Ingenieur oder Techniker“ bleibt, Techniker allein nicht
    m = _TITEL_RE.search(titel)
    return m.group(1).lower() if m else None


def ist_relevant(titel: str, ort_text: str, remote: bool) -> tuple[bool, str]:
    if art := stellenart(titel):
        return False, f"Stellenart: {art}"
    if _ist_teilzeit(titel):
        return False, "Stellenart: teilzeit"
    if _DE_RE.search(_ohne_namensvettern(ort_text)) or _DE_CODE.search(ort_text):
        return True, ""
    if remote and (not ort_text.strip() or _REMOTE_RE.search(ort_text) or _WELTWEIT_RE.fullmatch(ort_text)):
        return True, ""
    return False, "Ausland"


_DE_WORT = re.compile(r"\b(?:und|für|wir|mit|ist|nicht|eine[nrms]?|bei|auf|sie|ihre?[nrm]?|zur|zum|das|werden|oder|sowie|du|deine?[nrm]?)\b", re.IGNORECASE)


def _deutscher_text(text: str) -> bool:
    """Anzeigentext selbst deutsch? Gemessen an Beispielseiten: deutsch 16–22 % solcher Wörter, englisch 0 %. Unter 30 Wörtern: im Zweifel ja."""
    woerter = len(re.findall(r"\w+", text))
    return woerter < 30 or len(_DE_WORT.findall(text)) >= 0.05 * woerter


# Nur Gegenbeweis, wenn kein deutscher Ort erkannt ist; mehrdeutige Namen (Georgia, Jordan) fehlen absichtlich
_AUSLAND_RE = re.compile(
    r"\b(?:Dänemark|Denmark|Schweden|Sweden|Norwegen|Norway|Finnland|Finland|Island|Iceland|Irland|Ireland|Niederlande|Netherlands"
    r"|Belgien|Belgium|Luxemburg|Luxembourg|Frankreich|France|Spanien|Spain|Portugal|Italien|Italy|Griechenland|Greece|Polen|Poland"
    r"|Tschechien|Czech(?:ia| Republic)|Slowakei|Slovakia|Slowenien|Slovenia|Ungarn|Hungary|Rumänien|Romania|Bulgarien|Bulgaria"
    r"|Kroatien|Croatia|Serbien|Serbia|Ukraine|Türkei|Turkey|Türkiye|Großbritannien|Vereinigtes Königreich|United Kingdom|England|UK"
    r"|Vereinigte Staaten|United States|USA|Kanada|Canada|Mexiko|Mexico|Brasilien|Brazil|Argentinien|Argentina|Chile|Kolumbien|Colombia"
    r"|China|Taiwan|Hongkong|Hong Kong|Japan|Südkorea|South Korea|Korea|Indien|India|Singapur|Singapore|Malaysia|Thailand|Vietnam"
    r"|Indonesien|Indonesia|Philippinen|Philippines|Australien|Australia|Neuseeland|New Zealand|Südafrika|South Africa|Ägypten|Egypt"
    r"|Israel|Saudi[- ]Arabi(?:en|a)|Vereinigte Arabische Emirate|United Arab Emirates|Marokko|Morocco)\b", re.IGNORECASE)
_W = r"(EUR|€|DKK|SEK|NOK|kr\.?|CHF|GBP|£|PLN|zł|CZK|HUF|RON|USD|US\$|\$|CAD|AUD|SGD|INR|JPY|CNY|BRL|MXN)"
_Z = r"\d{1,3}(?:[.,'’ \u00a0]\d{3})+(?:[.,]\d{2})?|\d{4,7}"
# Gehaltsspanne: zwei Beträge ab 1.000 mit Währung; einzelne Beträge (Umsatz, Bonus) zählen nicht
_SPANNE_RE = re.compile(rf"(?:(?<![A-Za-z]){_W}\s?(?:{_Z})|(?:{_Z})\s?{_W}(?![A-Za-z])|(?:{_Z}))\s*(?:[-–—]|to|bis|and|und)\s*"
                        rf"(?:{_W}\s?(?:{_Z})|(?:{_Z})\s?{_W}(?![A-Za-z])|(?:{_Z}))", re.IGNORECASE)


def _nur_fremdwaehrung(text: str) -> bool:
    """Gehaltsspannen genannt, aber keine in Euro (Nutzer 29.12.2026: Stelle in Dänemark, Gehalt in Kronen)."""
    waehrungen = {w.upper() for m in _SPANNE_RE.finditer(text) for w in m.groups() if w}
    return bool(waehrungen) and not waehrungen & {"EUR", "€"}


# „Hanover, US“, „Stein, CH“, „Hanover, MD“: der Code direkt hinter dem ersten Ort. BE (auch Berlin) und SA (auch Sachsen-Anhalt) fehlen absichtlich
_FREMDCODE = re.compile(r"[^,;|/]*,\s*(?:AT|CH|LI|LU|FR|NL|PL|CZ|SK|HU|SI|HR|RO|BG|RS|BA|GR|IT|ES|PT|GB|UK|IE|DK|SE|NO|FI|IS|EE|LV|LT|UA|RU|TR"
                        r"|IL|AE|EG|ZA|US|CA|MX|BR|AR|CL|CO|PE|CN|JP|KR|IN|SG|MY|ID|VN|PH|TW|HK|TH|AU|NZ|" + US_STAATEN + r")\b")


def fremder_ort(ort: str) -> bool:
    return land(ort) in ("Österreich", "Schweiz") or bool(_AUSLAND_RE.search(ort) or _FREMDCODE.match(ort))


def deutscher_sitz(firma: dict, orte=()) -> bool:
    sitz = firma.get("hauptsitz") or ""
    return (land(sitz) == "Deutschland" or not fremder_ort(sitz) and entfernung.bekannt(sitz, orte)
            or (urlsplit(firma.get("careers_url") or "").hostname or "").endswith(".de"))


def relevant_fuer_firma(stelle: dict, firma: dict, orte=()) -> tuple[bool, str]:
    """Wie ist_relevant; Stellen ohne erkennbaren Ort bleiben bei deutscher Seite, deutschem Sitz oder .de-Adresse (Q1062).
    `orte`: Ortsverzeichnis (db.ortsverzeichnis), belegt deutsche Orte außerhalb der Städteliste."""
    ort, text = stelle.get("ort", ""), stelle.get("text") or ""
    if stelle.get("ausland"):  # belegt durch ortsbeleg.mit_ort
        return False, ist_relevant(stelle["titel"], "", True)[1] or "Ausland"
    # „sprache“ setzt nur der Stellenseiten-Leser und meint das Menü: weltweite Portale zeigen jede Stelle auch unter /de/
    deutsch = stelle.get("sprache") == "de" and _deutscher_text(text)
    if stelle.get("ort_unbekannt") and (deutsch or deutscher_sitz(firma, orte)) and not _nur_fremdwaehrung(text):
        ok, grund = ist_relevant(stelle["titel"], "", True)
        return ok, "ort unbekannt, deutsch" if ok else grund
    ok, grund = ist_relevant(stelle["titel"], ort, stelle.get("remote", False))
    # R15: deutsche Stellenseite mit Ort außerhalb der Städteliste
    if (grund == "Ausland" and not stelle.get("ort_unbekannt") and (deutsch or stelle.get("sprache") == "de" and entfernung.bekannt(ort, orte))
            and not fremder_ort(ort) and not _nur_fremdwaehrung(text)):
        return True, "ort nicht zugeordnet, deutsch"
    return ok, grund


_LEAD_RE = re.compile(r"(?<!\w)(head of|lead|principal|staff|director|vp|vice president|chief|leiter|leitung)(?!\w)", re.IGNORECASE)
_SENIOR_RE = re.compile(r"(?<!\w)(senior|sr\.)(?!\w)", re.IGNORECASE)
_JUNIOR_RE = re.compile(r"(?<!\w)(junior|jr\.|trainee|graduate|entry|berufseinsteiger)(?!\w)", re.IGNORECASE)


def erfahrungslevel(titel: str, jahre: int | None = None) -> str:
    """Stufe aus den Jahren der Anzeige (Junior 0-1, Mid 2-4, Senior 5-7, Lead ab 8); nur ohne Angabe aus dem Titel geschaetzt."""
    if jahre is not None:
        return "Junior" if jahre < 2 else "Mid" if jahre < 5 else "Senior" if jahre < 8 else "Lead"
    for level, rx in (("Lead", _LEAD_RE), ("Senior", _SENIOR_RE), ("Junior", _JUNIOR_RE)):
        if rx.search(titel):
            return level
    return "Mid"


# Englische/umlautfreie Schreibweisen -> deutsche Schreibweise; alles andere in der Schreibweise der Städteliste. Der Treffer ist
# case-insensitive: "BERLIN" (Costco) wurde bis 24.12.2026 so gespeichert und stand neben "Berlin" im Stadt-Filter (Bestand: Migration 061).
_STADT_NAME = {"munich": "München", "muenchen": "München", "cologne": "Köln", "koeln": "Köln",
               "nuremberg": "Nürnberg", "nuernberg": "Nürnberg", "duesseldorf": "Düsseldorf",
               "hanover": "Hannover", "muenster": "Münster"}
_STADT_KANON = {s.lower(): _STADT_NAME.get(s.lower(), s) for s in _STAEDTE}
_STADT_RE = re.compile(r"\b(" + "|".join(_STAEDTE) + r")\b", re.IGNORECASE)


def deutsche_staedte(ort_text: str) -> list[str]:
    ergebnis = []
    for m in _STADT_RE.finditer(_ohne_namensvettern(ort_text)):
        s = _STADT_KANON.get(m.group(1).lower(), m.group(1))  # .get: re.I trifft „KİEL“ als Kiel, .lower() ergibt aber nicht „kiel“
        if s not in ergebnis:
            ergebnis.append(s)
    return ergebnis


_AT_RE = re.compile(r"\b(Austria|Österreich|Oesterreich|Wien|Vienna)\b", re.IGNORECASE)
_CH_RE = re.compile(r"\b(Switzerland|Schweiz|Zürich|Zuerich|Zurich|Genf|Geneva|Basel(?!\s+(?:I{1,3}|IV|V)\b))\b", re.IGNORECASE)  # „Basel IV“ ist eine Bankenregel


def land(ort_text: str) -> str:
    # Deutschland hat Vorrang (der Vorfilter lässt nur Deutschland durch); sonst das zuerst genannte.
    if _DE_RE.search(_ohne_namensvettern(ort_text)) or _DE_CODE.search(ort_text):
        return "Deutschland"
    treffer = [(m.start(), name) for name, rx in (("Österreich", _AT_RE), ("Schweiz", _CH_RE))
               if (m := rx.search(ort_text))]
    return min(treffer)[1] if treffer else ""
