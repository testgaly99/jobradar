"""Wächter: prüft GitHub-Actions-Läufe gegen den Steckbrief (reine Logik, kein Netz, alle Zeiten UTC)."""
import argparse
import math
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

from . import lauf_steckbrief, telegram
from .fehler import _code, kurzfehler
from .lauf import TEILERGEBNIS_SCHRITT

TOLERANZ = timedelta(hours=3)  # GitHub startet Zeitpläne oft Stunden zu spät
FENSTER = timedelta(hours=24)
SERIE = 3  # so viele Teilergebnisse in Folge = Handlungsbedarf
LAUFZEIT = timedelta(hours=7)  # längster Lauf (Job-Grenze 6 h + Warteschlange): rot beendete Läufe so weit zurück abrufen


def _feld(text, lo, hi):
    werte = set()
    for teil in text.split(","):
        if teil == "*":
            werte |= set(range(lo, hi + 1))
        elif "-" in teil:
            a, b = teil.split("-")
            werte |= set(range(int(a), int(b) + 1))
        else:
            werte.add(int(teil))
    return werte


def cron_zeitpunkte(cron, von, bis):
    """Alle Zeitpunkte t mit von <= t <= bis, zu denen der Cron-Ausdruck (UTC) auslöst."""
    m, h, dom, mon, dow = cron.split()
    # shortcut: Tag-im-Monat und Wochentag gleichzeitig eingeschränkt (Cron-ODER-Regel) fehlt; heute nutzt das kein Workflow.
    if dom != "*" and dow != "*":
        raise ValueError(f"Tag-im-Monat und Wochentag zugleich nicht unterstützt: {cron}")
    minuten, stunden, tage, monate = _feld(m, 0, 59), _feld(h, 0, 23), _feld(dom, 1, 31), _feld(mon, 1, 12)
    wochentage = {d % 7 for d in _feld(dow, 0, 7)}  # 7 = Sonntag wie 0
    t = von.astimezone(UTC).replace(second=0, microsecond=0)
    if t < von:
        t += timedelta(minutes=1)
    treffer = []
    while t <= bis:
        if (t.minute in minuten and t.hour in stunden and t.day in tage and t.month in monate
                and (t.weekday() + 1) % 7 in wochentage):
            treffer.append(t)
        t += timedelta(minutes=1)
    return treffer


def slot(cron, start):
    """Soll-Zeitpunkt eines Laufs: Cron-Vorkommen in seiner Startstunde (Vercel feuert irgendwo in der Stunde), sonst das letzte davor."""
    stunde = start.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    in_stunde = cron_zeitpunkte(cron, stunde, stunde + timedelta(minutes=59))
    if in_stunde:
        return max((t for t in in_stunde if t <= start), default=in_stunde[0])
    davor = cron_zeitpunkte(cron, start - timedelta(days=32), start)
    if not davor:
        raise ValueError(f"kein Zeitpunkt in 32 Tagen: {cron}")
    return davor[-1]


def _zeit(lauf, feld="created_at"):
    return datetime.fromisoformat(lauf[feld].replace("Z", "+00:00"))


