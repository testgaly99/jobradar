"""Phenom-Karriereportale (Plan 2026-12-06 Task 2): erst nach Land filtern, dann nur neue Stellen laden.

Die öffentliche Suchseite fragt `<basis>/widgets` (refineSearch) ab; genau diese Anfrage mit der Länderauswahl des
Portals nutzt der Adapter (robots.txt erlaubte /widgets bei allen 27 geprüften Portalen, Probe-Lauf 47638087358).
Ablauf: 1 ungefilterte Anfrage (Facetten) -> Deutschland-Wert („Germany“, „Deutschland“, „DEU“, „Allemagne“ …),
gefilterte Seiten bis totalHits, Detailseite (JSON-LD wie der Sitemap-Weg) nur für neue Stellen.

ats_id = Basisadresse mit Region/Sprache, z. B. https://careers.abb/dach/de.
ext_id wie im Sitemap-Weg: `sitemap._ext_id` der Stellenadresse <basis>/job/<jobId>/<Titel>. Wiedererkannt wird eine
gespeicherte Stelle an <jobId>; der Titel-Teil darf abweichen (Phenom-Schreibweise, späterer Titelwechsel).
"""
import re
from collections import Counter
from datetime import date
from urllib.parse import quote

import requests

from scraper import http
from scraper.ats import sitemap
from scraper.filter import ist_relevant, land
from scraper.portal_probe import deutschland_wert, facetten_aus, phenom_basis, widgets_koerper

SEITE = 100  # erbetene Treffer je gefilterter Anfrage; liefert das Portal weniger, wird um die gelieferte Zahl geblättert
KLEIN = 10  # im Probe-Lauf bei allen Portalen bewährt: ungefilterte Anfrage und Ersatz, wenn ein Portal SEITE ablehnt
MAX_SEITEN = 200  # Notbremse; 200 × 10 Treffer liegt weit über der größten Deutschland-Zahl der Probe (370)
SCHUTZ_BEKANNTE = 5  # ab so vielen offenen Stellen muss mindestens eine wiedererkannt werden (sonst Adressschema falsch)
_JOB = re.compile(r"(?:^|-)job-(.+)$")


def _kennung(jid):
    """jobId so, wie sie in einer per sitemap._ext_id gebildeten ext_id steht."""
    return re.sub(r"[^A-Za-z0-9._~-]+", "-", quote(jid, safe="")).strip("-")


def job_url(basis, job):
    titel = re.sub(r"[^A-Za-z0-9]+", "-", str(job.get("title") or "")).strip("-") or "job"
    return f"{basis}/job/{quote(str(job['jobId']).strip(), safe='')}/{titel}"


def _anfrage(widgets, region, sprache, wert, von, groesse):
    koerper = widgets_koerper(region, sprache, wert)
    koerper.update({"from": von, "size": groesse})
    r = (http.sende(widgets, koerper).json() or {}).get("refineSearch") or {}
    jobs = (r.get("data") or {}).get("jobs") or []
    return r.get("totalHits"), [j for j in jobs if isinstance(j, dict)]


def _liste(widgets, region, sprache, wert):
    """Alle Treffer der Deutschland-Auswahl: (totalHits, {jobId: Job}). Weniger als totalHits = unvollständig."""
    jobs, von, groesse, gesamt = {}, 0, SEITE, 0
    for _ in range(MAX_SEITEN):
        try:
            treffer, seite = _anfrage(widgets, region, sprache, wert, von, groesse)
        except requests.HTTPError as e:
            status = getattr(e.response, "status_code", None) or 0
            if von == 0 and groesse > KLEIN and 400 <= status < 500 and status != 429:
                groesse = KLEIN  # Portal lehnt große Seiten ab: mit der bewährten Größe von vorn
                continue
            raise
        if type(treffer) is not int or treffer < 0:
            raise ValueError("Phenom-Antwort ohne totalHits")
        gesamt = max(gesamt, treffer)
        neu = 0
        for j in seite:
            jid = str(j.get("jobId") or "").strip()
            if jid and jid not in jobs:
                jobs[jid] = j
                neu += 1
        if not neu or len(jobs) >= gesamt:  # leere Seite oder nur Wiederholungen: Ende (ggf. unvollständig)
            break
        von += len(seite)
    return gesamt, jobs


