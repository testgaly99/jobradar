"""Steckbrief aller Läufe (docs/laeufe.yml): Lader und Prüfung gegen die Workflow-Dateien."""
from pathlib import Path

import yaml

PUFFER_MIN = 15
REAKTIONEN = {"wiederholen", "teilweise", "handlungsbedarf"}
PFLICHTFELDER = ("dienste", "grenzen", "mindestergebnis", "fortsetzung", "speichern_schritte")


def lade(pfad="docs/laeufe.yml"):
    return yaml.safe_load(Path(pfad).read_text(encoding="utf-8"))


def _workflow(datei):
    return yaml.safe_load(Path(datei).read_text(encoding="utf-8"))


def zeitplaene(workflow_datei):
    wf = _workflow(workflow_datei)
    on = wf.get("on", wf.get(True)) or {}  # YAML 1.1 liest den Schlüssel „on“ als True
    return [s["cron"] for s in (on.get("schedule") or [])] if isinstance(on, dict) else []


def job_minuten(workflow_datei):
    zeiten = [j["timeout-minutes"] for j in (_workflow(workflow_datei).get("jobs") or {}).values() if "timeout-minutes" in j]
    return max(zeiten) if zeiten else 360  # GitHub-Vorgabe


def _schritte(workflow_datei):
    return [s for j in (_workflow(workflow_datei).get("jobs") or {}).values() for s in (j.get("steps") or [])]


def _pruefe_umgebaut(name, e, datei, tests_ordner):
    # speichern_schritte: [] heißt „nichts zu speichern“, muss aber ausdrücklich dastehen
    fehlt = [f"{name}: {f} fehlt" for f in PFLICHTFELDER if not e.get(f) and not (f == "speichern_schritte" and e.get(f) == [])]
    if not isinstance(e.get("grenzen"), dict) or not isinstance(e["grenzen"].get("budget_min"), int):
        fehlt.append(f"{name}: grenzen.budget_min fehlt")
    if fehlt:
        return fehlt
    maengel = []
    zeit = job_minuten(datei)
    budget = e["grenzen"]["budget_min"]
    if budget + PUFFER_MIN > zeit:
        maengel.append(f"{name}: budget_min {budget} + {PUFFER_MIN} > Zeitgrenze {zeit}")
    tests = "\n".join(p.read_text(encoding="utf-8") for p in tests_ordner.glob("*.py")) if tests_ordner else None
    for dienst, faelle in e["dienste"].items():
        for fall, reaktion in faelle.items():
            if reaktion not in REAKTIONEN:
                maengel.append(f"{name}: {dienst}/{fall} Reaktion {reaktion} unbekannt")
            if tests is not None and f'# ausfall("{dienst}", "{fall}")' not in tests:
                maengel.append(f'{name}: kein Test für ausfall("{dienst}", "{fall}")')
    schritte = {s.get("name"): s for s in _schritte(datei)}
    for n in e["speichern_schritte"]:
        if n not in schritte:
            maengel.append(f"{name}: Schritt {n} fehlt")
        elif "always()" not in str(schritte[n].get("if", "")):
            maengel.append(f"{name}: Schritt {n} läuft nicht nach Fehlern")
    return maengel


def pruefe(steckbriefe, workflow_ordner, repo, tests_ordner):
    """Mängel als Liste (leer = in Ordnung). Einträge anderer Repos: nur das Format."""
    maengel = []
    for name, e in steckbriefe.items():
        if e.get("repo") not in ("oeffentlich", "privat"):
            maengel.append(f"{name}: repo fehlt oder unbekannt")
        if e.get("nachstart", "ja") not in ("ja", "melden"):
            maengel.append(f"{name}: nachstart unbekannt")
        if e.get("repo") != repo:
            continue
        datei = Path(workflow_ordner) / f"{name}.yml"
        if not datei.exists():
            maengel.append(f"{name}: Workflow-Datei fehlt")
        elif e.get("umgebaut"):
            maengel += _pruefe_umgebaut(name, e, datei, Path(tests_ordner) if tests_ordner else None)
    for datei in sorted(Path(workflow_ordner).glob("*.yml")):
        if datei.stem not in steckbriefe:
            maengel.append(f"{datei.stem}: Steckbrief fehlt")
    return maengel
