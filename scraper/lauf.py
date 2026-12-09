"""Gemeinsame Ergebnisregel aller Läufe: grün = fertig, grün + Notiz = fremder Ausfall, rot = jemand muss handeln."""
import os

import requests

from . import claude_cli, http, ki, telegram
from .fehler import DatenbankFehler, kurzfehler

VOLLSTAENDIG = "vollstaendig"
TEILWEISE = "teilweise"
HANDLUNGSBEDARF = "handlungsbedarf"
# Name des Workflow-Schritts, den Läufe nur bei „teilweise“ ausführen; der Wächter erkennt Teilergebnisse daran.
TEILERGEBNIS_SCHRITT = "Teilergebnis (fremder Ausfall)"


def ist_fremd(e):
    """Vorübergehender Ausfall eines fremden Dienstes (Teilergebnis bleibt, nächster Lauf macht weiter)."""
    if isinstance(e, (requests.Timeout, requests.ConnectionError, http.RobotsNichtErreichbar,
                      ki.Erschoepft, ki.GroqWeg, claude_cli.AboLimit)):
        return True
    if isinstance(e, DatenbankFehler):
        status = e.status
    elif isinstance(e, requests.HTTPError):
        status = getattr(e.response, "status_code", None)
    else:
        return False
    return status is not None and (status >= 500 or status == 429)


def _anhaengen(variable, text):
    pfad = os.environ.get(variable)
    if pfad:
        with open(pfad, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def abschliessen(lauf, ergebnis, mindest, fehler=None, fortschritt="", senden=telegram.sende):
    """Gibt den Exit-Code zurück: 1 nur bei Handlungsbedarf."""
    if fehler is not None:
        ausgang = TEILWEISE if ist_fremd(fehler) else HANDLUNGSBEDARF
    else:
        ausgang = HANDLUNGSBEDARF if ergebnis < mindest else VOLLSTAENDIG
    print(f"ERGEBNIS {lauf} {ausgang} {ergebnis}")
    _anhaengen("GITHUB_OUTPUT", f"ausgang={ausgang}")
    if ausgang == TEILWEISE:
        _anhaengen("GITHUB_STEP_SUMMARY",
                   f"⚠️ {lauf}: fremder Ausfall ({kurzfehler(fehler)}), {fortschritt}; nächster Lauf macht weiter.")
    elif ausgang == VOLLSTAENDIG:
        _anhaengen("GITHUB_STEP_SUMMARY", f"{lauf}: vollständig ({ergebnis})")
    if ausgang != HANDLUNGSBEDARF:
        return 0
    grund = kurzfehler(fehler) if fehler is not None else f"Mindestergebnis verfehlt ({ergebnis} < {mindest})"
    _anhaengen("GITHUB_STEP_SUMMARY", f"❌ {lauf}: Handlungsbedarf – {grund}")
    senden(f"{lauf}: Handlungsbedarf – {grund}")
    return 1
