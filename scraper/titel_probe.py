"""Vergleichsprobe der Titel-Vorprüfung (Q574): dieselben Titel mit gpt-oss-120b und gpt-oss-20b, nur lesen, nichts speichern.

Das Actions-Protokoll ist öffentlich: nur Stellen von Firmen aus data/companies.csv, nie private Datenbank-Firmen.
Größe: 200 Titel in Bündeln à 50 (wie live) = 4 Bündel je Modell, 8 Anfragen. Ein Bündel kostet grob 2.000-3.000 Tokens
(Anleitung ~1.400 Zeichen, 50 Titel, Antwort mit Denk-Tokens), zusammen also ~20.000 Tokens, je Modell ~10.000: ein
Bruchteil der Gratis-Tageskontingente, die je Modell getrennt gelten. Die genauen Zahlen gibt der Lauf selbst aus.
"""
import random
import re
import time
from collections import Counter

import requests

from scraper import db, ki
from scraper.companies import lade_unternehmen
from scraper.fehler import kurzfehler

MODELLE = (ki.GROSS, ki.KLEIN)


def auswahl(zeilen, oeffentlich, n=200, seed=3, je_firma=10):
    """Feste Zufallsauswahl (wiederholbar) nur aus öffentlichen Firmen, höchstens je_firma Titel je Firma (Q594:
    Probe 47643864326 bestand nur aus Vonovia, weil die Warteschlange fast nur deren Titel hielt)."""
    passend = [z for z in zeilen if z.get("unternehmen") in oeffentlich and z.get("titel")]
    random.Random(seed).shuffle(passend)
    zahl, probe = Counter(), []
    for z in passend:
        if zahl[z["unternehmen"]] < je_firma:
            zahl[z["unternehmen"]] += 1
            probe.append(z)
    return probe[:n]


def _zahlen(kopf):
    """Nur Ratelimit-Header mit reiner Zahl (Limits/Rest); Zeiten und alles andere bleiben draußen."""
    return {k.lower(): int(v) for k, v in kopf.items() if re.fullmatch(r"x-ratelimit-(limit|remaining)-\w+", k.lower()) and str(v).isdigit()}


def vergleich(probe, groesse=50, post=requests.post):
    """Prüft jedes Bündel erst mit 120b, dann mit 20b. Ergebnis: paare [(zeile, urteil120b, urteil20b)], usage und
    limits je Modell, Zahl ungültiger Bündel, abbruch (Text oder None). Bei Tageslimit endet die Probe mit den bisherigen Paaren."""
    erg = {"paare": [], "usage": {m: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0} for m in MODELLE},
           "limits": {}, "ungueltig": 0, "abbruch": None}
    for start in range(0, len(probe), groesse):
        teil, urteile = probe[start:start + groesse], {}
        for modell in MODELLE:
            def mitschrift(url, _m=modell, **kw):
                r = post(url, **kw)
                if r.status_code == 200:
                    for k in erg["usage"][_m]:
                        erg["usage"][_m][k] += (r.json().get("usage") or {}).get(k, 0)
                    erg["limits"][_m] = _zahlen(r.headers)
                return r
            try:
                urteile[modell] = ki.titel_buendel([(z["titel"], z["unternehmen"]) for z in teil], modell=modell, post=mitschrift)
            except ki.Erschoepft as e:
                erg["abbruch"] = f"Tageslimit erreicht ({modell}, {kurzfehler(e)})"
                return erg
            except (ki.Ungueltig, ki.GroqWeg) as e:
                erg["ungueltig"] += 1
                print(f"Bündel ab Titel {start + 1}, {modell}: ungültig ({kurzfehler(e)})")
        if len(urteile) == len(MODELLE):
            erg["paare"] += list(zip(teil, urteile[ki.GROSS], urteile[ki.KLEIN]))
    return erg


def zusammenfassung(paare):
    gleich = sum(1 for _, g, k in paare if g == k)
    return {"uebereinstimmung": round(100 * gleich / len(paare), 1) if paare else None,
            "gefaehrlich": [z for z, g, k in paare if k == "nein" and g != "nein"],  # 20b würde ausblenden, 120b nicht
            "gegenfaelle": [z for z, g, k in paare if g == "nein" and k != "nein"]}


def main(n=200, groesse=50):
    oeffentlich = {f["name"] for f in lade_unternehmen("data/companies.csv")}
    probe = auswahl(db.titel_kandidaten(), oeffentlich, n)
    print(f"{len(probe)} Titel öffentlicher Firmen ausgewählt, Bündel à {groesse}, je Bündel erst 120b, dann 20b")
    beginn = time.monotonic()
    erg = vergleich(probe, groesse)
    print(f"Dauer {time.monotonic() - beginn:.0f} s, ungültige Bündel: {erg['ungueltig']}")
    if erg["abbruch"]:
        print("ABBRUCH:", erg["abbruch"])
    print("\n== Urteile je Titel (120b / 20b) ==")
    for z, g, k in erg["paare"]:
        print(f"{'  ' if g == k else '!='} {g:6} / {k:6} | {z['titel']} | {z['unternehmen']}")
    s = zusammenfassung(erg["paare"])
    print(f"\n== Zusammenfassung ({len(erg['paare'])} Titel verglichen) ==")
    print(f"Übereinstimmung: {s['uebereinstimmung']} %")
    print(f"GEFÄHRLICH (20b sagt nein, 120b nicht nein): {len(s['gefaehrlich'])}")
    for z in s["gefaehrlich"]:
        print(f"   {z['titel']} | {z['unternehmen']}")
    print(f"Gegenfälle (120b sagt nein, 20b nicht nein): {len(s['gegenfaelle'])}")
    for z in s["gegenfaelle"]:
        print(f"   {z['titel']} | {z['unternehmen']}")
    for m in MODELLE:
        print(f"{m}: Tokens {erg['usage'][m]}, Ratelimit {erg['limits'].get(m, '?')}")


if __name__ == "__main__":
    main()