def _ausgeblieben(jetzt, crons, laeufe, nachstart, ab):
    # halboffen (ab-3h, jetzt-3h]: aufeinanderfolgende Durchgänge prüfen jeden Zeitpunkt genau einmal;
    # noch nicht fällige Zeitpunkte bis jetzt bekommen ihre Läufe, damit die nicht als „zu spät“ zählen
    erwartet = sorted({t for c in crons for t in cron_zeitpunkte(c, ab - TOLERANZ, jetzt) if t > ab - TOLERANZ})
    geplant = sorted(_zeit(l) for l in laeufe if l.get("event") == "schedule")
    hand = sorted(_zeit(l) for l in laeufe if l.get("event") == "workflow_dispatch")
    fehlt = []
    for t in erwartet:
        # jeder Lauf zählt nur für einen Zeitpunkt (Mehrfach-Crons)
        passend = next((z for z in geplant if t <= z <= t + TOLERANZ), None)
        if passend is not None:
            geplant.remove(passend)
        # Wecker (Vercel) feuert in der Stunde des Soll-Zeitpunkts; ein späterer Handstart erfüllt ihn nicht
        elif any(abs(z - t) < timedelta(hours=1) and slot(c, z) == t for z in hand for c in crons):
            pass
        elif t <= jetzt - TOLERANZ:
            fehlt.append(t)
    befunde = []
    offen = nachstart == "ja"  # höchstens ein Nachstart je Workflow und Durchgang
    for t in fehlt:
        # geplant bleiben nur Läufe ohne eigenen Zeitpunkt, also mehr als 3 h zu spät
        spaet = next((z for z in geplant if z > t), None)
        handstart = next((z for z in hand if z > t), None)
        if spaet:
            geplant.remove(spaet)  # ein später Lauf erklärt nur einen Zeitpunkt
            text = f"geplant {t:%H:%M} UTC, kam erst {spaet:%H:%M} UTC"
        elif handstart:  # jeder Handstart, auch ein früherer Nachstart des Wächters
            text = f"geplant {t:%H:%M} UTC ausgeblieben, Handstart {handstart:%H:%M} UTC vorhanden"
        else:
            text = f"geplant {t:%H:%M} UTC, kein Lauf"
        start = offen and not (spaet or handstart)
        offen = offen and not start
        befunde.append({"art": "ausgeblieben", "lauf": None, "text": text, "nachstarten": start})
    return befunde


def befunde(jetzt, plaene, laeufe, steckbriefe, teilweise_serie, ab=None):
    """ab: Start des letzten erfolgreichen Wächterlaufs (Q759); ohne Angabe jetzt - 24 h."""
    ab = ab or jetzt - FENSTER
    out = []
    for name in sorted(set(plaene) | set(laeufe)):
        sb = steckbriefe.get(name)
        if sb is None:
            out.append({"art": "steckbrief", "lauf": name, "text": "kein Steckbrief", "nachstarten": False})
            continue
        liste = laeufe.get(name, [])
        for b in _ausgeblieben(jetzt, plaene.get(name, []), liste, sb.get("nachstart", "ja"), ab):
            out.append({**b, "lauf": name})
        for l in liste:
            # nach Ende des Laufs: wer beim Wächter noch lief, prüft der nächste Durchgang
            if (l.get("event") not in ("schedule", "workflow_dispatch") or l.get("status") != "completed"
                    or not ab < _zeit(l, "updated_at") <= jetzt):
                continue
            c = l.get("conclusion")
            # später grün = kein Handlungsbedarf (Q751); sonst bliebe der Wächter rot und sein Fenster (Q759) stünde still
            gruen = next((g for g in liste if g.get("conclusion") == "success" and _zeit(g) > _zeit(l)), None)
            if gruen and c not in (None, "success", "skipped", "neutral"):
                out.append({"art": "ueberholt", "lauf": name, "text": f"Lauf {l.get('id')} rot ({c}), danach Lauf {gruen.get('id')} grün",
                            "nachstarten": False})
            elif c == "cancelled":
                out.append({"art": "abgebrochen", "lauf": name, "text": f"Lauf {l.get('id')} abgebrochen", "nachstarten": False})
            elif c not in (None, "success", "skipped", "neutral"):  # M-2: auch umgebaute, ein Absturz meldet sich nicht selbst
                out.append({"art": "rot", "lauf": name, "text": f"Lauf {l.get('id')} rot ({c})", "nachstarten": False})
    for name, n in sorted(teilweise_serie.items()):
        if n >= SERIE:
            out.append({"art": "teilweise_serie", "lauf": name, "text": f"{n}x Teilergebnis in Folge", "nachstarten": False})
    return out


def nachricht(befunde, repo):
    if not befunde:
        return None
    return f"Wächter ({repo}): {len(befunde)} Befund(e)" + "".join(f"\n- {b['lauf']}: {b['text']}" for b in befunde)


API = "https://api.github.com"
GRENZE_REPO_KB = 0.8 * 1024 * 1024  # 80 % von 1 GB
GRENZE_DATEI = 90 * 1024 * 1024  # E5: große Dateien werden geteilt; darüber ist die Teilung kaputt
GRENZE_MINUTEN = 0.8 * 2000
PARTNER_FENSTER = timedelta(hours=26)
BACKUP = {"privat/backup", "privat/restore-probe"}  # E1a: hier droht Datenverlust (E6: Sicherung nicht wiederherstellbar)


