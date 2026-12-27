"""Liste erlaubter Adressen (/admin/nutzer) und Anmeldeseite bei geschlossener Registrierung, nur synthetische Antworten."""
import json
from playwright.sync_api import expect


def pruefe_adressen(browser, width, context, session, base, log):
    start = len(log.read_text(encoding="utf-8").splitlines())
    modus = f"adressen-{width}"
    adresse = "freund@example.com"

    ctx = context(browser, width)
    session(ctx, modus)
    p = ctx.new_page()
    zusagen = []
    p.on("dialog", lambda d: (zusagen.append(d.message), d.accept() if d.message.startswith(adresse) and len(zusagen) > 1 else d.dismiss()))
    p.goto(base + "/admin/nutzer")
    expect(p.get_by_text("Neuanmeldung: nur erlaubte Adressen", exact=True)).to_be_visible()
    expect(p.get_by_role("cell", name=adresse, exact=True)).to_have_count(0)
    p.wait_for_load_state("networkidle")  # Formular erst nach Hydration absenden (Server-Aktion, Rückfrage)

    def erlauben():
        p.get_by_label("E-Mail-Adresse des Google-Kontos", exact=True).fill(adresse)
        p.get_by_role("button", name="Erlauben", exact=True).click()

    erlauben()
    zeile = p.get_by_role("row").filter(has_text=adresse)
    expect(zeile.get_by_role("cell", name=adresse, exact=True)).to_be_visible()
    expect(zeile).to_contain_text("noch nicht angemeldet")
    p.wait_for_load_state("networkidle")
    erlauben()
    expect(p.get_by_role("alert").filter(has_text="Diese Adresse ist schon erlaubt.")).to_be_visible()
    expect(p.get_by_role("cell", name=adresse, exact=True)).to_have_count(1)
    p.wait_for_load_state("networkidle")
    # I1: ohne JavaScript (vor der Hydration) darf „Entfernen“ nicht absendbar sein, sonst löscht es ohne Rückfrage.
    roh = browser.new_context(viewport={"width": width, "height": 900}, java_script_enabled=False)
    roh.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base + "/") else r.abort())
    session(roh, modus)
    rohseite = roh.new_page()
    rohseite.goto(base + "/admin/nutzer")
    expect(rohseite.get_by_role("row").filter(has_text=adresse).get_by_role("button", name="Entfernen", exact=True)).to_be_disabled()
    roh.close()
    # Erst „Abbrechen“ in der Rückfrage: nichts passiert; dann bestätigen: Adresse verschwindet.
    zeile = p.get_by_role("row").filter(has_text=adresse)
    zeile.get_by_role("button", name="Entfernen", exact=True).click()
    expect(p.get_by_role("cell", name=adresse, exact=True)).to_have_count(1)
    zeile.get_by_role("button", name="Entfernen", exact=True).click()
    expect(p.get_by_role("cell", name=adresse, exact=True)).to_have_count(0)
    assert zusagen == [f"{adresse} aus der Liste entfernen?"] * 2, zusagen
    p.wait_for_function("document.documentElement.scrollWidth <= innerWidth", timeout=5000)  # kein Überlauf; direkt nach dem Löschen baut sich die Seite noch auf
    ctx.close()
    eintraege = [json.loads(z) for z in log.read_text(encoding="utf-8").splitlines()[start:]]
    schreiben = [(r["methode"], r["email"]) for r in eintraege if r.get("ereignis") == "adressen" and r["mode"] == modus and r["methode"] != "GET"]
    assert schreiben == [("POST", adresse), ("POST", adresse), ("DELETE", adresse)], schreiben

    # Anmeldeseite: bei geschlossener Registrierung kein „Registrieren“; offen als Gegenprobe vorhanden.
    for offen in [False, True]:
        gast = context(browser, width)
        gast.offline_registrierung_offen = offen
        g = gast.new_page()
        with g.expect_response(lambda r: "registrierung_offen" in r.url):
            g.goto(base + "/login")
        expect(g.get_by_role("button", name="Passwort vergessen?", exact=True)).to_be_visible()
        if offen:
            expect(g.get_by_role("button", name="Registrieren", exact=True)).to_be_visible()
        else:
            g.wait_for_load_state("networkidle")
            expect(g.get_by_role("button", name="Registrieren", exact=True)).to_have_count(0)
        gast.close()
    print(f"OK {width}px: Adressen erlauben/doppelt/Entfernen mit Rückfrage, Anmeldung ohne „Registrieren“ bei geschlossener Registrierung", flush=True)
