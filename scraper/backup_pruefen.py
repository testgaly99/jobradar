"""Backup-Selbstprüfung (E1a): zählt die Zeilen je COPY-Tabelle der neuen und der bisherigen Sicherung.
Läuft im privaten Repo; das Protokoll ist öffentlich lesbar, deshalb nur Tabellennamen und Zahlen."""
import argparse
import re
from pathlib import Path

from . import telegram
from .lauf import _anhaengen, abschliessen

PFLICHT = ("auth.users", "public.companies")  # ohne Zeilen ist der Dump kaputt
MIN_ALT = 10  # kleinere Tabellen schwanken zu stark für die Halbierungsregel
COPY = re.compile(r"COPY (\S+) \(.*\) FROM stdin;$")


def zaehle(dateien):
    """Zeilen je Tabelle; ein COPY-Block darf über Dateigrenzen laufen (split schneidet nur zwischen Zeilen)."""
    zahlen, tabelle = {}, None
    for datei in dateien:
        with open(datei, encoding="utf-8", errors="replace", newline="\n") as f:
            for zeile in f:
                zeile = zeile.rstrip("\n")
                if tabelle is None:
                    m = COPY.match(zeile)
                    if m:
                        tabelle = m[1]
                        zahlen.setdefault(tabelle, 0)
                elif zeile == "\\.":
                    tabelle = None
                else:
                    zahlen[tabelle] += 1
    return zahlen


def main(argv=None, senden=telegram.sende):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordner", default="backup")
    ordner = Path(ap.parse_args(argv).ordner)
    neu_datei = ordner / "jobradar.sql.neu"
    neu = zaehle([neu_datei]) if neu_datei.is_file() else {}
    alt = zaehle(sorted(ordner.glob("jobradar.sql.[0-9][0-9]")))
    if any(not neu.get(t) for t in PFLICHT):
        probleme, art = ["Dump fehlgeschlagen"], "dump"
    else:
        # nur Tabellen der neuen Sicherung: eine per Migration abgeschaffte Tabelle darf die Sicherung nicht dauerhaft stoppen
        probleme = [f"Einbruch {t} {alt[t]} → {n}" for t, n in sorted(neu.items())
                    if alt.get(t, 0) >= MIN_ALT and n * 2 < alt[t]]
        art = "einbruch"
    if probleme:  # der Workflow sichert bei „einbruch“ trotzdem (Git behält die alte Fassung), bei „dump“ nicht
        _anhaengen("GITHUB_OUTPUT", f"grund={art}")
    for t in sorted(neu):
        print(f"{t} {alt.get(t, '-')} -> {neu[t]}")
    grund = "; ".join(probleme)
    if probleme:
        print(grund)
    return abschliessen("backup", 0 if probleme else sum(neu.values()), 1,
                        senden=lambda _: senden(f"backup: Handlungsbedarf – {grund}"))


if __name__ == "__main__":
    raise SystemExit(main())
