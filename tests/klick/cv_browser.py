"""Klicktest 6b: CV-Abgleich im Browser (Q355-Q361). Wegwerf-Konto ohne Admin, künstlicher CV (PDF), künstliche Stelle.
Aufruf: py tests/klick/cv_browser.py <Ordner web>  (Dev-Server auf localhost:3003 läuft). Räumt in finally auf.
Nicht getestet: Admin-Farben (Wegwerf-Konto kann nicht Admin werden) und Chrome-KI-Download (headless Chrome hat kein Gemini Nano)."""
import json, re, sys, tempfile, time, uuid, urllib.request, urllib.error, urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scraper.anforderungen import zerlege, pruefsumme  # gleiche Regeln wie der Nachtlauf, keine neue Abhängigkeit

WEB = Path(sys.argv[1]); BASE = "http://localhost:3003"
ENV = dict(z.split("=", 1) for z in (WEB / ".env.local").read_text(encoding="utf-8").splitlines() if "=" in z and not z.startswith("#"))
URL = ENV["NEXT_PUBLIC_SUPABASE_URL"].strip().strip('"'); SK = ENV["SUPABASE_SERVICE_KEY"].strip().strip('"')
AK = ENV["NEXT_PUBLIC_SUPABASE_ANON_KEY"].strip().strip('"')
q = urllib.parse.quote
BEISPIEL = json.loads((ROOT / "docs/beispiele/cv-abgleich.json").read_text(encoding="utf-8"))
FASSUNG = json.loads((WEB / "lib/cv-einwilligung.json").read_text(encoding="utf-8"))["browser"]["fassung"]


def http(m, p, d=None):
    r = urllib.request.Request(URL + p, method=m, headers={"apikey": SK, "Authorization": f"Bearer {SK}", "Content-Type": "application/json", "Prefer": "return=representation"},
                               data=json.dumps(d).encode() if d is not None else None)
    try:
        with urllib.request.urlopen(r) as a:
            t = a.read(); return a.status, (json.loads(t) if t else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:200]


ok = []
def pruefe(n, w, info=None): ok.append(bool(w)); print(("OK   " if w else "FEHL ") + n + ("" if w or info is None else f"  [{info}]"), flush=True)


def warte(f, sek):
    ende = time.time() + sek
    while time.time() < ende:
        w = f()
        if w: return w
        time.sleep(3)
    return None


def zeilen(pfad):  # Antwortzeilen als Liste ([] bei Fehler oder leer)
    s, r = http("GET", pfad)
    return r if s == 200 and isinstance(r, list) else []


