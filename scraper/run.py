"""Gesamtlauf: alle aktiven Unternehmen abrufen, filtern, in Supabase abgleichen, Bericht schreiben."""
import os
import sys
import tempfile
import json
import time
import contextlib
import faulthandler
import io
import signal
import threading
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from scraper.abschnitte import als_text
from scraper.anforderungen import pruefsumme, zerlege
from scraper.ats import ADAPTER
from scraper import db, entfernung, filterwerte, http, ki, nachruesten, telegram
from scraper.companies import KORREKTUR_NUR, lade_unternehmen, wende_korrekturen_an
from scraper.ortsbeleg import _PLATZHALTER, mit_ort, orte_aus
from scraper.quellen import wikidata
from scraper.logo import hole_logo
from scraper.steckbrief import deutsch_nachtragen, steckbrief
from scraper.sprachniveau import rang
from scraper.filter import deutsche_staedte, erfahrungslevel, land, relevant_fuer_firma, stellenart
from scraper.stellenseite import HILFSSCHLUESSEL
from scraper.fehler import kurzfehler
from scraper.lauf import _anhaengen, abschliessen, ist_fremd, ist_zugang


def _neuer_stand():
    return {"fremd": [], "eigene": [], "ergebnis": 0, "verschoben": 0, "frist": []}


# Was der Lauf für sein Ergebnis (main → lauf.abschliessen) merkt; lauf() setzt es zurück.
LAUFSTAND = _neuer_stand()


def _fange(phase, e):
    """Eine Phase fängt eine Ausnahme ab, damit der Lauf weitergeht: fremder Ausfall = Teilergebnis,
    alles andere ist unser Fehler und lässt den Lauf am Ende rot enden (nie verschlucken)."""
    if ist_fremd(e):
        LAUFSTAND["fremd"].append(f"{phase}: {kurzfehler(e)}")
    else:
        LAUFSTAND["eigene"].append(e)


def _ki_ausfaelle(phase):
    """Vorzeitig beendete KI-Schritte (Kontingent leer, Anbieter weg, Zugang) hat das Modul nur vermerkt."""
    for e in ki.AUSFAELLE:
        _fange(phase, e)
    ki.AUSFAELLE.clear()


class LaufUeberzug(Exception):
    """Der Lauf hing bis zur Notbremse."""


def _notbremse_an():
    """Letzte Schicht gegen Hänger: Aufrufliste aller Threads (nur Datei, Zeile, Funktion; das Protokoll ist öffentlich),
    dann eine Ausnahme im Hauptthread. Ohne setitimer (Windows) wirkungslos."""
    if not hasattr(signal, "setitimer"):
        return
    def alarm(*_):
        e = LaufUeberzug("Lauf hing bis zur Notbremse")
        LAUFSTAND["eigene"].append(e)  # vor dem Werfen: rot, auch wenn eine Phase die Ausnahme abfängt
        raise e
    signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, NOTBREMSE_MIN * 60, NOTBREMSE_WIEDERHOLUNG_S)
    faulthandler.dump_traceback_later(NOTBREMSE_MIN * 60 - ABZUG_VORHER_S, file=sys.__stderr__)


def _notbremse_aus():
    if hasattr(signal, "setitimer"):
        signal.setitimer(signal.ITIMER_REAL, 0)
        faulthandler.cancel_dump_traceback_later()


def _schreibe_text(pfad, text):
    # Temp-Datei + os.replace : nie eine halbe Datei.
    fd, tmp = tempfile.mkstemp(dir=Path(pfad).parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, pfad)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# Q448/P43: Firmenabruf höchstens so lange, danach Rest auf den nächsten Lauf (nichts geschlossen), damit KI-Schritt
# (2 × 60 Min.) und Bericht im 330-Min.-Limit des Workflows bleiben (180 + 120 + Rest).
# shortcut: 180 statt 75 Min. nur zum Aufholen (Q499, 04.12.), bis verworfene Sitemap-Seiten gemerkt werden; dann zurück.
FIRMEN_BUDGET_S = 180 * 60
LAUF_BUDGET_MIN = 300  # einzige Zeitzahl des Gesamtlaufs; Schritt-Limit im Workflow 315, Job-Limit 330
NOTBREMSE_MIN = LAUF_BUDGET_MIN + 2  # P181: hängt der Lauf, bricht er sich selbst ab, vor dem Schritt-Limit 315
NOTBREMSE_WIEDERHOLUNG_S = 120  # falls danach die nächste Phase hängt
ABZUG_VORHER_S = 60  # so lange vor der Notbremse kommt die Aufrufliste ins Protokoll
RESERVE_MIN = 10  # am Ende für Bericht + Speichern
NACH_KI_MIN = 30  # so viel früher endet die KI: Filterwerte, Nachrüsten, Original-Suche und Platzwart fielen am 29.12.2026 sonst aus
NOTIZ_AB = 0.8  # Laufzeit ab 80 % des Budgets: Notiz in der Job-Zusammenfassung (Spec 6.4)
PARALLEL = 4  # F4a: Firmen gleichzeitig; Höflichkeit bleibt je Domain (http._sperren). shortcut: Logzeilen der Firmen mischen sich, bei Bedarf Firmenname je Zeile
# Bis dahin galt „Ort nicht lesbar“ als „Ausland“ und sperrte die Seite 90 Tage: Firmen ohne eine einzige offene Stelle
# vergessen ältere Sperren einmal, ebenso Firmen mit französischer Fassung („Allemagne“ galt als Ausland). Beim Merge auf den Folgetag stellen; Zeile und Aufruf ab April 2027 löschen.
ORT_FEHLT_BIS = "2026-12-28"
AUSLAND_BREMSE = 500  # mehr Auslandsstellen auf einmal im Bestand: eher ein Fehler im Ortsfilter, dann schließt der Lauf keine einzige
OHNE_ORTSBELEG = ("ort unbekannt, deutsch", "ort nicht zugeordnet, deutsch")  # Gründe aus filter.relevant_fuer_firma: behalten ohne belegten Ort
MAX_KUERZEN_AUFRUFE = 5  # Platzwart: so viele Kürz-Aufrufe je Lauf (je höchstens 2000 Zeilen)
ALARM_KM = 100  # Telegram, wenn die Kürzgrenze (kleinste Entfernung einer gekürzten Stelle) darunter fällt
ALARM_PHYSISCH = 470_000_000  # = Wächter-Grenze GRENZE_DB_BYTES; Kürzen senkt „belegt“, die Dateigröße erst nach vacuum full
ALARM_BELEGT = 450_000_000
_MELDUNGEN = {"kein Objekt", "doppelte ID", "isListed ungültig", "Status ungültig", "vertagt", "unvollstaendig"}  # feste Adapter-Gründe


