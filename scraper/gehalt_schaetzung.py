"""Gehaltsschätzung für Stellen ohne eigene Angabe (Q133): Median aus offenen Stellen mit Angabe, ohne KI."""
from statistics import median

from scraper.titel_vergleich import aehnlichkeit

MIN_FIRMA, MIN_AEHNLICH, MIN_AEHNLICHKEIT = 2, 3, 0.5


def schaetze(stelle, offene):
    """{"min", "max", "quelle": "firma"|"aehnlich", "anzahl"} oder None. Stufe 1: >= 2 Stellen derselben Firma, Stufe 2:
    >= 3 Stellen anderer Firmen (nicht in Österreich/Schweiz); beide mit Ähnlichkeit >= 0,5 und gleichem Erfahrungslevel.
    Stellen mit eigener Angabe bekommen keine Schätzung; keine weitere Quelle (Q134)."""
    level = stelle.get("erfahrungslevel")
    if stelle.get("f_gehalt_max") is not None or not level:
        return None
    passend = [o for o in offene if o.get("f_gehalt_min") is not None and o.get("f_gehalt_max") is not None
               and o.get("erfahrungslevel") == level and aehnlichkeit(stelle["titel"], o["titel"]) >= MIN_AEHNLICHKEIT]
    eigene = [o for o in passend if o["unternehmen"] == stelle["unternehmen"]]
    fremde = [o for o in passend if o["unternehmen"] != stelle["unternehmen"] and o.get("land") not in ("Österreich", "Schweiz")]
    for quelle, gruppe, mindestens in (("firma", eigene, MIN_FIRMA), ("aehnlich", fremde, MIN_AEHNLICH)):
        if len(gruppe) >= mindestens:
            return {"min": round(median(o["f_gehalt_min"] for o in gruppe)),
                    "max": round(median(o["f_gehalt_max"] for o in gruppe)), "quelle": quelle, "anzahl": len(gruppe)}
    return None
