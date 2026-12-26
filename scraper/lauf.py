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


_NETZ = {"Timeout", "ConnectTimeout", "ReadTimeout", "ConnectionError", "SSLError", "ProxyError", "ChunkedEncodingError",
         "Gesamtgrenze"}


def _status(e):
    if isinstance(e, (DatenbankFehler, ki.GroqWeg)):
        return e.status
    if isinstance(e, requests.HTTPError):
        return getattr(e.response, "status_code", None)
    return None


def ist_zugang(e):
    """HTTP 401/403: der Schlüssel ist abgelaufen oder gesperrt; das ist immer Handlungsbedarf."""
    return _status(e) in (401, 403)


def ist_fremd(e):
    """Vorübergehender Ausfall eines fremden Dienstes (Teilergebnis bleibt, nächster Lauf macht weiter)."""
    if isinstance(e, ki.GroqWeg) and e.status is None:  # Netzfehler; mit Status gilt die allgemeine Regel (4xx = unser Fehler, z. B. model_decommissioned)
        return True
    if isinstance(e, (requests.Timeout, requests.ConnectionError, http.RobotsNichtErreichbar,
                      ki.Erschoepft, claude_cli.AboLimit)):
        return True
    if isinstance(e, DatenbankFehler) and e.ursache in _NETZ:  # db._req meldet Netzfehler ohne Status
        return True
    status = _status(e)
    return status is not None and (status >= 500 or status == 429)


def _anhaengen(variable, text):
    pfad = os.environ.get(variable)
    if pfad:
        with open(pfad, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def abschliessen(lauf, ergebnis, mindest, fehler=None, fortschritt="", senden=telegram.sende, teilweise=""):
    """Gibt den Exit-Code zurück: 1 nur bei Handlungsbedarf. `teilweise` = Grund für ein Teilergebnis ohne Ausnahme
    (Text für die Notiz). Rangfolge: eigener Fehler, verfehltes Mindestergebnis, dann teilweise, sonst vollständig.
    Ein fremder `fehler` gilt wie bisher immer als teilweise; wer das Mindestergebnis davor prüfen will, übergibt ihn als `teilweise`."""
    if fehler is not None:
        ausgang = TEILWEISE if ist_fremd(fehler) else HANDLUNGSBEDARF
    elif ergebnis < mindest:
        ausgang = HANDLUNGSBEDARF
    else:
        ausgang = TEILWEISE if teilweise else VOLLSTAENDIG
    print(f"ERGEBNIS {lauf} {ausgang} {ergebnis}")
    _anhaengen("GITHUB_OUTPUT", f"ausgang={ausgang}")
    if ausgang == TEILWEISE:
        _anhaengen("GITHUB_STEP_SUMMARY",
                   f"⚠️ {lauf}: fremder Ausfall ({kurzfehler(fehler)}), {fortschritt}; nächster Lauf macht weiter." if fehler is not None
                   else f"⚠️ {lauf}: teilweise ({teilweise}); nächster Lauf macht weiter.")
    elif ausgang == VOLLSTAENDIG:
        _anhaengen("GITHUB_STEP_SUMMARY", f"{lauf}: vollständig ({ergebnis})")
    if ausgang != HANDLUNGSBEDARF:
        return 0
    grund = kurzfehler(fehler) if fehler is not None else f"Mindestergebnis verfehlt ({ergebnis} < {mindest})" + (f"; {teilweise}" if teilweise else "")
    _anhaengen("GITHUB_STEP_SUMMARY", f"❌ {lauf}: Handlungsbedarf – {grund}")
    senden(f"{lauf}: Handlungsbedarf – {grund}")
    return 1