# Trotz dieser Gründe ist die Adressliste vollständig, Verschwundenes darf schließen: „vertagt“ = nur neue Seiten auf morgen
# verschoben, „doppelte ID“ = die Stelle steht ja in der Liste (Randstad: sonst 18 Tage lang nichts geschlossen).
_LISTE_VOLLSTAENDIG = {"vertagt", "doppelte ID"}
VERSTUMMT_TAGE = 14  # Q1087


def _grund(s, bekannte, gesehen):
    """Kurzer, fester Grund, warum eine einzelne Stelle übersprungen wird (nie Rohdaten); None = gültig."""
    if not isinstance(s, dict):
        return "kein Objekt"
    if "uebersprungen" in s:  # Adapter meldet eine kaputte Einzelstelle
        m = s["uebersprungen"]
        return m if isinstance(m, str) and m in _MELDUNGEN else "ungültige Meldung"  # nie Rohwerte in den Bericht
    ext_id = s.get("ext_id")
    if not isinstance(ext_id, str) or not ext_id.strip():
        return "ungültige ID"
    if ext_id in gesehen:
        return "doppelte ID"
    unveraendert = s.get("unveraendert", False)
    if not isinstance(unveraendert, bool):
        return "ungültige Markierung"
    if unveraendert:
        return None if ext_id in bekannte else "unbekannte ID"
    for feld, grund in (("titel", "ohne Titel"), ("url", "ohne URL")):
        if not isinstance(s.get(feld), str) or not s[feld].strip():
            return grund
    return None


def _pruefe_stellen(stellen, bekannte):
    """Kaputte Gesamtantwort kippt die Firma; kaputte Einzelstellen werden übersprungen. [] bleibt gültig."""
    if not isinstance(stellen, list):
        raise ValueError("Abrufantwort ist keine Liste")
    gueltig, uebersprungen, gesehen = [], Counter(), set()
    for s in stellen:
        grund = _grund(s, bekannte, gesehen)
        if grund:
            uebersprungen[grund] += 1
        else:
            gesehen.add(s["ext_id"])
            gueltig.append(s)
    return gueltig, uebersprungen


def _firma(f, heute):
    """Gibt die Berichtszeile fuer ein Unternehmen zurueck; bei Fehler wird nichts geschrieben."""
    name = f["name"]
    zeile = {"name": name, "gefunden": 0, "gefiltert": 0, "neu": 0,
             "geschlossen": 0, "fehler": "", "gruende": {}, "uebersprungen": {}, "verworfen": 0}
    schritt = "Adapterwahl"
    try:
        adapter = ADAPTER.get(f["ats_typ"])
        if adapter is None:
            raise LookupError(f"kein Adapter für {f['ats_typ']}")
        schritt = "Bestand"
        bekannte = frozenset(i[len(name) + 1:] for i in db.lade_offene(name))
        schritt = "Abruf"
        verworfen = frozenset()
        seiten = f["ats_typ"] in ("sitemap", "liste")  # nur diese Adapter laden Einzelseiten und bekommen die Menge
        if db.verworfene_da():
            try:
                if seiten and (not bekannte or "/fr/" in f["ats_id"]) and heute >= ORT_FEHLT_BIS:
                    db.bereinige_verworfene(ORT_FEHLT_BIS, name)
                verworfen = db.lade_verworfene(name, heute)
            except Exception as e:  # nur ein Zeitgewinn: dann heute alle Seiten laden
                print(f"Hinweis: verworfene nicht geladen: {kurzfehler(e)}")
                _fange("verworfene", e)
        with http.zielschutz(nachruesten.pruefe_ziel, gepinnt=True):
            stellen = adapter(f["ats_id"], bekannte=bekannte, verworfen=verworfen) if seiten else adapter(f["ats_id"], bekannte=bekannte)
        schritt = "Antwortprüfung"
        # Marker verworfener Seiten sind keine Stellen: vor der Prüfung heraus, damit sie nicht als „übersprungen“ zählen
        ist_marker = lambda s: isinstance(s, dict) and s.get("verworfen") is True and isinstance(s.get("ext_id"), str)
        marker = [s["ext_id"] for s in stellen if ist_marker(s)] if isinstance(stellen, list) else []
        if marker:
            stellen = [s for s in stellen if not ist_marker(s)]
        # bereits verworfene zählen weiter als gefunden und gefiltert (wie am Tag, als sie geladen wurden), werden aber
        # nicht neu gemerkt: sonst liefe die Frist nie ab
        bereits = sum(i in verworfen for i in marker)
        neu_verworfen = [i for i in marker if i not in verworfen]
        if not seiten and verworfen and isinstance(stellen, list):  # API-Adapter liefern verworfene Stellen jede Nacht wieder
            rest = [s for s in stellen if not (isinstance(s, dict) and s.get("ext_id") in verworfen)]
            bereits += len(stellen) - len(rest)
            stellen = rest
        gueltig, uebersprungen = _pruefe_stellen(stellen, bekannte)
        # alles kaputt: eher Formatwechsel beim ATS als Einzelfehler; „vertagt“/„unvollstaendig“ (Tagesgrenze, 429,
        # Liste nicht ganz gelesen) sind keiner
        if stellen and not gueltig and set(uebersprungen) - {"vertagt", "unvollstaendig"}:
            zeile.update(gefunden=len(stellen), uebersprungen=dict(uebersprungen),
                         fehler=f"{schritt}: alle {len(stellen)} Stellen übersprungen (Format geändert?)")
            return zeile
        unveraendert = [s["ext_id"] for s in gueltig if s.get("unveraendert")]
        voll = [s for s in gueltig if not s.get("unveraendert")]
        behalten, ausland_orte, gruende = [], {}, Counter({"bereits verworfen": bereits} if bereits else {})
        schritt = "Filterung"
        for s in voll:
            s = mit_ort(s, f, ORTE)
            ok, grund = relevant_fuer_firma(s, f, ORTE)
            if ok:
                try:
                    sbr = steckbrief(s.get("abschnitte"), s["text"])
                except Exception as e:  # eine Anzeige darf nie die ganze Firma kippen
                    print(f"Hinweis: Steckbrief fehlgeschlagen: {kurzfehler(e)}")
                    sbr = None
                s_ohne = {k: v for k, v in s.items() if k not in HILFSSCHLUESSEL}
                behalten.append({**s_ohne, "erfahrungslevel": erfahrungslevel(s["titel"], (sbr or {}).get("erfahrung_jahre")),
                                 "staedte": deutsche_staedte(s["ort"]), "land": land(s["ort"]),
                                 "steckbrief": sbr})
                if grund:
                    gruende[grund] += 1  # nur Statistik (z. B. „ort unbekannt, deutsch“), keine Verwerfung
            else:
                gruende[grund] += 1
                neu_verworfen.append(s["ext_id"])
                if grund == "Ausland":
                    ausland_orte.setdefault((s["ort"] or "(leer)")[:60])
        schritt = "Abgleich"
        # Eine übersprungene Stelle könnte eine bestehende sein: dann nichts schließen.
        neu, geschlossen = db.schreibe(name, behalten, heute, unveraendert,
                                       schliessen=not (set(uebersprungen) - _LISTE_VOLLSTAENDIG))
        if ausland_orte:  # Beispiele zum Nachsehen: überall „(leer)“ hieße, der Ort wird nicht gelesen
            zeile["ausland_orte"] = list(ausland_orte)[:3]
        zeile.update(gefunden=len(stellen) + bereits, gefiltert=len(voll) - len(behalten) + bereits,
                     gruende=dict(gruende), uebersprungen=dict(uebersprungen), neu=neu, geschlossen=geschlossen)
        if seiten and db.verworfene_da():
            try:
                zeile["verworfen"] = db.merke_verworfene(name, neu_verworfen, heute)
            except Exception as e:  # nur ein Zeitgewinn für morgen, kein Firmenfehler
                print(f"Hinweis: verworfene nicht gemerkt: {kurzfehler(e)}")
    except Exception as e:
        zeile["fehler"] = f"{schritt}: {kurzfehler(e)}"[:200]
    return zeile


