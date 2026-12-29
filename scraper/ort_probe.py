"""P42-Probe: Titel und Ort offener Stellen mit fremdsprachigem Titel einer öffentlichen Firma; dazu trocken, welche Stellen
run.auslandsstellen als Auslandsstellen schließen würde (29.12.2026). Nur lesen, nichts speichern.

Das Actions-Protokoll ist öffentlich: nur Firmen aus data/companies.csv, nie private Datenbank-Firmen.
"""
import os
import re
import sys
from collections import Counter

from scraper import db, run
from scraper.companies import lade_unternehmen

# Buchstaben, die im Deutschen nicht vorkommen (u. a. Polnisch, Tschechisch, Ungarisch, Rumänisch, Kroatisch), und Kyrillisch
_FREMD = re.compile(r"[ąćęłńśźżčřšžůěőűăâîșşțţđА-Яа-яЁё]")


def fremd(zeilen):
    return [z for z in zeilen if _FREMD.search(z.get("titel") or "")]


def main(firma="Schwarz-Gruppe"):
    firmen = [f for f in lade_unternehmen("data/companies.csv") if f["name"] == firma]
    if not firmen:
        sys.exit("Nur Firmen aus data/companies.csv (das Protokoll ist öffentlich).")
    zeilen = db._alle_zeilen("jobs", {"select": "titel,ort,remote,sichtbar,studium", "unternehmen": f"eq.{firma}",
                                      "status": "eq.offen", "order": "id"})
    treffer = fremd(zeilen)
    print(f"{firma}: {len(zeilen)} offene Stellen, davon {len(treffer)} mit fremdsprachigem Titel")
    print("Orte:", Counter(z.get("ort") or "(leer)" for z in treffer).most_common(30))
    for z in treffer[:40]:
        print(f"   {z['titel']} | {z.get('ort')} | remote={z.get('remote')} sichtbar={z.get('sichtbar')} studium={z.get('studium')}")
    run._orte_laden()
    geprueft = list(run.auslandsstellen(firmen))
    print(f"\nOhne erkanntes Land: {len(geprueft)}; Ortsverzeichnis: {len(run.ORTE)} Orte")
    print("Adressen beginnen mit:", Counter(z["id"][len(firma) + 1:].split("-")[0] for z, _ in geprueft).most_common(8))
    for name, art in (("würde schließen", True), ("würde behalten", False)):
        teil = [z for z, ausland in geprueft if ausland is art]
        print(f"{name}: {len(teil)}; Orte:", Counter(z.get("ort") or "(leer)" for z in teil).most_common(40))
        for z in teil[:15]:
            print(f"   {z['titel']} | {z.get('ort')}")


if __name__ == "__main__":
    main(os.environ.get("FIRMA") or "Schwarz-Gruppe")
