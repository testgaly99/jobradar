"""Wächter: prüft GitHub-Actions-Läufe gegen den Steckbrief (reine Logik, kein Netz, alle Zeiten UTC)."""
from datetime import UTC, datetime, timedelta

TOLERANZ = timedelta(hours=3)  # GitHub startet Zeitpläne oft Stunden zu spät
FENSTER = timedelta(hours=24)
SERIE = 3  # so viele Teilergebnisse in Folge = Handlungsbedarf
BOT = "github-actions[bot]"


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


def _zeit(lauf):
    return datetime.fromisoformat(lauf["created_at"].replace("Z", "+00:00"))


def _ausgeblieben(jetzt, crons, laeufe, nachstart):
    erwartet = sorted({t for c in crons for t in cron_zeitpunkte(c, jetzt - FENSTER - TOLERANZ, jetzt - TOLERANZ)})
    geplant = sorted(_zeit(l) for l in laeufe if l.get("event") == "schedule")
    befunde = []
    offen = nachstart == "ja"  # höchstens ein Nachstart je Workflow und Durchgang
    for t in erwartet:
        # jeder Lauf zählt nur für einen Zeitpunkt (Mehrfach-Crons)
        passend = next((z for z in geplant if t <= z <= t + TOLERANZ), None)
        if passend is not None:
            geplant.remove(passend)
            continue
        schon = any(l.get("event") == "workflow_dispatch" and (l.get("actor") or {}).get("login") == BOT
                    and _zeit(l) > t for l in laeufe)
        start = offen and not schon
        offen = offen and not start
        befunde.append({"art": "ausgeblieben", "lauf": None, "text": f"geplant {t:%H:%M} UTC, kein Lauf",
                        "nachstarten": start})
    return befunde


def befunde(jetzt, plaene, laeufe, steckbriefe, teilweise_serie):
    out = []
    for name in sorted(set(plaene) | set(laeufe)):
        sb = steckbriefe.get(name)
        if sb is None:
            out.append({"art": "steckbrief", "lauf": name, "text": "kein Steckbrief", "nachstarten": False})
            continue
        liste = laeufe.get(name, [])
        for b in _ausgeblieben(jetzt, plaene.get(name, []), liste, sb.get("nachstart", "ja")):
            out.append({**b, "lauf": name})
        for l in liste:
            if l.get("event") not in ("schedule", "workflow_dispatch") or _zeit(l) < jetzt - FENSTER:
                continue
            c = l.get("conclusion")
            if c == "cancelled":
                out.append({"art": "abgebrochen", "lauf": name, "text": f"Lauf {l.get('id')} abgebrochen", "nachstarten": False})
            elif c in ("failure", "timed_out") and not sb.get("umgebaut"):
                out.append({"art": "rot", "lauf": name, "text": f"Lauf {l.get('id')} rot ({c})", "nachstarten": False})
    for name, n in sorted(teilweise_serie.items()):
        if n >= SERIE:
            out.append({"art": "teilweise_serie", "lauf": name, "text": f"{n}x Teilergebnis in Folge", "nachstarten": False})
    return out


def nachricht(befunde, repo):
    if not befunde:
        return None
    return f"Wächter ({repo}): {len(befunde)} Befund(e)" + "".join(f"\n- {b['lauf']}: {b['text']}" for b in befunde)