ORTE = {}  # Ortsverzeichnis des Laufs (Ortsname -> Koordinate); leer = nur Städteliste


def _orte_laden():
    ORTE.clear()
    try:
        if db.rollieren_da():
            ORTE.update(orte_aus(db.ortsverzeichnis()))
    except Exception as e:  # nur ein Zusatzbeleg: der Filter arbeitet auch ohne
        print(f"Hinweis: Ortsverzeichnis nicht geladen: {kurzfehler(e)}")
        _fange("ortsverzeichnis", e)


def bestandsurteil(z, firma):
    """(art, Stelle) einer gespeicherten Stelle nach heutigem Filter: „ausland“, „ort“ (deutscher Ort neu belegt) oder „“ (nichts zu tun)."""
    s = {"titel": z["titel"], "ort": z.get("ort") or "", "ort_unbekannt": not z.get("ort") or bool(_PLATZHALTER.search(z["ort"])), "sprache": "de", "remote": bool(z.get("remote")),
         "url": z.get("url"), "abschnitte": z.get("abschnitte"), "text": z.get("text") or als_text(z.get("abschnitte"))}
    s = mit_ort(s, firma, ORTE)
    if relevant_fuer_firma(s, firma, ORTE)[1] == "Ausland":
        return "ausland", s
    return ("ort" if s["ort"] != (z.get("ort") or "") else ""), s


def auslandsstellen(firmen):
    """Offene Stellen dieser Firmen ohne erkanntes Land, geprüft mit dem heutigen Filter: (Zeile, Art, Stelle) wie bestandsurteil."""
    firmen = {f["name"]: f for f in firmen}
    for z in db.ohne_land():
        if f := firmen.get(z["unternehmen"]):
            yield z, *bestandsurteil(z, f)


def _ausland_nachpruefen(firmen, heute, hinweise):
    """Gespeicherte Seiten lädt der Abruf nicht neu; nur so wirkt der Ortsfilter auch auf den Bestand. Darf den Lauf nie kippen.
    `ohne_land` = danach noch offen ohne Land, `bremse` = Zahl der erkannten Auslandsstellen, wenn es zu viele zum Schließen waren."""
    zahlen = {"ohne_land": 0, "geschlossen": 0, "ort_ergaenzt": 0, "bremse": 0}
    if not ORTE:  # ohne Ortsverzeichnis fielen englische Anzeigen aus kleineren deutschen Orten mit heraus
        return zahlen
    try:
        weg, orte, offen = {}, {}, 0
        for z, art, s in auslandsstellen(firmen):
            if art == "ausland":
                weg.setdefault(z["unternehmen"], []).append(z["id"])
            elif art == "ort":
                orte[z["id"]] = {"ort": s["ort"], "land": land(s["ort"]), "staedte": deutsche_staedte(s["ort"])}
            else:
                offen += not z.get("land")
        zahlen["ohne_land"] = offen
        zahlen["ort_ergaenzt"] = db.schreibe_werte("jobs", "id", orte)
        anzahl = sum(map(len, weg.values()))
        if anzahl > AUSLAND_BREMSE:
            zahlen.update(bremse=anzahl, ohne_land=offen + anzahl)
        else:
            for name, ids in weg.items():
                db.schliesse_ausland(name, ids, heute)
                zahlen["geschlossen"] += len(ids)
        if anzahl or orte:  # nur Zahlen: bericht.md ist öffentlich, private Firmen zählen mit
            hinweise.append(f"Ort im Bestand geprüft: {zahlen['geschlossen']} Auslandsstellen geschlossen, {zahlen['ort_ergaenzt']} Orte ergänzt, "
                            f"{zahlen['ohne_land']} weiter ohne Land." + (f" Bremse: {anzahl} auf einmal, darum keine geschlossen." if zahlen["bremse"] else ""))
    except Exception as e:
        print(f"Hinweis: Ort im Bestand nicht geprüft: {kurzfehler(e)}")
        _fange("ausland", e)
    return zahlen


def _frist(ende, uhr):
    """(rest, stopp, gestoppt): rest() = Sekunden bis ende; stopp(phase) = True (und vermerkt die Phase), wenn die Frist um ist."""
    gestoppt = []
    def rest():
        return ende - uhr()
    def stopp(phase):
        if rest() > 0:
            return False
        if phase not in gestoppt:
            gestoppt.append(phase)
        return True
    return rest, stopp, gestoppt


def _zuletzt_ok(laeufe, gesundheit):
    """Firmenname -> Datum des letzten Abrufs ohne Fehler: CSV-Firmen aus `laeufe`, DB-Firmen aus `firmen_gesundheit`."""
    zuletzt = {}
    for datum, firmen in ([(l.get('stand') or '', l.get('firmen') or []) for l in laeufe]
                          + [(g.get('datum') or '', [g.get('bericht') or {}]) for g in gesundheit]):
        for f in firmen:
            if isinstance(f, dict) and f.get('name') and not f.get('fehler'):
                zuletzt[f['name']] = max(zuletzt.get(f['name'], ''), datum)
    return zuletzt


_PRIVAT = threading.local()


class _OhnePrivat:
    """Ersatz für stdout/stderr während des Firmenabrufs: Ausgaben aus Threads privater DB-Firmen (Adapter können Namen
    und URLs ausgeben) werden verworfen, alle anderen gehen durch. DB-Firmen nie in öffentliche Workflow-Logs."""
    def __init__(self, ziel):
        self.ziel = ziel

    def write(self, s):
        return len(s) if getattr(_PRIVAT, "an", False) else self.ziel.write(s)

    def __getattr__(self, name):
        return getattr(self.ziel, name)


