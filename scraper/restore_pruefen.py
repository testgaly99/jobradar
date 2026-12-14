"""Wiederherstellungsprobe (E6): vergleicht die Zeilen je Tabelle der Sicherung mit der probehalber eingespielten Datenbank.
Läuft monatlich im privaten Repo; im Protokoll nur Tabellennamen, Schrittnamen und Zahlen."""
import argparse
from pathlib import Path

from . import telegram
from .backup_pruefen import PFLICHT, zaehle
from .lauf import abschliessen

ENDE = "-- PostgreSQL database dump complete"
DUMPS = 2  # backup.yml hängt zwei pg_dump-Ausgaben aneinander (auth, public)


def abfrage(soll):
    """SQL für „tabelle<TAB>zeilen“ je Tabelle; die Namen stammen aus den COPY-Zeilen unserer eigenen Sicherung."""
    return "\nUNION ALL\n".join(f"SELECT '{t}', count(*) FROM {t}" for t in sorted(soll)) + ";\n"


def lies_ist(datei):
    ist = {}
    for zeile in datei.read_text(encoding="utf-8").splitlines():
        t, _, n = zeile.partition("\t")
        if n.strip().isdigit():
            ist[t] = int(n)
    return ist


def _lies(pfad):
    p = Path(pfad) if pfad else None
    return p.read_text(encoding="utf-8").strip() if p and p.is_file() else ""


def main(argv=None, senden=telegram.sende):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordner", default="backup")
    ap.add_argument("--sql", action="store_true", help="nur die Zählabfrage ausgeben")
    ap.add_argument("--ist", help="Ausgabe der Zählabfrage; fehlt sie, ist das Einspielen gescheitert")
    ap.add_argument("--stand", help="Datei mit dem zuletzt begonnenen Schritt des Einspielens")
    a = ap.parse_args(argv)
    dateien = sorted(Path(a.ordner).glob("jobradar.sql.[0-9][0-9]"))
    soll = zaehle(dateien)
    if a.sql:
        print(abfrage(soll), end="")
        return 0
    ist = lies_ist(Path(a.ist)) if a.ist and Path(a.ist).is_file() else {}
    # Die Probe prüft die Sicherung selbst: eine abgeschnittene Sicherung spielt sich sonst „passend“ ein (psql endet still am Dateiende).
    if not dateien or [d.name[-2:] for d in dateien] != [f"{i:02d}" for i in range(len(dateien))]:
        probleme = ["Sicherung lückenhaft (Teildateien)"]
    elif any(not soll.get(t) for t in PFLICHT):
        probleme = ["Sicherung ohne " + ", ".join(t for t in PFLICHT if not soll.get(t))]
    elif sum(d.read_text(encoding="utf-8", errors="replace").count(ENDE) for d in dateien) != DUMPS:
        probleme = ["Sicherung unvollständig (Dump-Ende fehlt)"]
    elif not ist:
        stand = _lies(a.stand)
        probleme = ["Einspielen gescheitert" + (f" bei: {stand}" if stand else "")]
    else:
        probleme = [f"{t} {n} -> {ist.get(t, 'fehlt')}" for t, n in sorted(soll.items()) if ist.get(t) != n]
    konten = soll.get("auth.users") and all(ist.get(t) == n for t, n in soll.items() if t.startswith("auth."))
    print(f"Konten wiederherstellbar: {'ja' if konten else 'nein'}")
    for t in sorted(soll):
        print(f"{t} {soll[t]} -> {ist.get(t, '-')}")
    grund = "; ".join(probleme)
    if probleme:
        print(grund)
    return abschliessen("restore-probe", 0 if probleme else len(soll), 1,
                        senden=lambda _: senden(f"restore-probe: Handlungsbedarf – {grund}"))


if __name__ == "__main__":
    raise SystemExit(main())
