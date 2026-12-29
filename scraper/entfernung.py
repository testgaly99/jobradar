"""Luftlinie einer Stelle zu München (Task 12): Ort → Koordinate über das Ortsverzeichnis (Mittel der Haltestellen)."""
import math
import re

MUENCHEN = (48.137, 11.575)
_ENGLISCH = {"munich": "münchen", "nuremberg": "nürnberg", "cologne": "köln", "frankfurt": "frankfurt am main",
             "hanover": "hannover", "dusseldorf": "düsseldorf"}
_UMLAUTE = (("ae", "ä"), ("oe", "ö"), ("ue", "ü"), ("ss", "ß"))


def ortsname(roh):
    name = re.sub(r"\([^)]*\)|[\"'„“”]", "", (roh or "").split(",")[0]).strip().lower()
    return _ENGLISCH.get(name, name)


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _finde(name, verzeichnis):
    if name in verzeichnis:
        return verzeichnis[name]
    for a, b in _UMLAUTE:
        name = name.replace(a, b)
    return verzeichnis.get(name)


def bekannt(ort, verzeichnis):
    """Steht einer der genannten Orte („Norderstedt / Ulm“) im Verzeichnis deutscher Orte?"""
    return any(_finde(ortsname(o), verzeichnis or {}) for o in re.split(r"[/;|]", ort or ""))


def entfernung_km(stelle, verzeichnis):
    """Kleinste gerundete Entfernung der Arbeitsorte (sonst Städte, sonst Ort); kein Ort bekannt → None."""
    orte = [a.get("addressLocality") for a in stelle.get("arbeitsorte") or [] if isinstance(a, dict)]
    kandidaten = [o for o in orte if o] or [o for o in stelle.get("staedte") or [] if o] or [stelle.get("ort")]
    treffer = [_finde(ortsname(o), verzeichnis) for o in kandidaten]
    werte = [round(km(MUENCHEN, t)) for t in treffer if t]
    return min(werte) if werte else None