def _parallel(firmen, heute, in_zeit, privat=frozenset()):
    """Berichtszeilen in Firmenreihenfolge; None = Zeitbudget beim Start schon verbraucht (vertagt).
    `privat`: id() der Firmen-Dicts, deren Ausgaben unterdrückt werden."""
    def eine(f):
        _PRIVAT.an = id(f) in privat
        return _firma(f, heute) if in_zeit() else None
    with contextlib.redirect_stdout(_OhnePrivat(sys.stdout)), contextlib.redirect_stderr(_OhnePrivat(sys.stderr)), \
            ThreadPoolExecutor(PARALLEL) as pool:
        return list(pool.map(eine, firmen))


def _markdown(bericht):
    z = [f"# Lauf vom {bericht['stand']}", "",
         "| Unternehmen | gefunden | gefiltert | neu | geschlossen | Fehler |",
         "|---|---|---|---|---|---|"]
    for f in bericht["firmen"]:
        fehler = f["fehler"].replace("|", "/").replace("\n", " ")
        z.append(f"| {f['name']} | {f['gefunden']} | {f['gefiltert']} | {f['neu']} "
                 f"| {f['geschlossen']} | {fehler} |")
    z.append("")
    for f in bericht["firmen"]:
        g = dict(f["gruende"])
        ohne_ort = g.pop("ort unbekannt, deutsch", 0) + g.pop("ort nicht zugeordnet, deutsch", 0)
        if g:
            z.append(f"- {f['name']} gefiltert: " + ", ".join(f"{k}: {n}" for k, n in g.items()))
        if ohne_ort:
            z.append(f"- {f['name']}: {ohne_ort} Stellen ohne zugeordneten Ort behalten (deutsch)")
        if f.get("uebersprungen"):
            z.append(f"- {f['name']}: {sum(f['uebersprungen'].values())} Stellen übersprungen ("
                     + ", ".join(f"{g}: {n}" for g, n in f["uebersprungen"].items()) + ")"
                     + (", nichts geschlossen" if set(f["uebersprungen"]) - _LISTE_VOLLSTAENDIG else ""))
    if bericht.get("deutsch"):
        z.append(f"- Deutschniveau nachgerüstet: {bericht['deutsch']}")
    if bericht.get("ki"):
        z.append("- KI: " + ", ".join(f"{k}: {v}" for k, v in bericht["ki"].items()))
    if bericht.get("nachruesten"):
        z.append("- Bewerbungen nachgerüstet: " + ", ".join(f"{k}: {v}" for k, v in bericht["nachruesten"].items()))
    if bericht.get("platz"):
        p = bericht["platz"]
        z.append(f"- Platzwart: physisch {p['physisch_mb']} MB, belegt {p['belegt_mb'] if p['belegt_mb'] is not None else '–'} MB, {p['gekuerzt']} Stellen gekürzt "
                 f"({p['gekuerzt_mb']} MB), Grenze {p['grenze_km'] if p['grenze_km'] is not None else '–'} km")
    z.extend('- ' + s for s in bericht.get('ranglisten_hinweise', []))
    if 'laufzeit_min' in bericht:
        z.append(f"- Laufzeit: {bericht['laufzeit_min']} min")
    if 'phasen_min' in bericht:
        z.append("- Phasen: " + ", ".join(f"{k} {v}" for k, v in bericht['phasen_min'].items())
                 + f" min; Datenbank-Anfragen: {bericht['db_anfragen']}")
    return "\n".join(z) + "\n"


def _logos(firmen):
    """Je Firma ohne logo_url hoechstens ein Abruf pro Lauf; Fehler duerfen den Lauf nie kippen."""
    try:
        fehlen = db.firmen_ohne_logo()
        for f in firmen:
            if f["aktiv"] == "ja" and f["name"] in fehlen and f["careers_url"]:
                url = hole_logo(f["careers_url"])
                if url:
                    db.setze_logo(f["name"], url)
    except Exception as e:
        print(f"Hinweis: Logos fehlgeschlagen: {kurzfehler(e)}")
        _fange("logos", e)


def _ki(heute, rest=lambda: 3600, stopp=lambda phase: False):
    """Groq-Auswertung und Nachfuellen nur mit Migration 009 und Schluessel; 'nein' wird immer ausgeblendet.
    Kein Schritt darf den Lauf kippen."""
    erg = {}
    ki.VERBRAUCH.clear()
    ki.AUSFAELLE.clear()
    try:
        if not db.ki_spalten_da():
            return {"hinweis": "Migration 009 fehlt, KI übersprungen"}
        def ausblenden():
            erg["nein_geloescht"] = erg.get("nein_geloescht", 0) + db.nein_loeschen()
        def gemerkt():  # Reihenfolge beim Nachholen; fehlt sie, wird trotzdem ausgewertet
            try:
                return db.gemerkte_job_ids() if db.ki_version_da() else frozenset()
            except Exception as e:
                print(f"Hinweis: gemerkte Stellen nicht lesbar: {kurzfehler(e)}")
                _fange("ki", e)
                return frozenset()
        def titel():  # P41: erweiterte Titelliste wirkt auch auf schon gespeicherte Stellen, ohne KI-Kontingent
            erg["titel_ausgeblendet"] = db.titel_ausblenden(stellenart)
        def frist():  # Rest bis zur Laufgrenze, höchstens 60 Min. je Schritt
            return max(0, min(3600, rest()))
        def auswerten():
            if not stopp("ki"):
                erg.update(ki.auswerten(heute, frist_s=frist(), gemerkt=gemerkt()))
                stopp("ki")  # vermerkt, falls die Frist die Auswertung beendet hat
        def nachfuellen():
            if not stopp("ki"):
                erg.update(nachgefuellt=ki.nachfuellen(frist_s=frist()))
                stopp("ki")
        schritte = [("titel", titel), ("ausblenden", ausblenden)]  # zuerst: wieder sichtbar gesetzte "nein"-Stellen sofort weg
        if not os.environ.get("GROQ_API_KEY"):
            erg["hinweis"] = "GROQ_API_KEY fehlt, keine KI-Auswertung"
        else:
            schritte += [("vorpruefung", lambda: erg.update(ki.titel_vorpruefung(stopp=lambda: stopp("titel_vorpruefung")))),  # Plan 2026-12-03, vor dem Ausblenden
                         ("ausblenden", ausblenden),
                         ("auswerten", auswerten),
                         ("nachfuellen", nachfuellen),
                         ("ausblenden", ausblenden)]  # frisch ausgewertete "nein"-Stellen; Whitelist-Firmen bleiben sichtbar
        for name, schritt in schritte:
            try:
                schritt()
            except Exception as e:
                print(f"Hinweis: KI {name} fehlgeschlagen: {kurzfehler(e)}")
                _fange(f"ki {name}", e)
    except Exception as e:
        print(f"Hinweis: KI-Schritt fehlgeschlagen: {kurzfehler(e)}")
        _fange("ki", e)
    _ki_ausfaelle("ki")
    if ki.VERBRAUCH:
        erg["tokens"] = {m: dict(v) for m, v in ki.VERBRAUCH.items()}
    return erg