def _ort_liste(job):
    teile = job.get("multi_location") if isinstance(job.get("multi_location"), list) else []
    teile = [t.strip() for t in teile if isinstance(t, str) and t.strip()]
    if not teile:
        teile = [job[k].strip() for k in ("location", "cityStateCountry") if isinstance(job.get(k), str) and job[k].strip()][:1]
    return ", ".join(dict.fromkeys(teile))


def _mit_deutschland(ort, job):
    """Die Stelle steht in der Deutschland-Auswahl des Portals: nennt die Detailseite nur einen Auslandsort (z. B.
    „Boston“ bei „Boston; München“), kommen die Orte der Liste dazu, notfalls „Deutschland“."""
    if land(ort) == "Deutschland":
        return ort
    ort = ", ".join(dict.fromkeys(t for t in (ort, _ort_liste(job)) if t))
    return ort if land(ort) == "Deutschland" else (ort + ", " if ort else "") + "Deutschland"


def hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset()) -> list[dict]:
    pb = phenom_basis(ats_id)
    if not pb:
        raise ValueError("Phenom-Basisadresse ohne Region/Sprache")
    basis, region, sprache = pb
    widgets = basis + "/widgets"
    wert = deutschland_wert(facetten_aus(http.sende(widgets, widgets_koerper(region, sprache, None)).json()))
    if wert is None:  # Fehlerzeile im Bericht, nichts geschlossen (Review Focus 2)
        raise LookupError("Phenom: keine Deutschland-Auswahl im Portal")
    gesamt, jobs = _liste(widgets, region, sprache, wert)

    reste = [(m.group(1), k) for k in sorted(bekannte) if (m := _JOB.search(k))]
    stellen, neue, zaehler = [], [], Counter()
    for jid, job in jobs.items():
        j = _kennung(jid)
        alt = next((k for rest, k in reste if rest == j or rest.startswith(j + "-")), None)
        if alt:
            zaehler["unverändert"] += 1
            stellen.append({"ext_id": alt, "unveraendert": True})
        elif not ist_relevant(str(job.get("title") or ""), "Deutschland", False)[0]:
            zaehler["vorgefiltert"] += 1  # derselbe Titelfilter wie in run.py: Detailseite wäre umsonst
        else:
            neue.append(job)
    if len(bekannte) >= SCHUTZ_BEKANNTE and not zaehler["unverändert"]:
        # Falsches Adressschema beim Umstieg vom Sitemap-Weg oder leere Antwort trotz Länderauswahl: sonst schlösse
        # run.py alle offenen Stellen (und legte sie ggf. neu an)
        raise LookupError(f"Phenom: keine der {len(bekannte)} offenen Stellen wiedererkannt (Adressschema?)")

    heute, fehlserie, versuche, vertagt = date.today().isoformat(), 0, 0, False
    for job in neue:
        if vertagt or versuche >= sitemap.MAX_NEU:  # Rest morgen; die Liste ist vollständig, Verschwundenes darf schließen
            vertagt = True
            zaehler["vertagt"] += 1
            continue
        versuche += 1
        url = job_url(basis, job)
        try:
            seite = sitemap._seitentext(http.hole(url))
            fehlserie = 0
            s = sitemap._stelle(seite, url, sitemap._ext_id(url), heute)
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
        s["ort"] = _mit_deutschland(s["ort"], job)
        zaehler["geladen"] += 1
        stellen.append(s)
    if vertagt:
        stellen.append({"uebersprungen": "vertagt"})
    if len(jobs) < gesamt:  # Liste nicht ganz gelesen: nichts schließen (Review Focus 3)
        stellen.append({"uebersprungen": "unvollstaendig"})
    print(f"Hinweis: {basis}: Länderauswahl {wert}: {len(jobs)} von {gesamt} Treffern, "
          + ", ".join(f"{k}: {v}" for k, v in zaehler.items()))
    return stellen
