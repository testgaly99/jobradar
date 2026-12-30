"""Sitemap + `JobPosting` als JSON-LD oder Microdata (Stufe 2): eine Anfrage pro Stelle, bekannte Stellen werden nicht
neu geladen. Höchstens MAX_NEU neue Stellenseiten je Firma und Lauf; der Rest folgt an den nächsten Tagen.
`verworfen` (ext_ids nie gespeicherter Seiten) werden nicht geladen. Nur wenn run.py `verworfen` übergibt, meldet der Adapter
bekannte und neu verworfene Seiten als {"ext_id", "verworfen": True}; ohne (Einrichtung, Originalsuche) nie.

ats_id = Sitemap-URL, optional mit Fragment als Filter für Stellen-URLs, z. B. ".../sitemap.xml#/offer/".
"""
import gzip
import hashlib
import io
import json
import re
import zlib
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from html import unescape
from urllib.parse import unquote, urljoin, urlsplit

import requests

from scraper import http
from scraper.abschnitte import abschnitte, text_aus_html
from scraper.filter import deutsche_staedte, stellenart
from scraper.stellenseite import deutscher_text, ort_ersatz, stelle_aus_html

_LD = re.compile(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.S | re.I)
# dm: die JSON-LD-description ist nur ein Anrisstext, Aufgaben/Profil stehen im Seiten-HTML
_DM_TEXT = re.compile(r'data-testid="job-detail-description"[^>]*>(.*?)<[^>]*\bdata-testid=', re.S)
_TEXTFELDER = ("description", "responsibilities", "qualifications", "skills", "jobBenefits")
_MAX_FEHLSERIE = 5  # so viele Ausfälle in Folge (siehe _ausfall): Firma abbrechen statt je bis zu 30 s warten
# Verworfene Seiten (Ausland, abgelaufen, ohne JobPosting) lädt run.py 60–120 Tage lang nicht neu (db.VERWORFEN_MIN/MAX); sie zählen nicht gegen MAX_NEU.
MAX_NEU = 300  # neue Stellenseiten je Firma und Lauf (Plan 2026-11-24 Task 2); schont Lauf und Server
_DE = re.compile(r"/de(?:[/_-]|$)|de[_-]de|germany|deutschland", re.I)
_META = re.compile(r"<meta\b[^>]*>", re.I)
_ATTR = re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')
_VERTRAG = (("TEMPORARY", "Befristet"), ("CONTRACTOR", "Befristet"), ("FULL_TIME", "Vollzeit"), ("PART_TIME", "Teilzeit"))


def _ext_id(url):
    # Nur URL-sichere Zeichen: die Website baut daraus /stellen/<id>, "/" würde zu %2F
    t = urlsplit(url)
    id_ = re.sub(r"[^A-Za-z0-9._~-]+", "-", f"{t.path}?{t.query}").strip("-")
    return id_ if 0 < len(id_) <= 200 else hashlib.sha256(url.encode()).hexdigest()[:32]


def _xml(url):
    return xml_aus(http.hole(url).content)


def xml_aus(inhalt):
    """Sitemap-XML aus Bytes; .xml.gz wird entpackt (auch für die Suche in scraper/einrichtung.py)."""
    if inhalt[:2] == b"\x1f\x8b":  # .xml.gz (z. B. db.jobs); entpackt höchstens so groß wie eine Antwort
        try:
            inhalt = gzip.GzipFile(fileobj=io.BytesIO(inhalt)).read(http.MAX_ANTWORT_BYTES + 1)
        except (EOFError, OSError, zlib.error) as e:
            raise ValueError("Sitemap ungültig oder unvollständig") from e
        if len(inhalt) > http.MAX_ANTWORT_BYTES:
            raise ValueError("Entpackte Sitemap zu groß")
    try:
        return ET.fromstring(inhalt)
    except (ET.ParseError, LookupError):  # LookupError: unbekannte Zeichenkodierung; häufigster Formfehler echter Sitemaps: „&“ in Adressen nicht als &amp; geschrieben
        pass
    try:
        return ET.fromstring(re.sub(rb"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", b"&amp;", inhalt))
    except (ET.ParseError, LookupError):  # z. B. thyssenkrupp: Anführungszeichen mitten in einer Adresse; nur die <loc>-Einträge zählen
        pass
    # Nur eine vollständige Sitemap: eine abgeschnittene Datei würde sonst als ganze Liste gelten und offene Stellen schließen
    ende = re.search(rb"</(urlset|sitemapindex)>\s*$", inhalt)
    if not ende or b"<" + ende.group(1) not in inhalt:
        raise ValueError("Sitemap ungültig oder unvollständig")
    locs = [l.strip() for l in re.findall(rb"<loc>([^<]*)</loc>", inhalt)]  # [^<]: bleibt auch bei tausenden offenen <loc> schnell
    if not locs:
        raise ValueError("Sitemap nicht lesbar")
    index = ende.group(1) == b"sitemapindex"
    wurzel = ET.Element("sitemapindex" if index else "urlset")
    for loc in locs:
        ET.SubElement(ET.SubElement(wurzel, "sitemap" if index else "url"), "loc").text = unescape(loc.decode("utf-8", "replace"))
    return wurzel