def _filterwerte(heute, firmen, datenordner, stopp=lambda phase: False):
    """Phase 5 Task 4: Filterwerte, Dubletten und Gehaltsschätzung je offener Stelle, danach Eigentümer und
    Geschäftsmodell je Firma; nur geänderte Zeilen. Ohne Migration 033 nur ein Hinweis; darf den Lauf nie kippen."""
    erg = {}
    if stopp("filterwerte"):
        return erg
    try:
        if not db.ki_version_da():  # gleiche Migration wie die Filterspalten
            return {"hinweis": "Migration 033 fehlt, Filterwerte übersprungen"}
        stellen = db.filter_stellen(filterwerte.SPALTEN)
        patches = filterwerte.aenderungen(stellen, db.geschlossene_notizen(heute), heute)
        if regel := Counter(p["studium"] for p in patches.values() if p.get("studium")):
            erg["studium_regel"] = dict(regel)
        erg["stellen"] = db.schreibe_werte("jobs", "id", patches, lambda: stopp("filterwerte"))
        firmen_db = db.firmen_werte()
        offen = [f["wikidata_id"] for f in firmen_db if f.get("eigentuemer") is None and f.get("wikidata_id")]
        wd = {}
        for i in range(0, len(offen), 200):  # nur nie gefragte Firmen; bei Fehler morgen erneut
            if stopp("filterwerte"):
                break
            try:
                wd.update(wikidata.suche_eigentuemer(offen[i:i + 200]))
            except Exception as e:
                print(f"Hinweis: Wikidata-Eigentümer nicht abrufbar: {kurzfehler(e)}")
                _fange("wikidata", e)
                break
        korr = {f["name"]: {k: f[k] for k in KORREKTUR_NUR if f.get(k)}
                for f in wende_korrekturen_an(firmen, datenordner / "firmen_korrekturen.csv")}
        erg["firmen"] = db.schreibe_werte("companies", "name", filterwerte.firmenwerte(firmen_db, stellen, wd, korr),
                                          lambda: stopp("filterwerte"))
    except Exception as e:
        print(f"Hinweis: Filterwerte fehlgeschlagen: {kurzfehler(e)}")
        _fange("filterwerte", e)
    return erg


def _deutsch_nachruesten(stopp=lambda phase: False):
    """Deutschniveau für Stellen von vor Migration 013 nachtragen; darf den Lauf nie kippen."""
    n = 0
    try:
        if not db.deutsch_spalte_da():
            return 0
        for s in db.stellen_ohne_deutsch():
            if stopp("deutsch"):
                break
            try:
                sb = deutsch_nachtragen(s.get("steckbrief"), s.get("abschnitte"), s.get("text"))
            except Exception as e:  # eine kaputte Anzeige darf die übrigen nicht aufhalten
                print(f"Hinweis: Deutschniveau einer Stelle übersprungen: {kurzfehler(e)}")
                _fange("deutsch", e)
                continue
            db.setze_deutsch(s["id"], sb, rang(sb["deutsch"]))
            n += 1
    except Exception as e:
        print(f"Hinweis: Deutschniveau nachrüsten fehlgeschlagen: {kurzfehler(e)}")
        _fange("deutsch", e)
    return n


def _entfernung_nachruesten(stopp=lambda phase: False):
    """Task 12: Luftlinie zu München für offene Stellen ohne Wert, gebündelt je km; unbekannte Orte bleiben offen.
    Darf den Lauf nie kippen."""
    try:
        offen = db.ohne_entfernung() if db.rollieren_da() else []
        if not offen or stopp("entfernung"):
            return 0
        verzeichnis = db.ortsverzeichnis()
        je_km = {}
        for s in offen:
            km = entfernung.entfernung_km(s, verzeichnis)
            if km is not None:
                je_km.setdefault(km, []).append(s["id"])
        return db.setze_entfernungen(je_km)
    except Exception as e:
        print(f"Hinweis: Entfernung nachrüsten fehlgeschlagen: {kurzfehler(e)}")
        _fange("entfernung", e)
        return 0


def _anforderungen_nachruesten(grenze=2000, stopp=lambda phase: False):
    """Plan 6a, Task 1: Anforderungsliste je offener Stelle und je Bewerbung ohne Stelle (Q111) neu berechnen, wenn
    die Prüfsumme fehlt oder nicht mehr passt; darf den Lauf nie kippen."""
    n = 0
    try:
        if not db.anforderung_spalte_da():
            return 0
        for tabelle, zeilen, feld in (('jobs', db.anforderungen_stellen(), 'abschnitte'),
                                      ('applications', db.anforderungen_bewerbungen(), 'snapshot_abschnitte')):
            for z in zeilen:
                if n >= grenze or stopp("anforderungen"):
                    return n
                liste = zerlege(z.get(feld))
                summe = pruefsumme(liste)
                if z.get('anforderungs_hash') != summe:
                    db.setze_anforderungen(tabelle, z['id'], liste, summe)
                    n += 1
    except Exception as e:
        print(f"Hinweis: Anforderungslisten nachrüsten fehlgeschlagen: {kurzfehler(e)}")
        _fange("anforderungen", e)
    return n


def _nachruesten(stopp=lambda: False):
    """Bewerbungen aus Firmenseiten nachrüsten (Link-Schnellstart); darf den Lauf nie kippen."""
    if os.environ.get("PLAYWRIGHT_FEHLT"):  # Workflow setzt es, wenn `playwright install` scheiterte; ohne Browser würden JS-Seiten als „nicht lesbar“ abgehakt
        print("Hinweis: Nachrüsten übersprungen, Browser nicht installiert.")
        LAUFSTAND["fremd"].append("nachruesten: Browser nicht installiert")
        return {}
    ki.AUSFAELLE.clear()
    try:
        return nachruesten.lauf(stopp=stopp)
    except Exception as e:
        print(f"Hinweis: Nachrüsten fehlgeschlagen: {kurzfehler(e)}")
        _fange("nachruesten", e)
        return {}
    finally:
        _ki_ausfaelle("nachruesten")


