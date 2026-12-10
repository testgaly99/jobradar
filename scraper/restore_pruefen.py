"""Wiederherstellungsprobe (E6): vergleicht die Zeilen je Tabelle der Sicherung mit der probehalber eingespielten Datenbank.
Läuft monatlich im privaten Repo; im Protokoll nur Tabellennamen und Zahlen."""
import argparse
from pathlib import Path

from . import telegram
from .backup_pruefen import zaehle
from .lauf import abschliessen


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


def main(argv=None, senden=telegram.sende):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordner", default="backup")
    ap.add_argument("--sql", action="store_true", help="nur die Zählabfrage ausgeben")
    ap.add_argument("--ist", help="Ausgabe der Zählabfrage; fehlt sie, ist das Einspielen gescheitert")
    a = ap.parse_args(argv)
    soll = zaehle(sorted(Path(a.ordner).glob("jobradar.sql.[0-9][0-9]")))
    if a.sql:
        print(abfrage(soll), end="")
        return 0
    ist_datei = Path(a.ist) if a.ist else None
    ist = lies_ist(ist_datei) if ist_datei and ist_datei.is_file() else {}
    if not soll.get("auth.users"):
        probleme = ["Sicherung ohne Konten"]
    elif not ist:
        probleme = ["Einspielen gescheitert"]
    else:
        probleme = [f"{t} {n} -> {ist.get(t, 'fehlt')}" for t, n in sorted(soll.items()) if ist.get(t) != n]
    konten = bool(ist) and all(ist.get(t) == n for t, n in soll.items() if t.startswith("auth."))
    print(f"Konten wiederherstellbar: {'ja' if konten and soll.get('auth.users') else 'nein'}")
    for t in sorted(soll):
        print(f"{t} {soll[t]} -> {ist.get(t, '-')}")
    grund = "; ".join(probleme)
    return abschliessen("restore-probe", 0 if probleme else len(soll), 1,
                        senden=lambda _: senden(f"restore-probe: Handlungsbedarf – {grund}"))


if __name__ == "__main__":
    raise SystemExit(main())
