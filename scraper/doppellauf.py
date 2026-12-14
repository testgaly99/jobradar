"""Doppellauf-Sperre: ein Lauf überspringt sich, wenn für denselben Soll-Zeitpunkt (Slot) schon ein früherer lief oder läuft."""
import argparse
import os
import sys
from datetime import timedelta

import requests

from .lauf import _anhaengen
from .waechter import _Api, _Lesefehler, _zeit, cron_zeitpunkte, slot

_AKTIV = ("queued", "in_progress", "waiting", "requested", "pending")


def _soll(cron, erstellt):
    alle = cron_zeitpunkte(cron, erstellt - timedelta(days=32), erstellt)
    if not alle:
        raise ValueError(f"kein Zeitpunkt in 32 Tagen: {cron}")
    return alle


def block(cron, erstellt):
    """(Anzahl, erster) der Sollzeitpunkte in (L - 24 h, L]; L = letzter Zeitpunkt <= erstellt (32 Tage zurück gesucht)."""
    alle = _soll(cron, erstellt)
    zeiten = [t for t in alle if t > alle[-1] - timedelta(hours=24)]
    return len(zeiten), zeiten[0]


def entscheide(cron, erstellt, laeufe, eigene_id):
    """(weiter, Text). Vercel feuert irgendwo in der Stunde; je Slot sperren nur frühere Läufe (kleinere ID), Zeitplan sperrt nie Zeitplan."""
    s = slot(cron, erstellt)
    zeitplan = next((x for x in laeufe if x.get("id") == eigene_id), {}).get("event") == "schedule"
    for x in laeufe:
        if (x["id"] < eigene_id
                and not (x.get("display_title") or "").startswith("Teillauf")
                and (x.get("conclusion") == "success" or x.get("status") in _AKTIV)
                # ein Zeitplan-Lauf vor der Slot-Zeit gehört zu einem früheren Soll; im Rückfall nie weniger Läufe als ohne Wecker
                and not (x.get("event") == "schedule" and (zeitplan or _zeit(x) < s))
                and slot(cron, _zeit(x)) == s):
            return False, f"übersprungen: Slot {s:%d.%m. %H:%M} UTC schon gelaufen (Lauf {x.get('id')})"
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
            # eigener Lauf vorn: entscheide liest daraus das Ereignis (schedule oder workflow_dispatch)
            laeufe = [eigen, *api.laeufe(a.repo, a.workflow, block(a.cron, erstellt)[1])]
            weiter, text = entscheide(a.cron, erstellt, laeufe, int(a.lauf))
        except (_Lesefehler, ValueError, KeyError, TypeError, AttributeError) as e:
            weiter, text = True, f"weiter: Sperre konnte nicht lesen: {e}"
    print(text)
    _anhaengen("GITHUB_OUTPUT", f"weiter={'true' if weiter else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