def _original_suche(stopp=lambda: False):
    """Original-Suche darf keine privaten Fehlermeldungen oder Namen protokollieren."""
    try:
        from scraper import original_suche
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(io.StringIO()):
            erg = original_suche.lauf(stopp=stopp)
        if 'Hinweis: Migration 020 offen, Original-Suche übersprungen.' in log.getvalue():
            print('Hinweis: Migration 020 offen, Original-Suche übersprungen.')
        return {k: erg[k] for k in ('gesucht','gefunden','auswahl','nicht_gefunden')
                if type(erg.get(k)) is int and erg[k] >= 0}
    except Exception as e:
        print('Hinweis: Original-Suche konnte nicht abgeschlossen werden.')
        _fange("original_suche", e)
        return {}


def _platzwart(senden=telegram.sende):
    """Platzwart (Task 13): kürzt bei Platznot den Anzeigentext der am weitesten entfernten Stellen (erst Auslöser, dann
    Folgeaufrufe bis Ziel, höchstens MAX_KUERZEN_AUFRUFE) und warnt per Telegram. Darf den Lauf nie kippen."""
    try:
        if not db.rollieren_da():
            print("Hinweis: Migration 056 offen, Platzwart übersprungen.")
            return {}
        antworten = [db.platzwart(False)]
        while antworten[-1].get("weiter") and len(antworten) < MAX_KUERZEN_AUFRUFE:
            antworten.append(db.platzwart(True))
        a = antworten[-1]
        if a.get("fehler"):
            print(f"Hinweis: Platzwart ohne Messung ({a['fehler']}), nichts gekürzt.")
        mb = lambda x: round(x / 1e6, 1) if x is not None else None
        platz = {"physisch_mb": mb(a.get("physisch")), "belegt_mb": mb(a.get("belegt")),
                 "gekuerzt": sum(x.get("gekuerzt", 0) for x in antworten),
                 "gekuerzt_mb": mb(sum(x.get("gekuerzt_bytes", 0) for x in antworten)), "grenze_km": a.get("grenze_km")}
        grund = []
        if platz["grenze_km"] is not None and platz["grenze_km"] < ALARM_KM:
            grund.append(f"Kürzgrenze unter {ALARM_KM} km")
        if (a.get("physisch") or 0) > ALARM_PHYSISCH:
            grund.append(f"Datenbank größer als {ALARM_PHYSISCH // 1_000_000} MB")
        if (a.get("belegt") or 0) > ALARM_BELEGT and any(x.get("nichts_mehr") for x in antworten):
            grund.append("belegt über Grenze, aber nichts mehr zu kürzen")
        if grund:
            senden(f"Datenbank-Platz: {'; '.join(grund)}. physisch {platz['physisch_mb']} MB, belegt {platz['belegt_mb'] if platz['belegt_mb'] is not None else '–'} MB, "
                   f"Grenze {platz['grenze_km'] if platz['grenze_km'] is not None else 'noch keine'} km. Bitte Claude fragen.")
        return platz
    except Exception as e:
        print(f"Hinweis: Platzwart fehlgeschlagen: {kurzfehler(e)}")
        _fange("platzwart", e)
        return {}


def _verstummte_schliessen(heute, firmen_ok, firmen_gesamt, hinweise):
    """Stellen von Firmen schließen, die VERSTUMMT_TAGE lang nicht lesbar waren; antwortet höchstens die Hälfte aller
    Firmen, liegt es eher an uns und es bleibt alles offen."""
    if firmen_ok * 2 <= firmen_gesamt:
        return {}
    try:
        firmen, stellen = db.schliesse_verstummte(heute, VERSTUMMT_TAGE)
    except Exception as e:
        print(f"Hinweis: Verstummte Firmen nicht geprüft: {kurzfehler(e)}")
        _fange("verstummt", e)
        return {}
    if firmen:  # nur Zahlen: bericht.md ist öffentlich, private Firmen zählen mit
        hinweise.append(f"{firmen} Firmen seit {VERSTUMMT_TAGE} Tagen nicht lesbar: {stellen} Stellen geschlossen.")
    return {"firmen": firmen, "stellen": stellen}


def _jobboersen_aufraeumen(firmen, heute):
    """DB-Firmen, deren gespeicherte Quelle eine Jobbörse ist (http.PORTALE): deren Stellen gehören anderen Firmen.
    Stellen schließen (mit Bewerbung bleiben sie erhalten), Zuordnung löschen; leerer Grund = Einrichtung sucht nachts neu."""
    for f in firmen:
        db.schreibe(f['name'], [], heute)
        db.setze_einrichtung(f['name'], dict(careers_url='', ats_typ='', ats_id='', status='offen', aktiv='nein', status_grund=''))