ts = int(time.time())
mail, pw = f"klicktest-cv-{ts}@example.com", str(uuid.uuid4())
uid = http("POST", "/auth/v1/admin/users", {"email": mail, "password": pw, "email_confirm": True})[1]["id"]
job_id = f"klicktest-cv-{ts}"
tmp = tempfile.TemporaryDirectory()
try:
    # Firma aus Sicht eines Gasts (öffentlicher Schlüssel, RLS): sicher öffentlich, also für das Wegwerf-Konto sichtbar
    with urllib.request.urlopen(urllib.request.Request(URL + "/rest/v1/jobs?select=unternehmen&status=eq.offen&limit=1", headers={"apikey": AK, "Authorization": f"Bearer {AK}"})) as a:
        firma = json.loads(a.read())[0]["unternehmen"]
    # Künstliche Stelle mit Anforderungsliste (so, wie der Nachtlauf sie aus den Abschnitten bildet)
    abschnitte = [{"titel": "Aufgaben", "punkte": ["Datenanalysen erstellen und fachübergreifende Projekte koordinieren."]},
                  {"titel": "Anforderungen", "punkte": [a["anzeigenpassage"]["zitat"] for a in BEISPIEL["anforderungen"]]}]
    liste = zerlege(abschnitte)
    s, r = http("POST", "/rest/v1/jobs", {"id": job_id, "unternehmen": firma, "titel": "Klicktest CV-Abgleich", "url": f"https://example.com/{job_id}", "text": BEISPIEL["anzeige"]["text"],
                                          "abschnitte": abschnitte, "anforderungsliste": liste, "anforderungs_hash": pruefsumme(liste),
                                          "status": "offen", "sichtbar": True, "erstmals_gesehen": "2026-11-01", "zuletzt_gesehen": "2026-11-26"})
    pruefe("Künstliche Stelle mit 6 Anforderungen angelegt", s in (200, 201) and len(liste) == 6, r if s not in (200, 201) else len(liste))

    # Künstlicher CV als PDF (Version "kombiniert" aus dem Beispiel), von Chrome selbst gedruckt
    cv = next(c for c in BEISPIEL["cv_versionen"] if c["id"] == "cv-kombiniert")
    pdf = Path(tmp.name) / "klicktest-cv.pdf"
    html = "<pre style='font:14px sans-serif;white-space:pre-wrap'>" + cv["text"].replace("&", "&amp;").replace("<", "&lt;") + "</pre>"

    with sync_playwright() as p:
        br = p.chromium.launch(channel="chrome", headless=True)
        kontext = br.new_context(viewport={"width": 1280, "height": 900})
        seite = kontext.new_page(); seite.set_content(html); seite.pdf(path=str(pdf)); seite.close()
        pruefe("Künstlicher CV als PDF erzeugt", pdf.exists() and pdf.stat().st_size > 500)
        pg = kontext.new_page()
        pg.goto(BASE + "/login", timeout=240000)
        pg.get_by_label("E-Mail").fill(mail); pg.get_by_label("Passwort").fill(pw)
        pg.get_by_role("button", name="Anmelden", exact=True).click()
        pg.wait_for_url(re.compile(r"/stellen"), timeout=180000); pg.wait_for_load_state("networkidle")

        # Einwilligung + Upload über die Oberfläche (Fassung des Browser-Wegs)
        pg.goto(BASE + "/unterlagen", timeout=180000); pg.wait_for_load_state("networkidle")
        pg.locator("input[name=einwilligung]").first.check()
        pg.locator("input[name=name]").fill("Klicktest CV")
        pg.locator("input[name=datei]").set_input_files(str(pdf))
        pg.get_by_role("button", name="Hochladen", exact=True).click()
        zeile = warte(lambda: zeilen(f"/rest/v1/cv_texte?select=text,herkunft&owner_id=eq.{uid}"), 90)
        pruefe("CV-Text in der Datenbank (ausgelesen, mit SQL-Zeile)", bool(zeile) and zeile[0]["herkunft"] == "ausgelesen" and "SQL" in zeile[0]["text"], zeile)
        ew = zeilen(f"/rest/v1/cv_einwilligung?select=fassung&owner_id=eq.{uid}")
        pruefe("Einwilligung mit aktueller Browser-Fassung gespeichert", ew == [{"fassung": FASSUNG}], ew)

        # Stelle öffnen: Abgleich läuft im Browser (Modell kommt von der eigenen Seite, kann dauern)
        pg.goto(BASE + f"/stellen/{job_id}", timeout=180000)
        gesehen = False
        try:
            pg.get_by_text("Wird abgeglichen").wait_for(timeout=30000); gesehen = True
        except Exception:
            pass
        erg = warte(lambda: zeilen(f"/rest/v1/cv_ergebnisse?select=weg,job_id&owner_id=eq.{uid}&job_id=eq.{q(job_id)}"), 240)
        pruefe("„Wird abgeglichen …“ gesehen oder Ergebnis schon da", gesehen or bool(erg))
        pruefe("Ergebniszeile mit weg='browser'", bool(erg) and erg[0]["weg"] == "browser", erg)
        pg.reload(timeout=180000); pg.wait_for_load_state("networkidle")
        marken = pg.locator(".cv-marke")
        pruefe("Nach Neuladen: Markierungen sichtbar", marken.count() >= 1, marken.count())
        pruefe("Jede Markierung hat ein Wort (nicht nur Farbe)", all(marken.nth(i).inner_text().strip() for i in range(marken.count())))
        pruefe("Kein Rot ohne Chrome-Modell (Nicht-Admin)", pg.locator(".cv-marke.cv-rot").count() == 0, pg.locator(".cv-marke.cv-rot").count())
        if marken.count():
            marken.first.click()
            pruefe("Klick auf Markierung zeigt Beleg oder Begründung", pg.locator(".cv-beleg").count() == 1)
        # Chrome-KI nie anklicken (Download); nur prüfen, dass ohne Modell kein Knopf angeboten wird
        stufe = pg.evaluate("async () => (typeof LanguageModel === 'undefined') ? 'fehlt' : await LanguageModel.availability().catch(() => 'fehler')")
        print(f"INFO Chrome-KI-Status im Testbrowser: {stufe}", flush=True)
        if stufe in ("fehlt", "unavailable", "fehler"):
            pruefe("Ohne Chrome-Modell: kein Chrome-KI-Knopf", pg.get_by_role("button", name=re.compile("Chrome-KI einmalig laden")).count() == 0)
        br.close()