_ZWISCHENSPEICHER = {}  # (Sitemap-Adresse ohne #-Fragment, index_aufloesen) -> Adressen; gilt nur innerhalb eines Prozesses/Laufs


def _urls(sitemap, index_aufloesen=True):
    """Adressen der Sitemap, je Prozess nur einmal geladen (mehrere Firmenzeilen teilen oft eine Sitemap).
    Fehler werden nicht gespeichert; der Fragment-Filter wirkt weiter je Zeile in hole_stellen."""
    schluessel = (sitemap, index_aufloesen)
    if schluessel not in _ZWISCHENSPEICHER:
        _ZWISCHENSPEICHER[schluessel] = _urls_laden(sitemap, index_aufloesen)
    return list(_ZWISCHENSPEICHER[schluessel])


def _urls_laden(sitemap, index_aufloesen):
    wurzel = _xml(sitemap)
    if wurzel.tag == "rss":  # SuccessFactors (Hornbach): „sitemap.xml“ ist ein RSS-Stellenfeed, Adresse in <item><link>
        links = [i.findtext("link") for i in wurzel.iter("item")]
        if any(not l or not l.strip() for l in links):
            raise ValueError("Feed-Eintrag ohne Link")
        return [urljoin(sitemap, l.strip()) for l in links]
    if wurzel.tag.rsplit("}", 1)[-1] not in ("urlset", "sitemapindex"):
        raise ValueError("Unerwartete Sitemap-XML-Wurzel")
    # nur <url>/<sitemap>-Einträge, nicht image:loc/video:loc der Erweiterungen
    eintraege = wurzel.findall("{*}url") + wurzel.findall("{*}sitemap")
    locs = [eintrag.find("{*}loc") for eintrag in eintraege]
    if any(loc is None or not loc.text or not loc.text.strip() for loc in locs):
        raise ValueError("Sitemap-Eintrag ohne Link")
    urls = [urljoin(sitemap, loc.text.strip()) for loc in locs]  # Lidl: „sitemap-jobs.xml“ statt voller Adresse
    if index_aufloesen and wurzel.tag.endswith("sitemapindex"):
        return [u for teil in urls for u in _urls(teil, False)]
    return urls


def ort_aus_url(url):
    m = re.search(r'/job/([^/]+)', unquote(urlsplit(url).path), re.I)
    if not m:
        return None
    segment = m.group(1)
    # Numerische Kennungen oder bloße Stellentitel sind kein erkennbarer Ort.
    if not re.match(r'(?:Germany|Deutschland|DE|US|USA|Vietnam|India|China|Japan|France|UK|Singapore|Canada|Australia|Poland|Spain|Italy|Brazil|Remote)(?:-|$)', segment, re.I) and not deutsche_staedte(segment.replace('-', ' ')):
        return None
    return segment.replace('-', ' ')


def _vorgefiltert(url):
    titel = re.sub(r"[-_/]", " ", unquote(urlsplit(url).path)).lower()
    for aus, ein in (("ae", "ä"), ("oe", "ö"), ("ue", "ü")):
        titel = titel.replace(aus, ein)
    ort = ort_aus_url(url)
    ausserhalb = ort and not (re.search(r'\b(?:Germany|Deutschland|DE|Remote)\b', ort, re.I) or deutsche_staedte(ort))
    return bool(stellenart(titel) or ausserhalb)


def _objekte(x):
    if isinstance(x, list):
        for y in x:
            yield from _objekte(y)
    elif isinstance(x, dict):
        yield x
        yield from _objekte(x.get("@graph"))


def _inneres(seite, start):
    """HTML im Element, das bei `start` beginnt (gleichnamige Tags gezählt)."""
    tag = re.match(r"<([a-zA-Z0-9]+)", seite[start:]).group(1)
    tiefe, ende = 0, seite.index(">", start) + 1
    for m in re.compile(rf"<(/?){tag}\b[^>]*>", re.I).finditer(seite, start):
        tiefe += -1 if m.group(1) else 1
        if tiefe == 0:
            return seite[ende:m.start()]
    return seite[ende:]