def lauf(heute, datenordner="data", uhr=time.monotonic):
    start = uhr()
    LAUFSTAND.clear()
    LAUFSTAND.update(_neuer_stand())
    db.ANFRAGEN = 0
    phasen, marke = {}, start
    def phase(name):  # Dauer seit dem Ende der vorigen Phase
        nonlocal marke
        jetzt = uhr()
        phasen[name], marke = round((jetzt - marke) / 60, 1), jetzt
    datenordner = Path(datenordner)
    firmen = lade_unternehmen(datenordner / "companies.csv")
    hinweise, ausgaben = [], []
    # Abgelaufene Ausgaben nur nicht importieren; Firmen schaltet allein der monatliche Ranglisten-Lauf ab (Nutzer, Q258).
    for pfad in sorted((datenordner / 'ranglisten').glob('*.json')):
        try:
            a = json.loads(pfad.read_text(encoding='utf-8'))
            if a['ausgabe']['gueltig_bis'] <= heute:
                hinweise.append(f'Rangliste {pfad.name} abgelaufen; nicht importiert.')
                continue
            ausgaben.append((pfad, a))
        except Exception as e:
            hinweise.append(f'Ranglisten-Import {pfad.name}: {kurzfehler(e)}')
            _fange("ranglisten", e)
    db._spalten = db._deutsch = db._anforderung = db._ki_version = db._verworfene = db._arbeitsorte = db._rollieren = None  # Spalten-Pruefungen (Migration 005, 013, 033, 034, 036, 056) einmal pro Lauf neu
    db._firmen_quellen = None
    db._herkunft = None
    db._zusatzfirmen = None
    from scraper.bestand_umziehen import umziehen
    firmen = umziehen(firmen, datenordner / 'companies.csv')
    konflikt = set(db.sync_companies(firmen))  # Stellen verweisen per FK auf companies
    if konflikt:
        # Nur die Anzahl: bericht.md ist öffentlich, die Namen stehen in der Datenbank.
        hinweise.append(f'Firmen mit Namenskonflikt (gleicher Name oder gleiches Portal) übersprungen: {len(konflikt)} (mit Claude prüfen).')
        firmen = [f for f in firmen if f['name'] not in konflikt]
    if not db.firmen_quellen_da():
        hinweise.append('Migration 014 offen; Ranglisten-Import übersprungen.')
    else:
        try:
            db.bereinige_ausgaben()
        except Exception as e:
            hinweise.append(f'Ranglisten-Aufbewahrung: {kurzfehler(e)}')
            _fange("ranglisten", e)
        for pfad, a in ausgaben:
            try:
                db.importiere_ausgabe(a)
            except Exception as e:
                hinweise.append(f'Ranglisten-Import {pfad.name}: {kurzfehler(e)}')
                _fange("ranglisten", e)
    try:
        if db.verworfene_da():
            db.bereinige_verworfene((date.fromisoformat(heute) - timedelta(days=db.VERWORFEN_MAX)).isoformat())
        else:
            hinweise.append('Migration 053 offen; verworfene Seiten werden nicht gemerkt.')
    except Exception as e:  # Nebenfunktion: nie den Lauf kippen; für heute aus, keine Wiederholung je Firma
        db._verworfene = False
        hinweise.append(f'Verworfene Seiten: Prüfung/Bereinigung fehlgeschlagen ({kurzfehler(e)}), heute nicht genutzt.')
        _fange("verworfene", e)
    aktive = [f for f in firmen if f['aktiv'] == 'ja' and f.get('status', 'aktiv') == 'aktiv']
    _logos(aktive)
    def in_zeit():
        return uhr() - start <= FIRMEN_BUDGET_S
    bereits_abgerufen = {(f.get('ats_typ'), f.get('ats_id')) for f in aktive if f.get('ats_typ') and f.get('ats_id')}
    # DB-Firmen nie in öffentliche Workflow-Logs (auch nicht über Fehlermeldungen beim Lesen).
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        private_firmen = db.db_firmen()
        boersen = [f for f in private_firmen if f.get('status') == 'aktiv' and http.ist_portal(urlsplit(f.get('ats_id') or '').hostname)]
        try:
            _jobboersen_aufraeumen(boersen, heute)
        except Exception as e:  # nächster Lauf räumt weiter auf; abgerufen wird die Jobbörse trotzdem nie
            _fange("jobboersen", e)
    if boersen:
        hinweise.append(f'{len(boersen)} Firmen mit einer Jobbörse als Quelle: nicht abgerufen, Zuordnung wird gelöscht und neu gesucht.')
        private_firmen = [f for f in private_firmen if f not in boersen]
    auswahl = []
    for f in private_firmen:
        if f.get('status')=='aktiv' and f.get('aktiv')=='ja':
            portal = (f.get('ats_typ'), f.get('ats_id'))
            if f.get('ats_typ') and f.get('ats_id') and portal in bereits_abgerufen:
                continue
            if f.get('fuer_alle', True) is False and f.get('nutzer', 0) <= 0:
                continue
            if f.get('ats_typ') and f.get('ats_id'):
                bereits_abgerufen.add(portal)
            auswahl.append(f)
    # Eine Reihe über CSV- und DB-Firmen, älteste zuerst (Review 14.12. Finding 2): nie oder am längsten nicht ohne Fehler
    # abgerufene Firmen kommen vorn, so trifft das Zeitbudget jede Firma reihum.
    # shortcut: bei gleichem Datum entscheidet der Name und die Quellen reichen 7 Tage zurück; Upgrade auf täglich wechselnde
    # Reihenfolge, falls ein Durchgang je länger als 7 Tage dauert (heute ~1,6 Tage).
    try:
        zuletzt = _zuletzt_ok(db.letzte_laeufe(7), db.lade_firmen_gesundheit())
    except Exception as e:
        zuletzt = {}
        hinweise.append(f'Abrufreihenfolge: letzte Abrufe nicht lesbar ({kurzfehler(e)}), heute nach Namen.')
        _fange("reihenfolge", e)
    reihe = sorted([(f, False) for f in aktive] + [(f, True) for f in auswahl],
                   key=lambda e: (zuletzt.get(e[0]['name'], ''), e[0]['name']))
    _orte_laden()
    ausland = _ausland_nachpruefen(aktive + auswahl, heute, hinweise)
    zeilen = _parallel([f for f, _ in reihe], heute, in_zeit, privat={id(f) for f in auswahl})
    vertagt = zeilen.count(None)
    erg = {f["name"]: z for (f, privat), z in zip(reihe, zeilen) if z is not None and not privat}
    bericht = {"stand": heute, "firmen": [erg[f["name"]] for f in aktive if f["name"] in erg], 'ranglisten_hinweise': hinweise}
    bericht["ausland"] = {**ausland, "neu_ohne_beleg": sum((z.get("gruende") or {}).get(g, 0) for z in zeilen if z for g in OHNE_ORTSBELEG)}
    if os.environ.get('GITHUB_RUN_ID'):
        bericht['workflow_lauf']={'id':os.environ['GITHUB_RUN_ID'],'versuch':os.environ.get('GITHUB_RUN_ATTEMPT','1')}
    oeffentliche_firmen=list(bericht['firmen'])
    bericht['private_firmen'] = {'abgerufen': 0, 'fehler': 0}
    diagnosen_db = [z for (f, privat), z in zip(reihe, zeilen) if privat and z is not None]
    bericht['gesundheit_db_aktuell'] = False
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        for (f, privat), zeile in zip(reihe, zeilen):
            if not privat or zeile is None:
                continue
            if f.get('fuer_alle', True) is False:
                bericht['private_firmen']['abgerufen'] += 1
                bericht['private_firmen']['fehler'] += bool(zeile['fehler'])
            else:
                bericht['firmen'].append(zeile)
        try:
            db.speichere_firmen_gesundheit(heute, diagnosen_db)
            bericht['gesundheit_db_aktuell'] = True
        except Exception as e:
            print('Zusätzliche Gesundheitsdiagnosen nicht gespeichert.')
            _fange("gesundheit", e)
    LAUFSTAND["verschoben"] = vertagt
    if vertagt:  # nur die Anzahl: bericht.md ist öffentlich, private Firmen zählen mit
        hinweise.append(f'Zeitbudget: {vertagt} Firmen auf den nächsten Lauf verschoben, nichts geschlossen.')
    # Alle Phasen nach dem Firmenabruf teilen sich eine Frist; was nicht mehr passt, bleibt für den nächsten Lauf.
    ende = start + (LAUF_BUDGET_MIN - RESERVE_MIN) * 60
    _, stopp, gestoppt = _frist(ende, uhr)
    rest_ki, stopp_ki, gestoppt_ki = _frist(ende - NACH_KI_MIN * 60, uhr)
    def sichern(lauf_id=None):
        bericht["db_anfragen"] = db.ANFRAGEN
        _schreibe_text(datenordner / "bericht.md", _markdown({**bericht, 'firmen': oeffentliche_firmen}))
        return db.speichere_lauf(bericht, lauf_id)
    phase("firmen")
    bericht["phasen_min"] = phasen
    bericht['laufzeit_min'] = round((uhr() - start) / 60, 1)
    lauf_id = sichern()  # Zwischenbericht: übersteht Abbruch und Ausnahmen der späteren Phasen; am Ende wird dieselbe laeufe-Zeile ergänzt
    # erst nach dem Speichern: ohne laeufe-Zeile gibt es auch keinen Digest, dann soll das Mindestergebnis rot werden
    LAUFSTAND["ergebnis"] = sum(1 for z in bericht["firmen"] if not z["fehler"])  # Firmen ohne Fehler; private zählen nicht mit
    try:
        bericht["verstummt"] = _verstummte_schliessen(heute, LAUFSTAND["ergebnis"], len(bericht["firmen"]), hinweise)
        db.snapshot_nachruesten()  # nach allen Firmen
        bericht["entfernung"] = _entfernung_nachruesten(stopp)  # vor der KI: die Reihenfolge der Warteschlange nutzt sie
        bericht["deutsch"] = _deutsch_nachruesten(stopp)  # vor den KI-Schritten (Plan Sprachniveau, Task 3)
        bericht["anforderungen"] = _anforderungen_nachruesten(stopp=stopp)  # Plan 6a, Task 1
        phase("vorbereitung")
        bericht["ki"] = _ki(heute, rest_ki, stopp_ki)
        phase("ki")
        bericht["filterwerte"] = _filterwerte(heute, firmen, datenordner, stopp)  # nach der KI: braucht deren neue Felder
        phase("filterwerte")
        bericht["nachruesten"] = _nachruesten(lambda: stopp("nachruesten"))
        bericht["original_suche"] = _original_suche(lambda: stopp("original_suche"))
        # Zuletzt: Der Platzwart leert Texte. Was die Phasen davor noch nicht daraus gelesen haben, fehlte sonst für immer.
        if "stellen" in bericht["filterwerte"] and "filterwerte" not in gestoppt:
            bericht["platz"] = _platzwart()
        else:
            hinweise.append("Platzwart ausgelassen: Werte aus den Anzeigentexten sind noch nicht vollständig.")
    finally:  # Bericht wird auch bei Ausnahme vervollständigt und gespeichert; die Ausnahme läuft danach unverändert weiter (nie verschlucken)
        _notbremse_aus()  # darf das Speichern nicht unterbrechen
        gestoppt = gestoppt_ki + gestoppt
        bericht["frist"] = gestoppt  # Phasen, die an der Zeitfrist endeten (nur Namen)
        LAUFSTAND["frist"] = gestoppt
        laufend = sys.exc_info()[1]  # Ausnahme einer Phase, die gerade weiterläuft; sie bleibt die, die zählt
        phase("abgebrochen" if laufend else "rest")
        if gestoppt:
            hinweise.append("Zeitfrist erreicht, Rest im nächsten Lauf: " + ", ".join(gestoppt) + ".")
        bericht['laufzeit_min'] = round((uhr() - start) / 60, 1)
        try:
            sichern(lauf_id)
        except Exception as e:
            if laufend is None:
                raise
            print(f"Hinweis: Endbericht nicht gespeichert: {kurzfehler(e)}")
        if bericht['laufzeit_min'] >= NOTIZ_AB * LAUF_BUDGET_MIN:  # Notiz, nicht rot (Spec 6.4); erst nach dem Speichern, ein Schreibfehler verhindert nichts
            try:
                _anhaengen("GITHUB_STEP_SUMMARY", f"ℹ️ Täglicher Lauf: Laufzeit {bericht['laufzeit_min']} min, "
                           f"mindestens 80 % des Budgets von {LAUF_BUDGET_MIN} min.")
            except OSError as e:
                print(f"Hinweis: Laufzeit-Notiz nicht geschrieben: {kurzfehler(e)}")
    return bericht


