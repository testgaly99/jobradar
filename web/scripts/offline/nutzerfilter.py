"""Phase-5-Filter am echten UI: ohne und mit Migration 033, alle Dienste antworten nur synthetisch."""
import json
import re
import time
from playwright.sync_api import expect


def pruefe_nutzerfilter(browser, width, context, session, base, log):
    start = len(log.read_text(encoding="utf-8").splitlines())
    uid = "00000000-0000-4000-8000-000000000001"

    def eintraege():
        return [json.loads(z) for z in log.read_text(encoding="utf-8").splitlines()[start:]]

    def warte_auf(tabelle, methode, mode):
        # Server-Aktionen laufen asynchron: kurz warten, bis die Anfrage im Protokoll steht.
        ende = time.time() + 30
        while time.time() < ende:
            treffer = [r for r in eintraege() if r.get("ereignis") == "033-tabelle" and r["mode"] == mode and r["tabelle"] == tabelle and r["methode"] == methode]
            if treffer:
                return treffer[-1]
            time.sleep(0.2)
        raise AssertionError(f"Keine {methode}-Anfrage an {tabelle}")

    def oeffnen(p):
        if width < 900:
            p.locator("details.filterblock > summary").click()

    def gruppe(p, name):
        g = p.locator("details.neue-gruppe").filter(has=p.get_by_text(name, exact=True))
        if g.get_attribute("open") is None:
            g.locator("summary").click()
        return g

    # A: Zustand direkt nach der Veröffentlichung, Migration 033 fehlt noch
    ctx = context(browser, width)
    session(ctx, f"filter-ohne033-{width}")
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(base + "/stellen")
    expect(p.locator("#stellenliste > li")).to_have_count(3)
    expect(p.locator("details.neue-gruppe")).to_have_count(0)
    expect(p.locator("details.stellen-menue")).to_have_count(0)
    expect(p.get_by_role("button", name="Suche speichern", exact=True)).to_have_count(0)
    p.goto(base + "/stellen?gehalt_min=70000")
    expect(p.locator("#stellenliste > li")).to_have_count(3)
    expect(p.get_by_role("status").filter(has_text="erst nach Migration 033")).to_be_visible()
    p.goto(base + "/konto")
    expect(p.get_by_text("gehen erst nach Migration 033", exact=False)).to_be_visible()
    expect(p.locator('a[href="/export/filter"]')).to_have_count(0)
    assert not fehler, fehler
    ctx.close()

    ctx = context(browser, width)
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(base + "/stellen?gehalt_min=70000&ohne_firma=Testfirma%20A")
    expect(p.locator("#stellenliste > li")).to_have_count(3)
    expect(p.locator("details.neue-gruppe")).to_have_count(0)
    expect(p.get_by_text("Migration 033", exact=False)).to_have_count(0)
    antwort = p.goto(base + "/konto")
    assert antwort is not None and antwort.status < 500, antwort and antwort.status
    assert not fehler, fehler
    ctx.close()
    print(f"OK {width}px: Filter ohne Migration 033 (angemeldet und Gast): Liste und Konto laden, keine neuen Filter")

    # B: mit Migration 033
    mode = f"filter-mit033-{width}"
    ctx = context(browser, width)
    session(ctx, mode)
    p = ctx.new_page()
    fehler = []
    p.on("pageerror", lambda e: fehler.append(str(e)))
    p.goto(base + "/stellen")
    expect(p.locator("#stellenliste > li")).to_have_count(3)
    karte = p.locator("#stellenliste > li").filter(has=p.get_by_role("heading", name="Datenanalyse", exact=True))
    expect(karte.locator(".kurz")).to_contain_text("Berlin +1 weiterer Ort")
    expect(karte.locator(".meta")).to_contain_text("Verdächtig:")
    expect(karte.locator(".meta")).not_to_contain_text("weiterer Ort")
    oeffnen(p)
    suchfeld = p.locator('input[name="q"]')
    suchfeld.fill("HR ")
    suchfeld.press("Enter")
    expect(p).to_have_url(re.compile(r"[?&]q=HR(?:\+|%20)(?:&|$)"))
    expect(p.locator("details.meine-suchen form.suche-speichern")).to_have_count(1)
    # Q895: jede gespeicherte Suche hat im Aufklapp-Feld einen eigenen Löschen-Knopf
    gespeichert = p.locator("details.meine-suchen li").count()
    assert gespeichert > 0 and p.locator("details.meine-suchen li form button", has_text="Löschen").count() == gespeichert
    expect(suchfeld).to_have_value("HR ")
    p.goto(base + "/stellen")
    oeffnen(p)
    # Speichern ist keine Stichwortsuche: geschlossen unter Filter, ohne Filter kein Namensfeld.
    suchen = p.locator("details.meine-suchen")
    expect(suchen).to_have_count(1)
    assert suchen.get_attribute("open") is None
    expect(p.locator("details.filterblock + details.meine-suchen")).to_have_count(1)
    expect(p.get_by_label("Name für diese Suche", exact=True)).to_have_count(0)
    p.goto(base + "/stellen?sort=groesse&seite=2")
    expect(p.get_by_label("Name für diese Suche", exact=True)).to_have_count(0)
    p.goto(base + "/stellen?q=Analyse")
    suchen = p.locator("details.meine-suchen")
    # loading.tsx: React blendet den gestreamten Inhalt erst ~300 ms nach dem Laden ein; vorher ist er versteckt und nicht fokussierbar.
    expect(suchen.locator("summary")).to_be_visible()
    expect(suchen.locator("form.suche-speichern")).to_have_count(1)
    expect(p.get_by_label("Name für diese Suche", exact=True)).to_be_hidden()
    suchen.locator("summary").focus()
    p.keyboard.press("Enter")
    expect(p.get_by_label("Name für diese Suche", exact=True)).to_be_visible()
    p.keyboard.press("Space")
    expect(p.get_by_label("Name für diese Suche", exact=True)).to_be_hidden()
    p.goto(base + "/stellen")
    oeffnen(p)
    expect(p.locator("details.neue-gruppe")).to_have_count(4)
    for name in ["Unternehmen", "Rolle", "Gehalt & Vertrag", "Qualität"]:
        expect(p.locator("details.neue-gruppe > summary").filter(has_text=name)).to_be_visible()
    gruppe(p, "Qualität").get_by_label("Vermittler ausblenden", exact=True).check()
    expect(p).to_have_url(re.compile(r"ohne_vermittler=1"))
    expect(p.locator("#stellenliste > li")).to_have_count(3)
    assert any(r.get("ereignis") == "033-stellen" and "f_vermittler" in r["suche"] for r in eintraege())
    # Zahlenfeld: erst beim Verlassen genau eine Navigation
    gruppe(p, "Gehalt & Vertrag")
    urls = []
    p.on("framenavigated", lambda f: urls.append(f.url))
    feld = p.get_by_label("Mindestgehalt (Jahresbrutto, €)", exact=True)
    feld.fill("70000")
    p.wait_for_timeout(500)
    assert not urls, urls
    feld.blur()
    expect(p).to_have_url(re.compile(r"gehalt_min=70000"))
    p.wait_for_timeout(500)
    assert len([u for u in urls if "gehalt_min=70000" in u]) == 1, urls
    expect(p.locator("#stellenliste > li")).to_have_count(3)
    # „…“-Menü: Firma sperren
    p.locator('summary[aria-label="Weitere Aktionen zu Beratung"]').click()
    menue = p.locator("details.stellen-menue[open] > form")
    expect(menue).to_be_visible()
    box = menue.bounding_box()
    assert box and box["x"] >= 0 and box["x"] + box["width"] <= width, box
    menue.get_by_role("button", name="Firma nie mehr zeigen", exact=True).click()
    expect(p.locator("#stellenliste > li")).to_have_count(2)
    sperre = warte_auf("sperrliste", "POST", mode)
    assert sperre["body"]["unternehmen"] == "Testfirma B" and sperre["body"]["owner_id"] == uid, sperre
    # Suche speichern
    suchen = p.locator("details.meine-suchen")
    assert suchen.get_attribute("open") is None
    suchen.locator("summary").click()
    p.get_by_label("Name für diese Suche", exact=True).fill("Meine Prüfsuche")
    p.get_by_role("button", name="Suche speichern", exact=True).click()
    gespeichert = warte_auf("suchen", "POST", mode)
    assert gespeichert["body"]["name"] == "Meine Prüfsuche" and gespeichert["body"]["adresse"].startswith("/stellen?"), gespeichert
    assert "gehalt_min=70000" in gespeichert["body"]["adresse"] and "ohne_vermittler=1" in gespeichert["body"]["adresse"], gespeichert
    # Gespeicherte Links sind auch nach Zurücksetzen erreichbar, ohne neues Speicherformular.
    p.goto(base + "/stellen")
    suchen = p.locator("details.meine-suchen")
    assert suchen.get_attribute("open") is None
    suchen.locator("summary").click()
    expect(p.get_by_label("Name für diese Suche", exact=True)).to_have_count(0)
    suchen.get_by_role("link", name="Meine Prüfsuche", exact=True).click()
    expect(p).to_have_url(re.compile(r"gehalt_min=70000"))
    expect(p).to_have_url(re.compile(r"ohne_vermittler=1"))
    assert not fehler, fehler
    # Konto: entsperren, Synonymgruppe, Suche umbenennen und löschen, Mein Abschluss
    p.goto(base + "/konto")
    p.get_by_role("button", name="Wieder zeigen", exact=True).click()
    expect(p.get_by_text("Keine Firma gesperrt.", exact=False)).to_be_visible()
    assert "Testfirma B" in warte_auf("sperrliste", "DELETE", mode)["suche"].replace("+", " ")
    p.get_by_label("Neue Gruppe (2 bis 10 Begriffe, durch Komma getrennt)", exact=True).fill("Controller, Finance Analyst")
    p.get_by_role("button", name="Gruppe hinzufügen", exact=True).click()
    expect(p.get_by_label("Begriffe der Gruppe", exact=True)).to_have_value("Controller, Finance Analyst")
    assert warte_auf("synonymgruppen", "POST", mode)["body"]["begriffe"] == ["Controller", "Finance Analyst"]
    p.get_by_label("Neuer Name für Meine Prüfsuche", exact=True).fill("Umbenannte Suche")
    p.get_by_label("Neuer Name für Meine Prüfsuche", exact=True).locator("xpath=..").get_by_role("button", name="Umbenennen", exact=True).click()
    expect(p.get_by_role("link", name="Umbenannte Suche", exact=True)).to_be_visible()
    assert warte_auf("suchen", "PATCH", mode)["body"] == {"name": "Umbenannte Suche"}
    p.locator("ul.nutzerliste > li").filter(has=p.get_by_role("link", name="Umbenannte Suche", exact=True)).get_by_role("button", name="Löschen", exact=True).click()
    expect(p.get_by_role("link", name="Umbenannte Suche", exact=True)).to_have_count(0)
    assert warte_auf("suchen", "DELETE", mode)
    abschnitt = p.locator("section.abschnitt").filter(has=p.get_by_role("heading", name="Mein Abschluss", exact=True))
    abschnitt.get_by_label("Mein höchster Abschluss (Filter in der Stellenliste)").select_option(label="Master")
    abschnitt.get_by_role("button", name="Speichern", exact=True).click()
    assert warte_auf("such_einstellung", "POST", mode)["body"]["abschluss"] == 3
    assert not fehler, fehler
    # Listenansicht: aufgeklappte Firma wendet dieselben Filter an und hat Menü und Chips (Schlussprüfung I-1)
    p.goto(base + "/stellen?sort=rangliste&ohne_vermittler=1")
    p.locator(".kachel > summary").first.click()
    expect(p.locator(".kachel .stellenliste .stelle").first).to_be_visible()
    expect(p.locator(".kachel .stellen-menue").first).to_be_visible()
    ende = time.time() + 30
    while time.time() < ende and not any(r.get("ereignis") == "033-stellen" and "unternehmen=eq.Testfirma" in r["suche"] for r in eintraege()):
        time.sleep(0.2)
    firma = [r for r in eintraege() if r.get("ereignis") == "033-stellen" and "unternehmen=eq.Testfirma" in r["suche"]]
    assert firma and all("f_vermittler" in r["suche"] and "dublette_von=is.null" in r["suche"] for r in firma), firma
    assert not fehler, fehler
    ctx.close()
    print(f"OK {width}px: Filter mit Migration 033: Gruppen, Zahlenfeld, Firma sperren, Suche speichern, Konto-Aktionen, „…“-Menü, aufgeklappte Firma")
