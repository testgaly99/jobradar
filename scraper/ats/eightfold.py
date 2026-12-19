"""Eightfold-Karriereportale (Plan 2026-12-18 Task 2): öffentliche Suche nach Land, Detail über das JSON-LD der Stellenseite.

Suche: `<basis>/api/pcsx/search?domain=<domain>&query=&location=Germany&start=<n>` (Probe-Lauf 50511323743: JSON mit
data.count und data.positions, 10 je Seite, positionUrl relativ). Die Stellenseite `<basis><positionUrl>` ist HTML mit
JSON-LD JobPosting und wird wie im Sitemap-Weg gelesen (`sitemap._stelle`); nur neue Stellen nach Titelvorfilter.
ats_id = `<basis>#<domain>`, z. B. https://apply.careers.microsoft.com#microsoft.com.
"""
from collections import Counter
from datetime import date
from urllib.parse import quote, urlsplit

from scraper import http
from scraper.ats import sitemap
from scraper.ats.phenom import SCHUTZ_BEKANNTE
from scraper.filter import ist_relevant, land

MAX_SEITEN = 200  # Notbremse gegen Endlosschleife bei falscher Gesamtzahl


def hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset()) -> list[dict]:
    basis, _, domain = ats_id.partition("#")
    t = urlsplit(basis)
    if t.scheme != "https" or not t.hostname or t.path not in ("", "/") or not domain:
        raise ValueError("Eightfold-Kennung muss <https-Basisadresse>#<domain> sein")
    basis = f"{t.scheme}://{t.netloc}"
    suche = f"{basis}/api/pcsx/search?domain={quote(domain)}&query=&location=Germany&start="

    positionen, gesamt, start, zaehler, begrenzt = {}, 0, 0, Counter(), False
    for _ in range(MAX_SEITEN):
        try:
            daten = (http.hole(suche + str(start)).json() or {}).get("data") or {}
        except Exception as e:
            if not sitemap._ratenbegrenzt(e):
                raise  # robots-Verbot, 403 usw. gehören in den Bericht der Firma
            begrenzt = True
            break
        treffer = daten.get("count")
        if type(treffer) is not int or treffer < 0:
            raise ValueError("Eightfold-Antwort ohne data.count")
        gesamt = max(gesamt, treffer)
        # nur Pfade auf dem eigenen Host („//host“, „https://…“, „@host“ würden woanders hinführen)
        seite = [p for p in daten.get("positions") or [] if isinstance(p, dict)
                 and str(p.get("positionUrl") or "").startswith("/") and not str(p["positionUrl"]).startswith("//")]
        neu = {p["positionUrl"]: p for p in seite if p["positionUrl"] not in positionen}
        positionen.update(neu)
        if not neu or len(positionen) >= gesamt:
            break
        start += len(daten.get("positions") or [])  # auch übersprungene Einträge zählen für den Versatz
    vollstaendig = len(positionen) >= gesamt and not begrenzt

    stellen, neue = [], []
    for pos in positionen.values():
        url = basis + pos["positionUrl"]
        ext_id = sitemap._ext_id(url)
        if ext_id in bekannte:
            zaehler["unverändert"] += 1
            stellen.append({"ext_id": ext_id, "unveraendert": True})
        elif not ist_relevant(str(pos.get("name") or ""), "Deutschland", False)[0]:
            zaehler["vorgefiltert"] += 1  # derselbe Titelfilter wie in run.py: Detailseite wäre umsonst
        else:
            neue.append((url, ext_id, pos))

    if len(bekannte) >= SCHUTZ_BEKANNTE and not zaehler["unverändert"] and not begrenzt:
        # Leere Antwort oder geänderte Adressform: sonst schlösse run.py alle offenen Stellen. Nach 429 schützt „unvollstaendig“.
        raise LookupError(f"Eightfold: keine der {len(bekannte)} offenen Stellen unter {len(positionen)} Treffern "
                          f"wiedererkannt (Adressschema?); bekannt z. B. {min(bekannte)[:60]}")
    heute, fehlserie, vertagt = date.today().isoformat(), 0, begrenzt  # nach Listen-429 keine Detailabrufe
    for versuche, (url, ext_id, pos) in enumerate(neue):
        if vertagt or versuche >= sitemap.MAX_NEU:  # Rest morgen; die Liste ist vollständig, Verschwundenes darf schließen
            vertagt = True
            zaehler["vertagt"] += 1
            continue
        try:
            s = sitemap._stelle(sitemap._seitentext(http.hole(url)), url, ext_id, heute)
            fehlserie = 0
        except Exception as e:  # eine Anzeige darf nie die ganze Firma kippen
            if sitemap._ratenbegrenzt(e):
                vertagt = True
                zaehler["vertagt"] += 1
                continue
            zaehler[f"übersprungen ({type(e).__name__})"] += 1
            if sitemap._ausfall(e):
                fehlserie += 1
                if fehlserie >= sitemap._MAX_FEHLSERIE:
                    raise RuntimeError(f"{basis}: {fehlserie} Detailseiten in Folge nicht erreichbar, "
                                       f"zuletzt {type(e).__name__}: {e}") from e
            continue
        if s is None:
            zaehler["abgelaufen"] += 1
            continue
        orte = [o for o in pos.get("locations") or [] if isinstance(o, str)]
        if land(s["ort"]) != "Deutschland" and orte:  # die Suche war auf Deutschland eingeschränkt
            s["ort"] = ", ".join(dict.fromkeys(orte))
        s["abteilung"] = str(pos.get("department") or "")
        zaehler["geladen"] += 1
        stellen.append(s)
    if vertagt:
        stellen.append({"uebersprungen": "vertagt"})
    if not vollstaendig:  # Liste nicht ganz gelesen: nichts schließen
        stellen.append({"uebersprungen": "unvollstaendig"})
    print(f"Hinweis: {basis}: {len(positionen)} von {gesamt} Treffern, "
          + ", ".join(f"{k}: {v}" for k, v in zaehler.items()))
    return stellen