class _Lesefehler(Exception):
    pass


class _Api:
    def __init__(self, get, post):
        self.get_, self.post_ = get, post
        self.kopf = {"Authorization": "Bearer " + os.environ.get("GITHUB_TOKEN", ""),
                     "Accept": "application/vnd.github+json"}

    def json(self, pfad, params=None, offen=False):
        """offen: öffentliches Fremd-Repo; ohne Zugang noch einmal ohne Token lesen (Spec 6.5)."""
        try:
            r = self.get_(API + pfad, headers=self.kopf, params=params, timeout=20, allow_redirects=False)
            if offen and r.status_code in (401, 403, 404):
                r = self.get_(API + pfad, headers={"Accept": self.kopf["Accept"]}, params=params, timeout=20,
                              allow_redirects=False)
            if r.status_code != 200:
                raise _Lesefehler(f"{pfad}: HTTP {r.status_code}")
            return r.json()
        except _Lesefehler:
            raise
        except Exception as e:
            raise _Lesefehler(f"{pfad}: {kurzfehler(e)}") from None

    def laeufe(self, repo, datei, seit, offen=False):
        out, pfad = [], f"/repos/{repo}/actions/workflows/{datei}/runs"
        for seite in range(1, 51):
            d = self.json(pfad, {"created": ">=" + seit.strftime("%Y-%m-%dT%H:%M:%SZ"), "per_page": 100, "page": seite}, offen)
            teil = d.get("workflow_runs") if isinstance(d, dict) else None
            if not isinstance(teil, list) or not all(isinstance(x, dict) and isinstance(x.get("created_at"), str)
                                                  and isinstance(x.get("updated_at"), str) for x in teil):
                raise _Lesefehler(f"{pfad}: unerwartete Antwort")
            out += teil
            if len(teil) < 100:
                return out
        raise _Lesefehler(f"{pfad}: zu viele Seiten")

    def nachstart(self, repo, datei):
        try:
            return self.post_(f"{API}/repos/{repo}/actions/workflows/{datei}/dispatches", headers=self.kopf,
                              json={"ref": "main"}, timeout=20, allow_redirects=False).status_code
        except Exception as e:
            return kurzfehler(e)


def _minuten(laeufe, jobs):
    """Schätzung eher zu hoch: jeder Lauf auf volle Minuten aufgerundet, mal Anzahl Jobs."""
    summe = 0
    for l in laeufe:
        try:
            dauer = (datetime.fromisoformat(l["updated_at"].replace("Z", "+00:00"))
                     - datetime.fromisoformat(l["run_started_at"].replace("Z", "+00:00"))).total_seconds()
        except (KeyError, TypeError, ValueError, AttributeError):  # Zeit fehlt oder None: Lauf zählt 0
            continue
        summe += math.ceil(max(dauer, 0) / 60) * jobs
    return summe


def _serie(api, repo, laeufe):
    n = 0
    for l in sorted(laeufe, key=_zeit, reverse=True):
        if n == SERIE:
            break
        if "id" not in l:
            raise _Lesefehler(f"/repos/{repo}/actions/runs: unerwartete Antwort")
        pfad = f"/repos/{repo}/actions/runs/{l['id']}/jobs"
        d = api.json(pfad)
        jobs = d.get("jobs") if isinstance(d, dict) else None
        if not isinstance(jobs, list) or not all(isinstance(j, dict) and isinstance(j.get("steps") or [], list) for j in jobs):
            raise _Lesefehler(f"{pfad}: unerwartete Antwort")
        schritte = [s for j in jobs for s in (j.get("steps") or [])]
        if not all(isinstance(s, dict) for s in schritte):
            raise _Lesefehler(f"{pfad}: unerwartete Antwort")
        if any(s.get("name") == TEILERGEBNIS_SCHRITT and s.get("conclusion") == "success" for s in schritte):
            n += 1
        # von der Doppellauf-Sperre übersprungen (Hauptjob skipped, sonst grün): zählt nicht und unterbricht die Serie nicht
        elif not (any(j.get("conclusion") == "skipped" for j in jobs)
                  and all(j.get("conclusion") in ("success", "skipped") for j in jobs)):
            break
    return n