def _mikrodaten(seite):
    """schema.org-JobPosting als Microdata (SuccessFactors-Karriereseiten) in dieselbe Form wie JSON-LD bringen."""
    treffer = re.search(r'itemtype="https?://schema\.org/JobPosting"', seite, re.I)
    if not treffer:
        return None
    werte = {}
    for m in _META.finditer(seite, treffer.start()):  # Firmenadresse im Seitenkopf ist kein Stellenort
        a = dict((k.lower(), unescape(v)) for k, v in _ATTR.findall(m.group(0)))
        if a.get("itemprop") and "content" in a:
            werte.setdefault(a["itemprop"], a["content"])
    for m in re.compile(r'<(?!meta\b)[a-zA-Z0-9]+\b[^>]*\bitemprop="(title|description|employmentType|validThrough)"').finditer(seite, treffer.start()):
        werte.setdefault(m.group(1), _inneres(seite, m.start()))
    if "description" in werte:  # SuccessFactors hängt Schlagwörter an die Beschreibung
        werte["description"] = re.sub(r'<span class="jobsegments">.*', "", werte["description"], flags=re.S)
    if "title" not in werte:
        og = next((dict(_ATTR.findall(m.group(0))) for m in _META.finditer(seite) if 'property="og:title"' in m.group(0)), {})
        werte["title"] = og.get("content") or ""
    titel = text_aus_html(werte["title"]).strip()
    if not titel:
        return None
    ort = {k: werte[k] for k in ("addressLocality", "addressCountry") if werte.get(k)}
    if not ort and werte.get("streetAddress"):  # nur als Ersatz (_strasse); neben einem Ort gäbe es falsche Arbeitsorte
        ort = {"streetAddress": werte["streetAddress"]}
    return {"@type": "JobPosting", "title": titel, "description": werte.get("description", ""),
            "validThrough": werte.get("validThrough", ""), "employmentType": werte.get("employmentType", ""),
            "jobLocation": [{"address": ort}] if ort else []}


class KeinJobPosting(ValueError):
    """Seite geladen, aber ohne JobPosting; ValueError, damit bestehende Aufrufer (nachruesten, einrichtung) weiter greifen."""


def _jobposting(seite):
    for m in _LD.finditer(seite):
        start = re.search(r"[\[{]", m.group(1))  # Porsche/Bundesbank: Text vor dem JSON
        try:
            daten = json.JSONDecoder(strict=False).raw_decode(m.group(1), start.start())[0] if start else None
        except ValueError:
            continue
        for o in _objekte(daten):
            if o.get("@type") == "JobPosting" and isinstance(o.get("title"), str):  # sonst liest der Rückfall die Überschrift
                return o
    if jp := _mikrodaten(seite):
        return jp
    raise KeinJobPosting("kein JobPosting")


jobposting = _jobposting  # auch für scraper/nachruesten.py


def _liste(x):
    return x if isinstance(x, list) else [x] if x else []


def _deutsch_zuerst(url):
    """Sortierschlüssel: Adressen mit deutschem Sprach-/Länderteil oder deutscher Stadt zuerst (Tagesgrenze)."""
    pfad = unquote(urlsplit(url).path)
    return 0 if _DE.search(pfad) or deutsche_staedte(re.sub(r"[-_/]", " ", pfad)) else 1


def _tag():
    return date.today().toordinal()


def reihenfolge(urls, ist_neu):
    """Deutsche Adressen zuerst. Gibt es mehr neue Adressen als MAX_NEU, wandert der Startpunkt täglich um MAX_NEU:
    Seiten, die nie gespeichert werden, belegen so nicht jeden Tag dieselben Plätze."""
    gruppen = {}
    for x in urls:
        gruppen.setdefault(_deutsch_zuerst(x[1]), []).append(x)
    aus = []
    for g in sorted(gruppen):
        teil = gruppen[g]
        neu = [x for x in teil if ist_neu(x)]
        if len(neu) > MAX_NEU:
            k = (_tag() * MAX_NEU) % len(neu)
            neu = neu[k:] + neu[:k]
            teil = neu + [x for x in teil if not ist_neu(x)]
        aus += teil
    return aus


def _ratenbegrenzt(e):
    antwort = e.response if isinstance(e, requests.HTTPError) else None
    return antwort is not None and antwort.status_code == 429


