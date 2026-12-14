"""Doppellauf-Sperre: ein Lauf überspringt sich, wenn für seinen Soll-Zeitpunkt (Slot) schon ein früherer lief oder läuft."""
import argparse
import os
import sys
from datetime import UTC, timedelta

import requests

from .lauf import _anhaengen
from .waechter import _Api, _Lesefehler, _zeit, cron_zeitpunkte, slot

_AKTIV = ("queued", "in_progress", "waiting", "requested", "pending")
RUECKBLICK = timedelta(hours=20)  # ältere Soll-Zeitpunkte gehören zur vorigen Nacht; bis dahin hat der Wächter nachgestartet


def _stunde(t):
    return t.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def _bedient(cron, event, start, belegt):
    """(Soll, Slot): der Slot, den ein Lauf bedient; Slot None = schon belegt, beides None = kein Soll im Rückblick.

    Wecker und Handstart in einer Soll-Stunde bedienen genau deren Slot (Vercel feuert irgendwo in der Stunde).
    Alle anderen (Zeitplan feuert nie vor der Minute, aber oft Stunden später; Nachstart) nehmen den jüngsten noch
    freien Soll-Zeitpunkt der letzten 20 h, damit bei Mehrfach-Slot-Crons kein Soll ohne Lauf bleibt (Q810).
    """
    if event != "schedule":
        s = slot(cron, start)
        if _stunde(s) == _stunde(start):
            return s, None if s in belegt else s
    kandidaten = cron_zeitpunkte(cron, start - RUECKBLICK, start)
    frei = [t for t in kandidaten if t not in belegt]
    if frei:
        return frei[-1], frei[-1]
    return (kandidaten[-1], None) if kandidaten else (None, None)


def entscheide(cron, erstellt, laeufe, eigene_id):
    """(weiter, Text). Die Slots der früheren Läufe (kleinere ID, erfolgreich oder aktiv) werden mit derselben Regel nachgespielt."""
    belegt = {}
    # shortcut: ein übersprungener Lauf ist auch „success“ und zählt im Nachspielen wie sein Vorgänger; schlägt der
    # später fehl, gilt der Slot trotzdem als bedient (Wächter-Nachstart fängt das) – bei Bedarf Jobs-API abfragen
    for x in sorted((x for x in laeufe if x["id"] < eigene_id), key=lambda x: x["id"]):
        titel = x.get("display_title") or ""
        if (titel.startswith("Teillauf")
                or ("* *" in titel and cron not in titel)  # nennt der Titel einen anderen Fahrplan, ist es ein Jahreszeit-Zwilling (CV-Abgleich)
                or not (x.get("conclusion") == "success" or x.get("status") in _AKTIV)):
            continue
        s = _bedient(cron, x.get("event"), _zeit(x), belegt)[1]
        if s is not None:
            belegt[s] = x["id"]
    # fehlt der eigene Lauf in der Liste, gilt er als Wecker/Handstart (feste Slot-Zuordnung = strengere Seite)
    eigen = next((x for x in laeufe if x.get("id") == eigene_id), {})
    soll, s = _bedient(cron, eigen.get("event"), erstellt, belegt)
    if soll is None:
        return True, "weiter: kein Soll-Zeitpunkt in den letzten 20 h"
    if s is None:
        return False, f"übersprungen: Slot {soll:%d.%m. %H:%M} UTC schon gelaufen (Lauf {belegt[soll]})"
    return True, f"weiter: Slot {s:%d.%m. %H:%M} UTC frei"


def main(argv=None, get=requests.get):
    p = argparse.ArgumentParser()
    p.add_argument("--repo", required=True)
    p.add_argument("--workflow", required=True)
    p.add_argument("--lauf", required=True)
    p.add_argument("--cron", default="")
    a = p.parse_args(argv)
    if not a.cron:
        weiter, text = True, "weiter: kein Zeitplan (Handstart)"
    else:
        try:
            api = _Api(get, None)
            eigen = api.json(f"/repos/{a.repo}/actions/runs/{a.lauf}")
            erstellt = _zeit(eigen)
            # eigener Lauf vorn: entscheide liest daraus das Ereignis (schedule oder workflow_dispatch);
            # ab Stundenbeginn, weil ein Wecker schon vor der Cron-Minute seines Slots feuern kann
            laeufe = [eigen, *api.laeufe(a.repo, a.workflow, _stunde(erstellt - RUECKBLICK))]
            weiter, text = entscheide(a.cron, erstellt, laeufe, int(a.lauf))
        except (_Lesefehler, ValueError, KeyError, TypeError, AttributeError) as e:
            weiter, text = True, f"weiter: Sperre konnte nicht lesen: {e}"
    print(text)
    _anhaengen("GITHUB_OUTPUT", f"weiter={'true' if weiter else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
