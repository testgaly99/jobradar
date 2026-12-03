"""P42-Probe: Titel und Ort offener Stellen mit fremdsprachigem Titel einer öffentlichen Firma. Nur lesen, nichts speichern.

Das Actions-Protokoll ist öffentlich: nur Firmen aus data/companies.csv, nie private Datenbank-Firmen.
"""
import re
import sys
from collections import Counter

from scraper import db
from scraper.companies import lade_unternehmen

# Buchstaben, die im Deutschen nicht vorkommen (u. a. Polnisch, Tschechisch, Ungarisch, Rumänisch, Kroatisch), und Kyrillisch
_FREMD = re.compile(r"[ąćęłńśźżčřšžůěőűăâîșşțţđА-Яа-яЁё]")


def fremd(zeilen):
    return [z for z in zeilen if _FREMD.search(z.get("titel") or "")]


def main(firma="Schwarz-Gruppe"):
    if firma not in {f["name"] for f in lade_unternehmen("data/companies.csv")}:
        sys.exit("Nur Firmen aus data/companies.csv (das Protokoll ist öffentlich).")
    zeilen = db._alle_zeilen("jobs", {"select": "titel,ort,remote,sichtbar,studium", "unternehmen": f"eq.{firma}",
                                      "status": "eq.offen", "order": "id"})
    treffer = fremd(zeilen)
    print(f"{firma}: {len(zeilen)} offene Stellen, davon {len(treffer)} mit fremdsprachigem Titel")
    print("Orte:", Counter(z.get("ort") or "(leer)" for z in treffer).most_common(30))
    for z in treffer[:40]:
        print(f"   {z['titel']} | {z.get('ort')} | remote={z.get('remote')} sichtbar={z.get('sichtbar')} studium={z.get('studium')}")


if __name__ == "__main__":
    main()
