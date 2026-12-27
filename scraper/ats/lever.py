"""Lever: öffentliche Postings-API. README lever/postings-api: „publicly viewable … may be scraped by third parties“."""
import re

from scraper import http
from scraper.abschnitte import abschnitte, text_aus_html
from scraper.ats.daten import objekt_liste, stellen_id

_MODELL = {"remote": "Remote", "hybrid": "Hybrid", "on-site": "Vor Ort"}
_VERTRAG = {"fulltime": "Vollzeit", "vollzeit": "Vollzeit", "parttime": "Teilzeit", "teilzeit": "Teilzeit",
            "contract": "Befristet", "temporary": "Befristet", "fixedterm": "Befristet"}


def hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset()) -> list[dict]:  # bekannte: ignoriert
    stellen = []
    # Die Antwort ist eine nackte Liste; ein Fehlerobjekt darf nicht als „0 Stellen“ gelten.
    for j in objekt_liste({"stellen": http.hole(f"https://api.lever.co/v0/postings/{ats_id}?mode=json").json()}, "stellen"):
        if "uebersprungen" in j:  # Nicht-Objekt aus objekt_liste
            stellen.append(j)
            continue
        k = j.get("categories") or {}
        listen = "".join(f"<h3>{x.get('text') or ''}</h3><ul>{x.get('content') or ''}</ul>" for x in j.get("lists") or [])
        schluss = f"{j.get('salaryDescription') or ''}{j.get('additional') or ''}"
        # Eigene Überschrift: sonst zählte der Schlusstext (oft Benefits) zur letzten Liste, meist den Anforderungen.
        roh = f"{j.get('description') or ''}{listen}" + (f"<h3>Weitere Informationen</h3>{schluss}" if schluss else "")
        text = text_aus_html(roh)
        orte = k.get("allLocations") or [k.get("location")]
        titel = j.get("text")
        stellen.append({
            "ext_id": stellen_id(j.get("id")),
            "titel": titel.strip() if isinstance(titel, str) else titel,
            "ort": ", ".join(o.strip() for o in [*orte, j.get("country")] if o and o.strip()),
            "remote": j.get("workplaceType") == "remote",
            "url": j.get("hostedUrl"),
            "beschreibung_kurz": text[:300],
            "text": text,
            "abschnitte": abschnitte(roh),
            "abteilung": (k.get("department") or k.get("team") or "").strip(),
            "arbeitsmodell": _MODELL.get(j.get("workplaceType"), ""),
            "vertragsart": _VERTRAG.get(re.sub(r"[^a-z]", "", (k.get("commitment") or "").lower()), ""),
        })
    return stellen