def _ausfall(e):
    """Host fällt aus (Zeitüberschreitung, keine Verbindung, 5xx, 429). 404/410 und robots.txt zählen nicht."""
    if isinstance(e, (requests.ConnectionError, requests.Timeout)):
        return True
    antwort = e.response if isinstance(e, requests.HTTPError) else None
    return antwort is not None and (antwort.status_code >= 500 or antwort.status_code == 429)


def _seitentext(antwort):
    # ohne charset im Header nähme requests ISO-8859-1; Stellenseiten sind in der Praxis UTF-8
    if "charset" in antwort.headers.get("content-type", "").lower():
        return antwort.text
    return antwort.content.decode("utf-8", "replace")


def _ort(jp):
    standorte = _liste(jp.get("jobLocation"))
    orte, laender = [], []
    for o in standorte:
        a = o.get("address") if isinstance(o, dict) else o
        if isinstance(a, dict):
            orte.append(a.get("addressLocality"))
            laender.append(a.get("addressCountry"))
        else:
            orte.append(a)  # schema.org erlaubt Text statt Place/PostalAddress
    if not standorte:  # nur als Ersatz, z. B. dm-Remote-Stellen ohne jobLocation
        laender = _liste(jp.get("applicantLocationRequirements"))
    teile = orte + [l.get("name") if isinstance(l, dict) else l for l in laender]
    return ", ".join(dict.fromkeys(str(t).strip() for t in teile if t))


def _strasse(jp):
    """Manche Karriereseiten schreiben „Ort, Land, PLZ“ nur ins Straßenfeld."""
    adressen = [o.get("address") for o in _liste(jp.get("jobLocation")) if isinstance(o, dict)]
    return ", ".join(dict.fromkeys(a["streetAddress"].strip() for a in adressen
                                   if isinstance(a, dict) and isinstance(a.get("streetAddress"), str) and a["streetAddress"].strip()))


def _arbeitsorte(jp):
    result = []
    for ort in _liste(jp.get('jobLocation'))[:20]:
        a = ort.get('address') if isinstance(ort, dict) else None
        if not isinstance(a, dict):
            continue
        a = dict(a)
        if isinstance(a.get('addressCountry'), dict):
            a['addressCountry'] = a['addressCountry'].get('name')
        felder = {'streetAddress': 300, 'postalCode': 20, 'addressLocality': 160, 'addressCountry': 100}
        if any(a.get(k) is not None and (not isinstance(a[k], str) or len(a[k]) > grenze) for k, grenze in felder.items()):
            continue
        if not all(isinstance(a.get(k), str) and a[k].strip() for k in ('streetAddress', 'addressLocality')):
            continue
        result.append({k: a[k].strip() for k in felder if a.get(k)})
    return result


