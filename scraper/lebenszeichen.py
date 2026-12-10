"""Lebenszeichen (E1d): prüft aus dem privaten Backup heraus, ob der private Wächter in den letzten 26 h lief.
Ein Lauf beliebigen Ausgangs zählt; ob er grün war, meldet der Wächter selbst."""
import argparse
from datetime import UTC, datetime

import requests

from . import telegram
from .waechter import PARTNER_FENSTER, _Api, _Lesefehler


def main(argv=None, get=requests.get, senden=telegram.sende, jetzt=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    a = ap.parse_args(argv)
    jetzt = jetzt or datetime.now(UTC)
    try:
        laeufe = _Api(get, None).laeufe(a.repo, "waechter.yml", jetzt - PARTNER_FENSTER)
    except _Lesefehler as e:
        print(f"Lebenszeichen: Läufe nicht lesbar ({e})")
        if "HTTP 401" in str(e) or "HTTP 403" in str(e):
            senden(f"Lebenszeichen ({a.repo}): Zugang abgelehnt, Schlüssel prüfen ({e})")
        return 1
    if not laeufe:
        print("Lebenszeichen: kein Wächterlauf in 26 h")
        senden("Privater Wächter ohne Lauf seit 26 h")
        return 1
    print("Lebenszeichen: Wächter lief")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