def _grenzen(api, repo, monat, fehler):
    """Nur privates Repo: Größen- und Minutengrenzen bei 80 %. Jede Lesung scheitert für sich (Fehler -> fehler)."""
    out = []

    def b(text, eilt=False):
        out.append({"art": "grenze", "lauf": "privat", "text": text, "nachstarten": False, "eilt": eilt})

    try:
        d = api.json(f"/repos/{repo}")
        kb = d.get("size") if isinstance(d, dict) else None
        if not isinstance(kb, (int, float)) or isinstance(kb, bool):
            raise _Lesefehler(f"/repos/{repo}: unerwartete Antwort")
        if kb >= GRENZE_REPO_KB:
            b(f"Repo-Größe {kb / 1048576:.0%} von 1 GB")
    except _Lesefehler as e:
        fehler.append(str(e))
    try:
        pfad = f"/repos/{repo}/git/trees/main"
        d = api.json(pfad, {"recursive": 1})
        baum = d.get("tree") if isinstance(d, dict) else None
        if d.get("truncated") if isinstance(d, dict) else True:
            raise _Lesefehler(f"{pfad}: Dateibaum abgeschnitten")  # sonst würde die größte Datei unterschätzt
        if not isinstance(baum, list) or not all(isinstance(x, dict) and isinstance(x.get("size", 0), (int, float)) for x in baum):
            raise _Lesefehler(f"{pfad}: unerwartete Antwort")
        if max((x.get("size", 0) for x in baum), default=0) > GRENZE_DATEI:
            b("größte Datei über 90 MB (Teilung kaputt)", eilt=True)
    except _Lesefehler as e:
        fehler.append(str(e))
    minuten = sum(_minuten(l, j) for l, j in monat)
    if minuten >= GRENZE_MINUTEN:
        b(f"Actions-Minuten im Monat ca. {minuten} von 2000", eilt=True)
    return out


def _untergrenze(api, repo, jetzt, fehler, gefunden):
    """Q759: Start des letzten erfolgreichen eigenen Wächterlaufs (ohne den laufenden). Nur Erfolg zählt,
    damit nach Absturz/Lesefehler neu geprüft wird: lieber doppelt als Lücke."""
    ab = jetzt - FENSTER
    try:
        eigen = os.environ.get("GITHUB_RUN_ID")
        frueher = [_zeit(l, "run_started_at" if l.get("run_started_at") else "created_at")
                   # weiter als die 7-Tage-Grenze unten, sonst fiele eine längere Pause still auf 24 h zurück
                   for l in api.laeufe(repo, "waechter.yml", jetzt - timedelta(days=35))
                   if l.get("conclusion") == "success" and str(l.get("id")) != eigen]
        ab = max(frueher, default=ab)
    except _Lesefehler as e:
        fehler.append(str(e))
    if ab < jetzt - timedelta(days=7):
        ab = jetzt - timedelta(days=7)
        gefunden.append({"art": "waechter", "lauf": "Wächter", "text": "Wächter lief seit über 7 Tagen nicht erfolgreich",
                         "nachstarten": False, "eilt": True})
    return ab


GRENZE_PROBE_MS = 1000  # Plan Ladezeit L4: gesund ~50 ms, im Swap 4-48 s
GRENZE_DB_BYTES = 470_000_000  # Supabase zählt alle Datenbanken gegen 500 MB; 470, weil nach dem Platzwart (Task 13) 450–470 MB Dateigröße Normalbetrieb sind (Kürzen senkt „belegt“, nicht sofort die Datei)
GRENZE_VORRAT_S = 3 * 3600  # Facetten-Vorrat wird stündlich aufgefrischt
GRENZE_LAUF_MIN = 240  # P201: Täglicher Lauf; 80 % von run.LAUF_BUDGET_MIN
GRENZE_DB_ANFRAGEN = 30_000  # P201: ein normaler Lauf braucht rund 10.000; eine Abfrage je Zeile fällt damit am ersten Tag auf
GRENZE_NEU_OHNE_BELEG = 150  # Q1134: im Lauf nur ohne Ortsbeleg behaltene Stellen (27.–30.12.2026: 906, 673, 690, 168); mehr = eine Quelle liefert keinen Ort
GRENZE_OHNE_LAND = 1000  # Q1134: danach noch offen ohne Land (30.12.2026: 2.196)
SUPABASE_TIMEOUT = 20  # Wächter-seitig: ein statement_timeout in der Funktion begrenzt die laufende Anweisung nicht