def _stelle(seite, url, ext_id, heute):
    jp = _jobposting(seite)
    ablauf = str(jp.get("validThrough") or "")[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", ablauf) and ablauf < heute:
        return None
    # Porsche/Bundesbank liefern das HTML entity-escaped, Neura hat wörtliche "\n"
    felder = [jp[k] for k in _TEXTFELDER if isinstance(jp.get(k), str)]
    roh = "\n".join(t if "<" in t else unescape(t) for t in felder)
    if m := _DM_TEXT.search(seite):
        roh += "\n" + m.group(1)
    roh = roh.replace("\\n", "\n")
    text = text_aus_html(roh)
    remote = jp.get("jobLocationType") == "TELECOMMUTE"
    typen = _liste(jp.get("employmentType"))
    titel, ort, ohne_ort = unescape(jp["title"]).strip(), _ort(jp), {}
    if not ort and not remote:  # „Ort fehlt“ heißt nicht „Ausland“
        ort = ort_ersatz(seite, url, titel, _strasse(jp))
        if not ort and deutscher_text(text):  # Q1062; Textsprache statt lang-Attribut: das gilt oft für die ganze Karriereseite
            ohne_ort = {"ort_unbekannt": True, "sprache": "de"}
    return {
        **ohne_ort,
        "ext_id": ext_id,
        "titel": titel,
        "ort": ort,
        "remote": remote,
        "url": url,
        "beschreibung_kurz": text[:300],
        "text": text,
        "abschnitte": abschnitte(roh),
        "abteilung": "",
        "arbeitsmodell": "Remote" if remote else "",
        "arbeitsorte": _arbeitsorte(jp),
        "vertragsart": next((v for k, v in _VERTRAG if k in typen), ""),
    }


def im_filter(url: str, filter_: str) -> bool:
    """`filter_` = Text hinter dem ersten „#“ der ats_id; „/de-DE/#/job/“ verlangt beide Teile."""
    return all(teil in url for teil in filter_.split("#"))


def hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset(),
                verworfen: frozenset[str] | None = None) -> list[dict]:
    melden, verworfen = verworfen is not None, verworfen or frozenset()
    sitemap, _, filter_ = ats_id.partition("#")  # das Fragment wird nie abgerufen
    heute = date.today().isoformat()
    # Gleiche ID, andere URL: die erste gilt, jede weitere wird gemeldet (run.py schließt dann nichts).
    urls, stellen = {}, []
    for url in _urls(sitemap):  # Fehler der Sitemap selbst kippen die Firma
        if not im_filter(url, filter_):
            continue
        ext_id = _ext_id(url)
        if ext_id in urls and urls[ext_id] != url:
            stellen.append({"uebersprungen": "doppelte ID"})
            continue
        urls[ext_id] = url
    zaehler, fehlserie, neu, vertagt, ohne_jp = Counter(), 0, 0, False, []
    for ext_id, url in reihenfolge(list(urls.items()), lambda x: x[0] not in bekannte and x[0] not in verworfen and not _vorgefiltert(x[1])):
        if _vorgefiltert(url):
            zaehler["vorgefiltert"] += 1
            continue
        # shortcut: eine bekannte Stelle, deren validThrough abläuft, bleibt offen, solange sie in der Sitemap steht;
        # Upgrade: bekannte Stellen alle N Tage neu laden
        if ext_id in bekannte:
            zaehler["unverändert"] += 1
            stellen.append({"ext_id": ext_id, "unveraendert": True})
            continue
        if ext_id in verworfen:  # nach „bekannt“: eine gespeicherte Stelle bleibt „unverändert“
            zaehler["verworfen bekannt"] += 1
            if melden:  # run.py zählt sie weiter als gefunden (sonst Fehlalarm „Stellenzahl eingebrochen“)
                stellen.append({"ext_id": ext_id, "verworfen": True})
            continue
        if vertagt or neu >= MAX_NEU:  # Rest morgen; der Lauf schließt dann nichts
            vertagt = True
            zaehler["vertagt"] += 1
            continue
        neu += 1
        try:
            seite = _seitentext(http.hole(url))
            fehlserie = 0  # Seite geladen: der Host lebt
            try:
                s = _stelle(seite, url, ext_id, heute)
            except KeinJobPosting:  # Rückfall nur hier: eightfold/phenom/liste nutzen _stelle ohne ihn
                s = stelle_aus_html(seite, url)
                if s is None:
                    zaehler["kein_bewerben"] += 1
                    raise
                s["ext_id"] = ext_id
                zaehler["ohne_jobposting"] += 1
        except Exception as e:  # eine Anzeige darf nie die ganze Firma kippen
            if _ratenbegrenzt(e):  # 429: der Host will heute nicht mehr; kein Defekt
                vertagt = True
                zaehler["vertagt"] += 1
                continue
            # Marker nur: Seite ohne JobPosting oder HTTP 404/410; nie bei Abruffehlern oder Fehlern in unserem Code
            if isinstance(e, KeinJobPosting):
                ohne_jp.append({"ext_id": ext_id, "verworfen": True})
            elif (melden and isinstance(e, requests.HTTPError) and e.response is not None
                  and e.response.status_code in (404, 410)):
                stellen.append({"ext_id": ext_id, "verworfen": True})  # dauerhaft unbrauchbar: run.py merkt es sich
            zaehler[f"übersprungen ({type(e).__name__})"] += 1
            if _ausfall(e):
                fehlserie += 1
                if fehlserie >= _MAX_FEHLSERIE:
                    raise RuntimeError(f"{urlsplit(url).netloc}: {fehlserie} Detailseiten in Folge nicht erreichbar, "
                                       f"zuletzt {type(e).__name__}: {e}") from e
            continue
        if s is None:
            zaehler["abgelaufen"] += 1
            if melden:
                stellen.append({"ext_id": ext_id, "verworfen": True})
        else:
            zaehler["geladen"] += 1
            stellen.append(s)
    # Keine einzige Stelle gelesen (JobPosting oder Rückfall; z. B. Wartungs- oder Bot-Seite mit Status 200 überall): nichts auf Monate verwerfen
    if melden and (zaehler["geladen"] or zaehler["abgelaufen"]):
        stellen += ohne_jp
    if vertagt:
        stellen.append({"uebersprungen": "vertagt"})
    print(f"Hinweis: {sitemap}: {len(urls)} Stellen-URLs, " + ", ".join(f"{k}: {v}" for k, v in zaehler.items()))
    return stellen