finally:
    # Aufräumen: jeder Schritt einzeln abgesichert (http() fängt nur HTTPError; URLError/Zeitüberschreitung dürfen die übrigen Schritte nicht überspringen).
    # Das Löschen des Kontos kommt zuletzt, wird aber immer versucht. Gemeldet werden nur Schrittnamen, keine Daten oder Schlüssel.
    probleme = []

    def schritt(name, f):
        try:
            r = f()
        except Exception:
            probleme.append(name); return None
        if isinstance(r, tuple) and r[0] not in (200, 201, 204, 404):
            probleme.append(name)
        return r

    for tabelle in ("applications", "cv_ergebnisse"):
        schritt(tabelle, lambda t=tabelle: http("DELETE", f"/rest/v1/{t}?owner_id=eq.{uid}"))
    schritt("jobs", lambda: http("DELETE", f"/rest/v1/jobs?id=eq.{q(job_id)}"))  # Die künstliche Stelle ist bis hier kurz auch für Gäste der Live-Seite sichtbar (Firma echt, example.com-Link).

    def dateien_loeschen():
        s, dateien = http("POST", "/storage/v1/object/list/dokumente", {"prefix": uid, "limit": 100})
        namen = [f"{uid}/{d['name']}" for d in dateien] if s == 200 and isinstance(dateien, list) else []
        return http("DELETE", "/storage/v1/object/dokumente", {"prefixes": namen}) if namen else (200, None)
    schritt("dateien", dateien_loeschen)
    for tabelle in ("cv_profile", "cv_texte", "cv_einwilligung", "documents"):
        schritt(tabelle, lambda t=tabelle: http("DELETE", f"/rest/v1/{t}?owner_id=eq.{uid}"))
    schritt("konto", lambda: http("DELETE", f"/auth/v1/admin/users/{uid}"))

    def pruefen():  # nach dem Löschen: nichts darf übrig sein
        s2, rest_dateien = http("POST", "/storage/v1/object/list/dokumente", {"prefix": uid, "limit": 100})
        if rest_dateien != []: probleme.append("rest_dateien")
        for t, c, w in [("jobs", "id", job_id), ("documents", "owner_id", uid), ("cv_texte", "owner_id", uid), ("cv_profile", "owner_id", uid),
                        ("cv_ergebnisse", "owner_id", uid), ("applications", "owner_id", uid)]:
            if http("GET", f"/rest/v1/{t}?select=*&{c}=eq.{q(w)}")[1] != []: probleme.append("rest_" + t)
        if http("GET", f"/auth/v1/admin/users/{uid}")[0] != 404: probleme.append("rest_konto")
    schritt("pruefung", pruefen)
    print("Aufgeräumt:", "ja" if not probleme else "PRÜFEN " + ", ".join(sorted(set(probleme))))
    try:
        tmp.cleanup()
    except Exception:
        pass
print(f"{sum(ok)}/{len(ok)}")
