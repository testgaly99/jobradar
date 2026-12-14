"""Doppellauf-Sperre: ein Lauf überspringt sich, wenn für denselben Soll-Zeitpunkt (Slot) schon ein früherer lief oder läuft."""
import argparse
import os
import sys
from datetime import UTC, timedelta

import requests

from .lauf import _anhaengen
from .waechter import _Api, _Lesefehler, _zeit, cron_zeitpunkte, slot

_AKTIV = ("queued", "in_progress", "waiting", "requested", "pending")


def _soll(cron, erstellt):
    alle = cron_zeitpunkte(cron, erstellt - timedelta(days=32), erstellt)
    if not alle:
        raise ValueError(f"kein Zeitpunkt in 32 Tagen: {cron}")
    return alle


def _zeiten(cron, erstellt):
    """Sollzeitpunkte in (L - 24 h, L]; L = letzter Zeitpunkt <= erstellt (32 Tage zurück gesucht)."""
    alle = _soll(cron, erstellt)
    return [t for t in alle if t > alle[-1] - timedelta(hours=24)]


def block(cron, erstellt):
    """(Anzahl, erster) der Sollzeitpunkte des Blocks."""
    zeiten = _zeiten(cron, erstellt)
    return len(zeiten), zeiten[0]


def _stunde(t):
    return t.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def _bedient(cron, event, start, belegt):
    """(Soll, Slot): der Slot, den ein Lauf bedient, oder None, wenn alle belegt sind.

    In seiner Startstunde bedient ein Lauf genau den Slot dieser Stunde (Vercel feuert irgendwo in der Stunde;
    der Zeitplan nie vor der Minute). Sonst ist er verspätet oder ein Nachstart und nimmt den jüngsten noch
    freien Soll-Zeitpunkt seines 24-h-Blocks, damit bei Mehrfach-Slot-Crons kein Soll ohne Lauf bleibt (Q810).
    """
    soll = _soll(cron, start)[-1] if event == "schedule" else slot(cron, start)
    if _stunde(soll) == _stunde(start):
        return soll, None if soll in belegt else soll
    # shortcut: ein über 20 h verspäteter Lauf fällt in den nächsten Block (Wächter startet so lange nach); bei Bedarf Block aus dem run-name
    frei = [t for t in _zeiten(cron, start) if t not in belegt]
    return soll, frei[-1] if frei else None


def entscheide(cron, erstellt, laeufe, eigene_id):
    """(weiter, Text). Die Slots der früheren Läufe (kleinere ID, erfolgreich oder aktiv) werden mit derselben Regel nachgespielt."""
    belegt = {}
    for x in sorted((x for x in laeufe if x["id"] < eigene_id), key=lambda x: x["id"]):
        if ((x.get("display_title") or "").startswith("Teillauf")
                or not (x.get("conclusion") == "success" or x.get("status") in _AKTIV)):
            continue
        s = _bedient(cron, x.get("event"), _zeit(x), belegt)[1]
        if s is not None:
            belegt[s] = x["id"]
    # fehlt der eigene Lauf in der Liste, gilt er als Wecker/Handstart (feste Slot-Zuordnung = strengere Seite)
    eigen = next((x for x in laeufe if x.get("id") == eigene_id), {})
    soll, s = _bedient(cron, eigen.get("event"), erstellt, belegt)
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
