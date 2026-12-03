"""Einmalige Probe der Titel-Vorprüfung (Plan 2026-12-03, Task 0): 2 Bündel à 100 echte Titel, nur lesen, nichts speichern.

Das Actions-Protokoll ist öffentlich: nur Stellen von Firmen aus data/companies.csv, nie private Datenbank-Firmen.
"""
import random
import time

import requests

from scraper import db, ki
from scraper.companies import lade_unternehmen
from scraper.fehler import kurzfehler


def auswahl(zeilen, oeffentlich, n=200, seed=3):
    """Feste Zufallsauswahl (wiederholbar) nur aus öffentlichen Firmen."""
    passend = [z for z in zeilen if z.get("unternehmen") in oeffentlich and z.get("titel")]
    return random.Random(seed).sample(passend, min(n, len(passend)))


def main(n=200, groesse=100):
    oeffentlich = {f["name"] for f in lade_unternehmen("data/companies.csv")}
    probe = auswahl(db.titel_kandidaten(), oeffentlich, n)
    print(f"{len(probe)} Titel öffentlicher Firmen ausgewählt")
    for nr, start in enumerate(range(0, len(probe), groesse), 1):
        teil, verbrauch = probe[start:start + groesse], []

        def post(url, **kw):
            r = requests.post(url, **kw)
            if r.status_code == 200:
                verbrauch.append(r.json().get("usage", {}))
            return r
        beginn = time.monotonic()
        try:
            werte = ki.titel_buendel([(z["titel"], z["unternehmen"]) for z in teil], post=post)
        except ki.Erschoepft:
            print("Groq-Tageslimit erreicht, Probe beendet.")
            return
        except (ki.Ungueltig, ki.GroqWeg) as e:
            print(f"Bündel {nr}: ungültig ({kurzfehler(e)})")
            continue
        print(f"\nBündel {nr}: {len(teil)} Titel, {time.monotonic() - beginn:.0f} s, Tokens {verbrauch[-1] if verbrauch else '?'}")
        print("Zählung:", {w: werte.count(w) for w in ("ja", "nein", "unklar")})
        for art, grenze in (("nein", None), ("ja", 15), ("unklar", 15)):
            treffer = [z for z, w in zip(teil, werte) if w == art][:grenze]
            print(f"-- {art} ({'alle' if grenze is None else 'erste ' + str(grenze)}):")
            for z in treffer:
                print(f"   {z['titel']} | {z['unternehmen']}")


if __name__ == "__main__":
    main()
