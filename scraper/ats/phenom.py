"""Phenom-Karriereportale (Plan 2026-12-06 Task 2): erst nach Land filtern, dann nur neue Stellen laden.

Die öffentliche Suchseite fragt `<basis>/widgets` (refineSearch) ab; genau diese Anfrage mit der Länderauswahl des
Portals nutzt der Adapter (robots.txt erlaubte /widgets bei allen 27 geprüften Portalen, Probe-Lauf 47638087358).
Ablauf: 1 ungefilterte Anfrage (Facetten) -> Deutschland-Wert („Germany“, „Deutschland“, „DEU“, „Allemagne“ …),
gefilterte Seiten bis totalHits, Detailseite (JSON-LD wie der Sitemap-Weg) nur für neue Stellen.

ats_id = Basisadresse mit Region/Sprache, z. B. https://careers.abb/dach/de.
ext_id wie im Sitemap-Weg: `sitemap._ext_id` der Stellenadresse <basis>/job/<Kennung>/<Titel>. Wiedererkannt wird eine
gespeicherte Stelle an der Kennung; der Titel-Teil darf abweichen (Phenom-Schreibweise, späterer Titelwechsel). Welches
Feld die Kennung ist, zeigen die bekannten Stellen (EnBW, Probe 47643861108: nicht jobId); neue Adressen nutzen dasselbe.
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
# P73 (3) Weg B1 (Q709): verrutschte Sortierung zufällig je Abruf (Probe 48109833078) → einmal mit anderen Seitengrenzen
ZWEITE_SEITE = 50
MAX_SEITEN = 200  # Notbremse; 200 × 10 Treffer liegt weit über der größten Deutschland-Zahl der Probe (370)
SCHUTZ_BEKANNTE = 5  # ab so vielen offenen Stellen muss mindestens eine wiedererkannt werden (sonst Adressschema falsch)
KENNUNGEN = ("jobId", "jobSeqNo", "reqId")  # Felder, die als <Kennung> in Stellenadressen vorkommen
_JOB = re.compile(r"(?:^|-)job-(.+)$")


def _kennung(jid):
    """Kennung so, wie sie in einer per sitemap._ext_id gebildeten ext_id steht."""
    return re.sub(r"[^A-Za-z0-9._~-]+", "-", quote(jid, safe="")).strip("-")


def job_url(basis, job, feld="jobId"):
    titel = re.sub(r"[^A-Za-z0-9]+", "-", str(job.get("title") or "")).strip("-") or "job"
    return f"{basis}/job/{quote(str(job.get(feld) or job['jobId']).strip(), safe='')}/{titel}"


def _anfrage(widgets, region, sprache, wert, von, groesse):
    koerper = widgets_koerper(region, sprache, wert)
    koerper.update({"from": von, "size": groesse})
    r = (http.sende(widgets, koerper).json() or {}).get("refineSearch") or {}
    jobs = (r.get("data") or {}).get("jobs") or []
    return r.get("totalHits"), [j for j in jobs if isinstance(j, dict)]


def _liste(widgets, region, sprache, wert, groesse=SEITE):
    """Alle Treffer der Deutschland-Auswahl: (totalHits, {jobId: Job}, Wiederholungen). Weniger als totalHits =
    unvollständig; die Wiederholungen zeigen den Grund (P73 (3)): aus einer Vorseite = instabile Sortierung beim Blättern,
    in derselben Seite = Mehrfachorte als eigene Treffer."""
    jobs, von, gesamt, wdh = {}, 0, 0, Counter()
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
        neu, vorher = 0, set(jobs)
        for j in seite:
            jid = str(j.get("jobId") or "").strip()
            if jid and jid not in jobs:
                jobs[jid] = j
                neu += 1
            elif jid:
                wdh["wiederholt (Vorseite)" if jid in vorher else "wiederholt (gleiche Seite)"] += 1
        if not neu or len(jobs) >= gesamt:  # leere Seite oder nur Wiederholungen: Ende (ggf. unvollständig)
            break
        von += len(seite)
    return gesamt, jobs, wdh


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
    gesamt, jobs, zaehler = _liste(widgets, region, sprache, wert)
    if len(jobs) < gesamt and zaehler["wiederholt (Vorseite)"]:  # höchstens ein Zusatzdurchgang
        _, zweite, _ = _liste(widgets, region, sprache, wert, ZWEITE_SEITE)
        neu = {k: v for k, v in zweite.items() if k not in jobs}
        jobs.update(neu)
        zaehler["zweiter Durchgang neu"] = len(neu)
    # Mehrfachorte zählen in totalHits mehrfach, es fehlt dann nichts (Entwurf Regel A)
    vollstaendig = len(jobs) + zaehler["wiederholt (gleiche Seite)"] >= gesamt

    reste = [(m.group(1), k) for k in sorted(bekannte) if (m := _JOB.search(k))]
    stellen, neue, felder = [], [], Counter()
    for job in jobs.values():
        alt = None
        for feld in KENNUNGEN:
            j = _kennung(str(job.get(feld) or "").strip())
            alt = j and next((k for rest, k in reste if rest == j or rest.startswith(j + "-")), None)
            if alt:
                felder[feld] += 1
                break
        if alt:
            zaehler["unverändert"] += 1
            stellen.append({"ext_id": alt, "unveraendert": True})
        elif not ist_relevant(str(job.get("title") or ""), "Deutschland", False)[0]:
            zaehler["vorgefiltert"] += 1  # derselbe Titelfilter wie in run.py: Detailseite wäre umsonst
        else:
            neue.append(job)
    if len(bekannte) >= SCHUTZ_BEKANNTE and not zaehler["unverändert"]:
        # Falsches Adressschema beim Umstieg vom Sitemap-Weg oder leere Antwort trotz Länderauswahl: sonst schlösse
        # run.py alle offenen Stellen (und legte sie ggf. neu an). Beispiele: öffentliche Stellenkennungen, kein Geheimnis
        beispiel = next(iter(jobs.values()), {})
        raise LookupError(f"Phenom: keine der {len(bekannte)} offenen Stellen unter {len(jobs)} Treffern wiedererkannt "
                          f"(Adressschema?); bekannt z. B. {(reste[0][0] if reste else min(bekannte))[:50]}; Liste z. B. "
                          + ", ".join(f"{f}={beispiel.get(f)}" for f in KENNUNGEN))
    feld = felder.most_common(1)[0][0] if felder else "jobId"

    heute, fehlserie, versuche, vertagt = date.today().isoformat(), 0, 0, False
    for job in neue:
        if vertagt or versuche >= sitemap.MAX_NEU:  # Rest morgen; die Liste ist vollständig, Verschwundenes darf schließen
            vertagt = True
            zaehler["vertagt"] += 1
            continue
        versuche += 1
        url = job_url(basis, job, feld)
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
    if not vollstaendig:  # Liste nicht ganz gelesen: nichts schließen (Review Focus 3)
        stellen.append({"uebersprungen": "unvollstaendig"})
    print(f"Hinweis: {basis}: Länderauswahl {wert}: {len(jobs)} von {gesamt} Treffern, Kennung {feld}, "
          + ", ".join(f"{k}: {v}" for k, v in zaehler.items()))
    return stellen
