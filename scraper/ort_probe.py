"""P42-Probe: Titel und Ort offener Stellen mit fremdsprachigem Titel einer öffentlichen Firma; dazu trocken, welche Stellen
run.auslandsstellen als Auslandsstellen schließen würde (29.12.2026). Nur lesen, nichts speichern.
Mit „alle“ (Q1134): misst den Ortsbeleg in beide Richtungen, vor jeder Änderung am Ortsfilter zu starten.

Das Actions-Protokoll ist öffentlich: nur Firmen aus data/companies.csv, nie private Datenbank-Firmen.
"""
import os
import re
import sys
from collections import Counter

from scraper import db, run
from scraper.abschnitte import als_text
from scraper.companies import lade_unternehmen
from scraper.filter import _deutscher_text, deutsche_staedte
from scraper.ortsbeleg import mit_ort

# Buchstaben, die im Deutschen nicht vorkommen (u. a. Polnisch, Tschechisch, Ungarisch, Rumänisch, Kroatisch), und Kyrillisch
_FREMD = re.compile(r"[ąćęłńśźżčřšžůěőűăâîșşțţđА-Яа-яЁё]")


def fremd(zeilen):
    return [z for z in zeilen if _FREMD.search(z.get("titel") or "")]


def gegenprobe(zeilen, firmen, orte):
    """Stellen mit bekanntem deutschem Ort, Ortsfeld geleert: Findet der Beleg den Ort wieder, und wie oft hieße es zu Unrecht „Ausland“?"""
    e = {"geprueft": 0, "ort_gefunden": 0, "ort_abweichend": [], "falsch_ausland": []}
    for z in zeilen:
        text = z.get("text") or als_text(z.get("abschnitte"))
        s = mit_ort({**z, "ort": "", "ort_unbekannt": True, "text": text, "sprache": "de" if _deutscher_text(text) else "en"}, firmen[z["unternehmen"]], orte)
        e["geprueft"] += 1
        if s.get("ausland"):
            e["falsch_ausland"].append(z)
        elif s["ort"]:
            e["ort_gefunden"] += 1
            ort = s["ort"].removesuffix(", Deutschland")
            if ort != "Deutschland" and ort.lower() not in z["ort"].lower() and not set(deutsche_staedte(ort)) & set(deutsche_staedte(z["ort"])):
                e["ort_abweichend"].append((z, s["ort"]))
    return e


def bestand(zeilen, firmen):
    """Firma -> Art (run.bestandsurteil) -> [(Zeile, neuer Ort)]"""
    e = {}
    for z in zeilen:
        art, s = run.bestandsurteil(z, firmen[z["unternehmen"]])
        e.setdefault(z["unternehmen"], {}).setdefault(art, []).append((z, s["ort"]))
    return e


def _zahlen(g):
    return f"{g['geprueft']} geprüft, {g['ort_gefunden']} mit Ort, {len(g['ort_abweichend'])} falscher Ort, {len(g['falsch_ausland'])} zu Unrecht Ausland"


def _summe(b):
    n = Counter({art: sum(len(a.get(art, [])) for a in b.values()) for art in ("ausland", "ort", "")})
    return f"{n['ausland']} schließen, {n['ort']} Ort ergänzen, {n['']} unklar"


def alle(firmen):
    run._orte_laden()
    ohne = db.ohne_land()
    oeffentlich = [z for z in ohne if z["unternehmen"] in firmen]
    print(f"Ortsverzeichnis: {len(run.ORTE)} Orte; {len(ohne)} Stellen zu prüfen, davon {len(oeffentlich)} öffentlicher Firmen")
    # nach text_hash sortiert = quasi zufällig, aber bei jedem Start dieselben
    mit = [z for ab in (0, 1000) for z in db._req("GET", "jobs", params={
        "select": "id,unternehmen,titel,ort,url,remote,text,abschnitte", "status": "eq.offen", "land": "eq.Deutschland", "order": "text_hash,id", "limit": 1000, "offset": ab})]
    g = gegenprobe([z for z in mit if z["unternehmen"] in firmen], firmen, run.ORTE)
    print(f"\nGegenprobe: {_zahlen(g)}")
    for z in g["falsch_ausland"][:60]:
        print(f"   AUSLAND? {z['unternehmen']} | {z['titel'][:80]} | {z['ort'][:60]} | {z['url'][:110]}")
    for z, ort in g["ort_abweichend"][:60]:
        print(f"   ORT? {ort} statt {z['ort'][:60]} | {z['unternehmen']} | {z['titel'][:70]} | {z['url'][:110]}")
    b = bestand(oeffentlich, firmen)
    print(f"\nBestand: {_summe(b)}")
    privat = {f["name"]: f for f in db.db_firmen() if f["name"] not in firmen}
    p = gegenprobe([z for z in mit if z["unternehmen"] in privat], privat, run.ORTE)
    print(f"Private Firmen (nur Zahlen): Gegenprobe {_zahlen(p)}; Bestand {_summe(bestand([z for z in ohne if z['unternehmen'] in privat], privat))}")
    for firma, arten in sorted(b.items(), key=lambda x: -sum(map(len, x[1].values()))):
        print(f"{firma}: " + ", ".join(f"{art or 'unklar'} {len(teil)}" for art, teil in sorted(arten.items(), reverse=True)))
        for art, teil in arten.items():
            for z, ort in teil[:3]:
                print(f"   {art or 'unklar'}: {z['titel'][:80]} | {(z.get('ort') or '(leer)')[:40]} → {ort[:40] or '(leer)'} | {(z.get('url') or '')[:110]}")
    print("\nHäufigste ergänzte Orte:", Counter(ort for a in b.values() for _, ort in a.get("ort", [])).most_common(100))


def main(firma="Schwarz-Gruppe"):
    if firma == "alle":
        return alle({f["name"]: f for f in lade_unternehmen("data/companies.csv")})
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
    print("Adressen beginnen mit:", Counter(z["id"][len(firma) + 1:].split("-")[0] for z, _, _ in geprueft).most_common(8))
    for name, art in (("würde schließen", "ausland"), ("würde Ort ergänzen", "ort"), ("würde behalten", "")):
        teil = [s for _, a, s in geprueft if a == art]
        print(f"{name}: {len(teil)}; Orte:", Counter(s["ort"] or "(leer)" for s in teil).most_common(40))
        for s in teil[:15]:
            print(f"   {s['titel']} | {s['ort']}")


if __name__ == "__main__":
    main(os.environ.get("FIRMA") or "Schwarz-Gruppe")