def main(heute=None, senden=telegram.sende):
    """Exit-Code nach der gemeinsamen Ergebnisregel (lauf.abschliessen): rot bei unserem Fehler, Zugangsfehler (401/403)
    oder wenn keine Firma ohne Fehler blieb; Teilergebnis (fremder Ausfall) bleibt grün mit Notiz. Verschobene Firmen und
    Zeitfrist sind Alltag (fast täglich) und nur eine Notiz, sonst meldet der Wächter dauerhaft „3× teilweise“ (Q811)."""
    ausnahme, b = None, None
    try:
        _notbremse_an()
        b = lauf(heute or date.today().isoformat())
    except Exception as e:  # nur zum Einstufen; Protokoll wie bei einer unbehandelten Ausnahme
        ausnahme = e
        traceback.print_exc()
    finally:
        _notbremse_aus()
    if b:
        fehler = [f for f in b["firmen"] if f["fehler"]]
        # Firmennamen aus DB-Listen dürfen nicht im öffentlichen Workflow-Protokoll stehen.
        print(f"{len(b['firmen'])} Unternehmen, {len(fehler)} Fehler, "
              f"{sum(f['neu'] for f in b['firmen'])} neu, {sum(f['geschlossen'] for f in b['firmen'])} geschlossen")
    s = LAUFSTAND
    eigene, fremd = list(s["eigene"]), list(dict.fromkeys(s["fremd"]))  # je Firma gefangene Gründe nur einmal
    if ausnahme is not None:
        if ist_fremd(ausnahme):
            fremd.append(f"Lauf: {kurzfehler(ausnahme)}")
        else:
            eigene.insert(0, ausnahme)
    notiz = ([f"{s['verschoben']} Firmen verschoben"] if s["verschoben"] else []) \
        + ([f"Zeitfrist erreicht: {', '.join(s['frist'])}"] if s["frist"] else [])
    if notiz:
        try:
            _anhaengen("GITHUB_STEP_SUMMARY", f"ℹ️ taeglich: {'; '.join(notiz)}; nächster Lauf macht weiter.")
        except OSError as e:
            print(f"Hinweis: Notiz nicht geschrieben: {kurzfehler(e)}")
    fehler = next((e for e in eigene if ist_zugang(e)), eigene[0] if eigene else None)
    # Telegram nur bei abgelaufenem Schlüssel (E1b); alles andere steht in Notiz und Protokoll
    nur_zugang = senden if fehler is not None and ist_zugang(fehler) else (lambda _: None)
    return abschliessen("taeglich", s["ergebnis"], 1, fehler=fehler, teilweise="; ".join(fremd), senden=nur_zugang)


if __name__ == "__main__":
    sys.exit(main())