def _zahl(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _laufwerte(get):
    """P201: Laufzeit, Zeitfrist und Datenbank-Anfragen des letzten beendeten Täglichen Laufs. Warnt, bevor die Zeit ausgeht; nur ins
    Protokoll (kein `eilt`), das Claude zu Sitzungsbeginn liest. Nur Zahlen und Phasennamen, das Protokoll ist öffentlich."""
    def b(text, datum=""):
        return [{"art": "laufwerte", "lauf": f"Täglicher Lauf {datum}".strip(), "text": text, "nachstarten": False}]

    url, key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not key:
        return []  # meldet schon _gesundheit
    try:
        r = get(f"{url}/rest/v1/laeufe", headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=SUPABASE_TIMEOUT, allow_redirects=False,
                params={"select": "datum,laufzeit:bericht->laufzeit_min,frist:bericht->frist,anfragen:bericht->db_anfragen,phasen:bericht->phasen_min,ausland:bericht->ausland",
                        "bericht->frist": "not.is.null",  # fehlt im Zwischenbericht: läuft der Lauf noch, zählt der vorige
                        "order": "id.desc", "limit": 1})
        if r.status_code != 200:
            return b(f"Werte des letzten Laufs nicht lesbar (HTTP {r.status_code})")
        zeilen = r.json()
        if zeilen == []:
            return []
        z, out = zeilen[0], []
        if (z["laufzeit"] or 0) >= GRENZE_LAUF_MIN:
            phasen = ", ".join(f"{k} {v}" for k, v in (z["phasen"] or {}).items())
            out += b(f"{z['laufzeit']} min (Grenze {GRENZE_LAUF_MIN} min{'; ' + phasen if phasen else ''})", z["datum"])
        if (z["anfragen"] or 0) > GRENZE_DB_ANFRAGEN:
            out += b(f"{z['anfragen']} Datenbank-Anfragen (Grenze {GRENZE_DB_ANFRAGEN}): vermutlich eine Abfrage je Zeile", z["datum"])
        if z["frist"]:
            out += b("Zeitfrist erreicht: " + ", ".join(z["frist"]), z["datum"])
        o = z.get("ausland") or {}  # fehlt in Berichten bis 30.12.2026
        if o.get("bremse"):
            out += b(f"Bremse im Ortsfilter: {o['bremse']} Auslandsstellen auf einmal erkannt, keine geschlossen", z["datum"])
        if o.get("neu_ohne_beleg", 0) > GRENZE_NEU_OHNE_BELEG:
            out += b(f"{o['neu_ohne_beleg']} Stellen nur ohne Ortsbeleg behalten (Grenze {GRENZE_NEU_OHNE_BELEG})", z["datum"])
        if o.get("ohne_land", 0) > GRENZE_OHNE_LAND:
            out += b(f"{o['ohne_land']} offene Stellen ohne Land (Grenze {GRENZE_OHNE_LAND})", z["datum"])
        return out
    except Exception as e:
        return b(f"Werte des letzten Laufs nicht lesbar ({kurzfehler(e)})")


def _gesundheit(post):
    """Frühwarnung (Plan Ladezeit L4): RPC db_gesundheit() lesen. Befunde nur Telegram (art gesundheit), nie rot:
    ein dauerhaft zu großer Stand würde sonst das Wächterfenster (Q759) aufblähen und alte Läufe täglich neu melden."""
    def b(text):
        return [{"art": "gesundheit", "lauf": "Datenbank", "text": text, "nachstarten": False, "eilt": True}]

    url, key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not key:
        return b("Frühwarnung inaktiv: Supabase-Secrets fehlen im Wächter-Workflow")
    try:
        r = post(f"{url}/rest/v1/rpc/db_gesundheit", headers={"apikey": key, "Authorization": f"Bearer {key}"},
                 json={}, timeout=SUPABASE_TIMEOUT, allow_redirects=False)
    except requests.Timeout:
        return b(f"Probelauf: Zeitüberschreitung nach {SUPABASE_TIMEOUT} s (Datenbank sehr langsam oder nicht erreichbar)")
    except Exception as e:
        return b(f"Frühwarnung: Supabase nicht erreichbar ({kurzfehler(e)})")
    try:
        d = r.json()
    except Exception:
        d = None
    code = d.get("code") if isinstance(d, dict) else None
    if r.status_code == 404 and code in (None, "PGRST202"):  # 42P01/42883 kommen auch als 404, aber 057 ist dann eingespielt
        return b("Frühwarnung inaktiv: 057 nicht eingespielt (Funktion db_gesundheit fehlt)")
    if code == "57014":
        return b("Probelauf abgebrochen (Datenbank-Zeitgrenze 57014, Datenbank sehr langsam)")
    if r.status_code != 200:
        return b(f"Frühwarnung: Supabase antwortet HTTP {r.status_code} {_code(code) or ''}".rstrip())
    if not isinstance(d, dict) or not _zahl(d.get("probe_ms")):
        return b("Frühwarnung: unerwartete Antwort von db_gesundheit()")
    out = []
    if d["probe_ms"] > GRENZE_PROBE_MS:
        out += b(f"Probelauf {d['probe_ms']:.0f} ms (Grenze {GRENZE_PROBE_MS} ms): Puffer wohl im Swap, Stellenseite droht langsam zu werden")
    summe = d.get("db_summe_bytes")
    if not _zahl(summe):
        out += b("Summe aller Datenbanken nicht lesbar (Recht fehlt?)")
    elif summe > GRENZE_DB_BYTES:
        out += b(f"Datenbanken zusammen {summe / 1e6:.0f} MB (Grenze {GRENZE_DB_BYTES // 1_000_000} MB von 500 MB)")
    alter = d.get("vorrat_alter_s")
    if not _zahl(alter):
        out += b("Facetten-Vorrat leer")
    elif alter > GRENZE_VORRAT_S:
        out += b(f"Facetten-Vorrat {alter / 3600:.1f} h alt (Grenze {GRENZE_VORRAT_S // 3600} h): stündliche Auffrischung läuft nicht")
    return out


def main(argv=None, get=requests.get, post=requests.post, senden=telegram.sende, jetzt=None):
    """Jeder Absturz und jeder gescheiterte Versand endet rot, damit nichts still verloren geht."""
    try:
        return _main(argv, get, post, senden, jetzt)
    except (Exception, SystemExit) as e:
        if isinstance(e, SystemExit) and e.code in (0, None):
            raise
        text = f"Wächter abgestürzt ({kurzfehler(e)})"
        print(text)
        try:
            senden(text)
        except Exception:
            pass
        return 1


def _main(argv, get, post, senden, jetzt):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--workflows", required=True)
    ap.add_argument("--art", choices=("oeffentlich", "privat"), required=True)
    ap.add_argument("--partner")
    ap.add_argument("--wochenbericht", action="store_true")
    ap.add_argument("--db-gesundheit", action="store_true")  # Frühwarnung, braucht die Supabase-Secrets
    a = ap.parse_args(argv)
    jetzt = jetzt or datetime.now(UTC)
    api = _Api(get, post)
    praefix = "privat/" if a.art == "privat" else ""
    steckbriefe = lauf_steckbrief.lade()
    plaene, laeufe, serie, monat, fehler, extra, vorab = {}, {}, {}, [], [], [], []
    ab = _untergrenze(api, a.repo, jetzt, fehler, vorab)
    beginn = jetzt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    for f in sorted(Path(a.workflows).glob("*.yml")):
        key = praefix + f.stem
        crons = lauf_steckbrief.zeitplaene(f)
        if a.art == "privat":
            try:
                monat.append((api.laeufe(a.repo, f.name, beginn), len(lauf_steckbrief._workflow(f).get("jobs") or {})))
            except _Lesefehler as e:
                fehler.append(str(e))
            if (steckbriefe.get(key) or {}).get("repo") != "privat":
                extra.append({"art": "steckbrief", "lauf": key, "text": "kein Steckbrief", "nachstarten": False})
        if not crons:
            continue
        try:
            laeufe[key] = api.laeufe(a.repo, f.name, ab - TOLERANZ - LAUFZEIT)
            plaene[key] = crons
            if (steckbriefe.get(key) or {}).get("umgebaut"):
                serie[key] = _serie(api, a.repo, laeufe[key])
        except _Lesefehler as e:
            fehler.append(str(e))
            plaene.pop(key, None)
            laeufe.pop(key, None)
    gefunden = vorab + befunde(jetzt, plaene, laeufe, steckbriefe, serie, ab)
    if a.db_gesundheit:
        gefunden += _gesundheit(post) + _laufwerte(get)
    if a.art == "privat":
        gefunden += _grenzen(api, a.repo, monat, fehler)
        if a.partner:
            try:
                if not api.laeufe(a.partner, "waechter.yml", jetzt - PARTNER_FENSTER, offen=True):
                    gefunden.append({"art": "partner", "lauf": "Partner-Wächter", "text": "kein Lauf in 26 h", "nachstarten": False,
                                     "eilt": True})
            except _Lesefehler as e:
                fehler.append(str(e))
        gefunden += [b for b in extra if not any(g["art"] == "steckbrief" and g["lauf"] == b["lauf"] for g in gefunden)]
    for b in gefunden:
        gelungen = False
        if b["nachstarten"]:
            code = api.nachstart(a.repo, b["lauf"].split("/")[-1] + ".yml")
            gelungen = code == 204
            b["text"] += " - nachgestartet" if gelungen else f" - Nachstart fehlgeschlagen (HTTP {code})"
        # E1a: Backup rot, abgebrochen oder ganz ohne Lauf und nicht nachgestartet
        if b["lauf"] in BACKUP and (b["art"] in ("rot", "abgebrochen") or ", kein Lauf" in b["text"] and not gelungen):
            b["eilt"] = True
    teile = []
    if a.wochenbericht and jetzt.weekday() == 6:
        try:
            ab = (jetzt - timedelta(days=6)).replace(hour=0, minute=0, second=0, microsecond=0)
            tage = {_zeit(l).date() for l in api.laeufe(a.repo, "waechter.yml", ab)}
            teile.append(f"Wächter privat: {len(tage)} von 7 Tagen kontrolliert, heute {len(gefunden)} Befunde")
        except _Lesefehler as e:
            fehler.append(str(e))
    if fehler:
        teile.append(f"Wächter konnte Läufe nicht lesen ({'; '.join(sorted(set(fehler)))})")
    if nachricht(gefunden, a.repo):
        teile.append(nachricht(gefunden, a.repo))
    if teile:
        print("\n".join(teile))  # nur Workflow-Namen, Zeiten, Lauf-IDs, HTTP-Codes, Datenbank-Kennzahlen
    # E1: Telegram nur, wenn du handeln musst (Datenverlust, Schlüssel abgelaufen, Grenze, Wächter fehlt)
    zugang = sorted({f for f in fehler if "HTTP 401" in f or "HTTP 403" in f})
    eilig = nachricht([b for b in gefunden if b.get("eilt")], a.repo)
    alarm = [f"Wächter ({a.repo}): Zugang abgelehnt, Schlüssel prüfen ({'; '.join(zugang)})"] if zugang else []
    alarm += [eilig] if eilig else []
    if alarm and not senden("\n".join(alarm)):
        return 1
    # rot auch bei jedem Lesefehler: sonst gilt der Durchgang als Erfolg und Q759 prüft die Lücke nie nach.
    # „Wächter fehlt“ (art waechter) und Frühwarnung (art gesundheit) nur Telegram: ein grüner Durchgang behebt genau das, rot hielte die Meldung bis 35 Tage am Leben.
    rot = zugang or any(b.get("eilt") and b["art"] not in ("waechter", "gesundheit") for b in gefunden)
    return 1 if fehler or rot else 0


if __name__ == "__main__":
    raise SystemExit(main())
